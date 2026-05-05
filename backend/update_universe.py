import pandas as pd
from vnstock import Listing, Quote
import json
import time
import os

os.environ['VNSTOCK_API_KEY'] = 'vnstock_5744bbfbd019e8b46b5f8dadc2513279'

def update_liquid_tickers():
    print("Bắt đầu lọc các mã thanh khoản > 100k trên HOSE...")
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TICKER_FILE = os.path.join(BASE_DIR, "liquid_tickers.json")
    
    # 1. LẤY DANH SÁCH MÃ VỚI CƠ CHẾ DỰ PHÒNG (FALLBACK)
    try:
        print("Đang lấy danh sách từ KBS...")
        listing = Listing(source='KBS')
        df_symbols = listing.all_symbols()
    except Exception as e1:
        print(f"KBS lỗi ({e1}), chuyển sang MSN...")
        try:
            listing = Listing(source='MSN')
            df_symbols = listing.all_symbols()
        except Exception as e2:
            print(f"MSN lỗi ({e2}), quay lại thử VCI...")
            listing = Listing(source='VCI')
            df_symbols = listing.all_symbols()
            
    # 2. XỬ LÝ NHẬN DIỆN CỘT TỰ ĐỘNG (DYNAMIC MAPPING)
    try:
        # Đưa hết tên cột về chữ thường để dễ tìm
        df_symbols.columns = [col.lower().strip() for col in df_symbols.columns]
        
        # Tự động tìm cột chứa Mã chứng khoán
        ticker_col = next((col for col in df_symbols.columns if col in ['ticker', 'symbol', 'mã_ck', 'stockcode']), None)
        if not ticker_col:
            ticker_col = df_symbols.columns[0] # Bí quá thì lấy đại cột đầu tiên
            
        # Tự động tìm cột chứa tên Sàn giao dịch
        exchange_col = next((col for col in df_symbols.columns if col in ['exchange', 'comgroupcode', 'sàn', 'san']), None)

        # Lọc danh sách HOSE
        if exchange_col:
            all_hose = df_symbols[df_symbols[exchange_col].astype(str).str.upper().isin(['HOSE', 'HSX'])][ticker_col].tolist()
        else:
            all_hose = df_symbols[ticker_col].tolist()
            
    except Exception as e:
        print(f"Lỗi xử lý dữ liệu danh sách: {e}")
        print(f"Các cột hệ thống nhận được là: {df_symbols.columns.tolist()}") # Báo lỗi rõ ràng để debug
        return

    print(f"Đã lấy được {len(all_hose)} mã HOSE. Bắt đầu lọc thanh khoản...")
    liquid_tickers = []
    
    # 3. KIỂM TRA THANH KHOẢN
    for ticker in all_hose:
        try:
            quote = Quote(symbol=ticker, source='VCI')
            df = quote.history(start='2026-03-01', end='2026-05-01', interval='1D')
            
            if len(df) >= 20:
                df.columns = [col.lower() for col in df.columns]
                avg_vol = df['volume'].tail(20).mean()
                
                if avg_vol >= 100000:
                    liquid_tickers.append(ticker)
                    print(f"[+] Giữ lại {ticker} (Vol: {int(avg_vol):,})")
                else:
                    print(f"[-] Bỏ qua {ticker} (Vol thấp: {int(avg_vol):,})")
            
            time.sleep(1.1)
            
        except Exception as e:
            print(f"Lỗi ở mã {ticker}, bỏ qua...")
            time.sleep(2)
            continue

    # 4. LƯU KẾT QUẢ
    with open(TICKER_FILE, 'w') as f:
        json.dump(liquid_tickers, f)
        
    print(f"\n=> HOÀN TẤT! Đã lưu danh sách vào {TICKER_FILE}")

if __name__ == '__main__':
    update_liquid_tickers()