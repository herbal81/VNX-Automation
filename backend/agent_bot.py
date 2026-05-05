import os
import asyncio
import nest_asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Import hàm quét đa luồng từ scanner.py
from backend.scanner import run_market_scan

# Cho phép asyncio chạy lồng nhau (Cần thiết khi kết hợp với FastAPI)
nest_asyncio.apply()

# --- CẤU HÌNH BOT CỦA ANH Ở ĐÂY ---
TELEGRAM_TOKEN = '8232342871:AAEIbOdYBXWpHqBp2B0OnNNYf9GCOjurWYU'  # Thay bằng Token Bot của anh
MY_CHAT_ID = int('518700781')  # Thay bằng Chat ID của anh (Số nguyên)

# Đảm bảo Token hợp lệ
if "DÁN_" in TELEGRAM_TOKEN:
    print("⚠️ CẢNH BÁO: Bạn chưa cấu hình TELEGRAM_TOKEN trong agent_bot.py!")

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Phản hồi khi người dùng gõ lệnh /start"""
    # Chỉ phản hồi nếu đúng là Chat ID của anh (Bảo mật)
    if update.effective_chat.id != MY_CHAT_ID:
        await update.message.reply_text("Xin lỗi, tôi là Bot nội bộ của VNX Intelligence. Bạn không có quyền truy cập.")
        return
        
    welcome_msg = (
        "🟢 VNX Agentic Bot đã sẵn sàng!\n\n"
        "Các lệnh hỗ trợ:\n"
        "/scan_now - Quét toàn bộ thị trường ngay lập tức và báo cáo."
    )
    await update.message.reply_text(welcome_msg)

async def scan_now_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kích hoạt quét khi nhận lệnh /scan_now"""
    if update.effective_chat.id != MY_CHAT_ID:
        return

    # 1. Báo cáo đã nhận lệnh
    status_msg = await update.message.reply_text("🔄 Đã nhận lệnh. Đang huy động 3 luồng quét thị trường. Vui lòng chờ 1-2 phút...")
    
    try:
        # 2. Chạy hàm quét (Do run_market_scan là hàm đồng bộ thông thường,
        # ta cần bỏ nó vào threadpool để không làm đơ con bot trong lúc đợi)
        loop = asyncio.get_running_loop()
        scan_results = await loop.run_in_executor(None, run_market_scan)
        
        # 3. Phân tích kết quả
        total_found = len(scan_results)
        if total_found == 0:
            await context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=status_msg.message_id,
                text="✅ Quét hoàn tất: Không tìm thấy mã nào đạt tiêu chuẩn VSA hiện tại."
            )
            return
            
        # Nếu có mã, tạo chuỗi báo cáo
        report = f"✅ Quét hoàn tất. Tìm thấy {total_found} mã:\n\n"
        for item in scan_results:
            report += f"🔹 **{item['ticker']}** - {item['pattern']}\n"
            report += f"   Giá: {item['price']} | Vol: {item['volume']}\n\n"
            
        report += "Mở Dashboard để xem biểu đồ chi tiết."
        
        # 4. Gửi kết quả về Telegram
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=status_msg.message_id,
            text=report,
            parse_mode='Markdown'
        )

    except Exception as e:
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=status_msg.message_id,
            text=f"❌ Có lỗi xảy ra trong quá trình quét: {str(e)}"
        )

def run_bot_in_background():
    """Hàm này sẽ được gọi từ main.py để khởi động Bot chạy ngầm"""
    print("Khởi động Telegram Bot...")
    application = Application.builder().token(TELEGRAM_TOKEN).build()

    # Đăng ký các lệnh
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("scan_now", scan_now_command))

    # Chạy Bot ở chế độ polling liên tục chờ tin nhắn
    # Sử dụng asyncio.run vì đây là một thread riêng
    asyncio.run(application.run_polling(drop_pending_updates=True))