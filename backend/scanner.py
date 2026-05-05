import pandas as pd
import pandas_ta as ta
from vnstock import Listing, Quote 
import requests
import time
import os
import random
import json
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor, as_completed

from backend.algorithms import check_vsa_patterns 

os.environ['VNSTOCK_API_KEY'] = 'vnstock_5744bbfbd019e8b46b5f8dadc2513279'

# --- CẤU HÌNH TELEGRAM ---
TELEGRAM_TOKEN = 'YOUR_BOT_TOKEN'
TELEGRAM_CHAT_ID = 'YOUR_CHAT_ID'

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage?chat_id={TELEGRAM_CHAT_ID}&text={message}"
    requests.get(url)

# =====================================================================
# HÀM WORKER: Xử lý độc lập cho từng mã
# =====================================================================
def process_single_ticker(ticker):
    time.sleep(random.uniform(1.0, 2.5)) 
    
    try:
        quote = Quote(symbol=ticker, source='VCI')
        df = quote.history(start='2024-01-01', end='2026-12-31', interval='1D')
        
        found_pattern = check_vsa_patterns(df)
        
        if found_pattern:
            time.sleep(1.1) 
            return {
                "ticker": ticker,
                "pattern": found_pattern,
                "price": float(df.iloc[-1]['close']),
                "volume": float(df.iloc[-1]['volume'])
            }
            
        time.sleep(1.1)
        return None
        
    except Exception as e:
        if "Rate Limit" in str(e):
            print(f"⚠️ Worker báo: Bị chặn Rate Limit ở {ticker}. Đang nghỉ 60s...")
            time.sleep(60)
            return process_single_ticker(ticker)
        return None

# =====================================================================
# HÀM CHÍNH - NƠI BACKEND GỌI VÀO
# =====================================================================
def run_market_scan():
    print(f"[{datetime.now()}] Bắt đầu quy trình quét ĐA LUỒNG...")
    scan_results_list = []
    
    # 1. Đọc danh sách mã đã lọc
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TICKER_FILE = os.path.join(BASE_DIR, "liquid_tickers.json")

    if not os.path.exists(TICKER_FILE):
        print(f"Lỗi: Không tìm thấy file {TICKER_FILE}. Hãy chạy file update_universe.py trước!")
        return []
        
    with open(TICKER_FILE, 'r') as f:
        HOSE_TICKERS = json.load(f)
        
    print(f"Đã nạp {len(HOSE_TICKERS)} mã thanh khoản cao. Đang phân bổ cho các Worker...")

    # 2. KHỞI TẠO ĐA LUỒNG (3 Workers)
    with ProcessPoolExecutor(max_workers=3) as executor:
        future_to_ticker = {executor.submit(process_single_ticker, ticker): ticker for ticker in HOSE_TICKERS}
        
        for future in as_completed(future_to_ticker):
            result = future.result()
            if result:
                scan_results_list.append(result)
                print(f"  -> [Luồng báo về] Tìm thấy {result['ticker']}: {result['pattern']}")

    print(f"[{datetime.now()}] Quét hoàn tất. Tìm thấy tổng cộng {len(scan_results_list)} mã đạt chuẩn.")
    return scan_results_list