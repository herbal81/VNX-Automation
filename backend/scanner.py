import os
import json
import time
import pandas as pd
import numpy as np
from vnstock import Quote
from datetime import datetime

os.environ['VNSTOCK_API_KEY'] = 'vnstock_5744bbfbd019e8b46b5f8dadc2513279'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TICKERS_FILE = os.path.join(BASE_DIR, "liquid_tickers.json")

def load_tickers():
    if os.path.exists(TICKERS_FILE):
        with open(TICKERS_FILE, "r") as f:
            return json.load(f)
    return ["SSI", "FPT", "VCB", "HDB", "SGR"] 

def detect_patterns(df):
    if df is None or len(df) < 21:
        return None
        
    df.columns = [col.lower() for col in df.columns]
    now = datetime.now()
    current_hour = now.hour
    
    last_candle_date = pd.to_datetime(df['time'].iloc[-1]).date()
    if last_candle_date == now.date() and current_hour < 15:
        df = df.iloc[:-1]
        
    if len(df) < 21:
        return None

    df['ma20'] = df['close'].rolling(window=20).mean()
    df['avg_vol_20'] = df['volume'].rolling(window=20).mean()
    
    last_row = df.iloc[-1]
    prev_row_1 = df.iloc[-2]
    prev_row_2 = df.iloc[-3]
    
    patterns = []
    
    is_uptrend = last_row['close'] > last_row['ma20']
    is_down_bar = last_row['close'] <= prev_row_1['close']
    narrow_spread = (last_row['high'] - last_row['low']) < (prev_row_1['high'] - prev_row_1['low'])
    is_drying_vol = (last_row['volume'] < prev_row_1['volume']) and (last_row['volume'] < prev_row_2['volume']) and (last_row['volume'] < last_row['avg_vol_20'] * 0.7)
    
    if is_uptrend and is_down_bar and narrow_spread and is_drying_vol:
        patterns.append("No Supply Bar")
        
    highest_20 = df['high'].iloc[-21:-1].max()
    is_price_breakout = last_row['close'] > highest_20
    is_vol_breakout = last_row['volume'] > (last_row['avg_vol_20'] * 1.5)
    
    if is_price_breakout and is_vol_breakout:
        patterns.append("Breakout Volume")
        
    if patterns:
        return {
            "pattern": " + ".join(patterns),
            "price": float(last_row['close']),
            "volume": int(last_row['volume'])
        }
    return None

def run_market_scan():
    tickers = load_tickers()
    results = []
    
    for ticker in tickers:
        try:
            quote = Quote(symbol=ticker, source='VCI')
            today_str = datetime.now().strftime('%Y-%m-%d')
            df = quote.history(start='2025-01-01', end=today_str, interval='1D')
            
            pattern_data = detect_patterns(df)
            if pattern_data:
                results.append({
                    "ticker": ticker,
                    "pattern": pattern_data["pattern"],
                    "price": pattern_data["price"],
                    "volume": pattern_data["volume"]
                })
        except Exception as e:
            pass # Bỏ qua lỗi kết nối và chạy tiếp
            
        # [ĐÃ FIX API LIMIT]: Nghỉ 1.1 giây mỗi mã để trốn bộ đếm của VNStock
        time.sleep(1.1) 
        
    return results

if __name__ == "__main__":
    res = run_market_scan()
    print(res)