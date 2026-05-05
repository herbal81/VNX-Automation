import os
import telebot
from datetime import datetime, date
from backend.scanner import run_market_scan
from backend.database import SessionLocal
from backend import models

TELEGRAM_TOKEN = "8232342871:AAEIbOdYBXWpHqBp2B0OnNNYf9GCOjurWYU"  # Thay bằng token thực tế của bạn

bot = telebot.TeleBot(TELEGRAM_TOKEN)

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "🤖 VNX Agent xin chào Sếp!\nLệnh hỗ trợ:\n👉 /scan_now : Quét thị trường ngay lập tức")

@bot.message_handler(commands=['scan_now'])
def handle_scan_now(message):
    bot.reply_to(message, "⏳ Đang khởi động Agent quét thị trường. Sếp đợi vài phút nhé...")
    try:
        scan_data = run_market_scan()
        
        db = SessionLocal()
        try:
            # [FIX LỖI CỘNG DỒN]: Xóa sạch data cũ của ngày hôm nay trước khi lưu
            today_start = datetime.combine(date.today(), datetime.min.time())
            db.query(models.ScanResult).filter(models.ScanResult.scan_date >= today_start).delete()
            
            # [FIX LỖI MÚI GIỜ]: Ép cứng thời gian của lúc chạy lệnh
            current_time = datetime.now()
            for item in scan_data:
                db_record = models.ScanResult(
                    ticker=item['ticker'],
                    pattern=item['pattern'],
                    close_price=item['price'],
                    volume=item['volume'],
                    scan_date=current_time 
                )
                db.add(db_record)
            db.commit()
        except Exception as db_err:
            print(f"Lỗi lưu Database từ Bot: {db_err}")
        finally:
            db.close()

        if not scan_data:
            bot.send_message(message.chat.id, "📉 Hôm nay không có mã nào đạt tiêu chuẩn thuật toán.")
            return
            
        msg = f"📊 KẾT QUẢ QUÉT NGÀY {datetime.now().strftime('%d/%m/%Y')}\n\n"
        for item in scan_data:
            msg += f"👉 <b>{item['ticker']}</b> | {item['pattern']} | Giá: {item['price']}\n"
        
        bot.send_message(message.chat.id, msg, parse_mode="HTML")
        bot.send_message(message.chat.id, "✅ Đã đồng bộ dữ liệu vào Database! Sếp có thể F5 trang Web.")
        
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Lỗi hệ thống khi quét: {str(e)}")

def run_bot_in_background():
    print("Khởi động luồng Telegram Bot thành công...")
    bot.infinity_polling()