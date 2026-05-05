import pandas as pd
import pandas_ta as ta

def check_vsa_patterns(df: pd.DataFrame) -> str:
    """
    Chứa toàn bộ logic VSA chuẩn từ version 1.
    Chỉ nhận DataFrame và trả về chuỗi tín hiệu (hoặc None).
    """
    if len(df) < 20: return None
    
    df.columns = [col.lower() for col in df.columns]
    
    # Tính thêm đường MA20 để xác định xu hướng
    df['ma20'] = ta.sma(df['close'], length=20)
    if df['ma20'].isna().iloc[-1]: return None # Bỏ qua nếu dữ liệu lỗi
    
    curr = df.iloc[-1]
    prev1 = df.iloc[-2]
    prev2 = df.iloc[-3]
    avg_vol = df['volume'].rolling(window=20).mean().iloc[-1]
    
    # Lọc thanh khoản rác
    if avg_vol < 100000:
        return None
        
    results = []

    # Logic 1: PRO No Supply Bar
    is_uptrend = curr['close'] > curr['ma20']
    is_down_bar = curr['close'] <= prev1['close']
    narrow_spread = (curr['high'] - curr['low']) < (prev1['high'] - prev1['low'])
    is_drying_vol = (curr['volume'] < prev1['volume']) and (curr['volume'] < prev2['volume']) and (curr['volume'] < avg_vol * 0.7)

    if is_uptrend and is_down_bar and narrow_spread and is_drying_vol:
        results.append("No Supply Bar (Xác suất cao)")

    # Logic 2: Breakout Volume
    if curr['close'] > curr['open'] * 1.03 and curr['volume'] > (avg_vol * 2):
        if (curr['high'] - curr['close']) / (curr['high'] - curr['low'] + 0.001) < 0.3:
            results.append("Breakout Volume")

    return ", ".join(results) if results else None

import numpy as np

def vectorized_backtest_signals(df: pd.DataFrame) -> pd.DataFrame:
    """
    Hàm này dùng sức mạnh Vector của Pandas để quét tín hiệu trên toàn bộ lịch sử 3 năm cùng một lúc,
    thay vì lặp từng ngày. Tốc độ thực thi: ~0.01 giây/mã.
    """
    if len(df) < 20: return df
    
    df.columns = [col.lower() for col in df.columns]
    
    # 1. Tính toán các chỉ báo nền tảng
    df['ma20'] = ta.sma(df['close'], length=20)
    df['avg_vol_20'] = df['volume'].rolling(window=20).mean()
    
    # 2. Dịch chuyển dữ liệu (Shift) để so sánh với các phiên trước
    df['prev1_close'] = df['close'].shift(1)
    df['prev1_high'] = df['high'].shift(1)
    df['prev1_low'] = df['low'].shift(1)
    df['prev1_vol'] = df['volume'].shift(1)
    df['prev2_vol'] = df['volume'].shift(2)
    
    # 3. Chuyển đổi Logic No Supply Bar thành phép toán Ma trận (Vectorized)
    is_uptrend = df['close'] > df['ma20']
    is_down_bar = df['close'] <= df['prev1_close']
    narrow_spread = (df['high'] - df['low']) < (df['prev1_high'] - df['prev1_low'])
    is_drying_vol = (df['volume'] < df['prev1_vol']) & (df['volume'] < df['prev2_vol']) & (df['volume'] < df['avg_vol_20'] * 0.7)
    
    # Ghi nhận tín hiệu: 1 là có NSB, 0 là không
    df['signal_nsb'] = np.where(is_uptrend & is_down_bar & narrow_spread & is_drying_vol, 1, 0)
    
    # 4. Tính toán Lợi nhuận (Forward Return T+3)
    # Lấy giá đóng cửa 3 ngày sau trừ đi giá đóng cửa ngày mua
    df['t3_close'] = df['close'].shift(-3) 
# [THÊM 2 DÒNG NÀY VÀO ĐÂY]
    df['t3_time'] = df['time'].shift(-3) # Lấy mốc thời gian T+3
    df['pnl_value'] = df['t3_close'] - df['close'] # Lãi/Lỗ tuyệt đối (VNĐ)

    df['t3_profit_pct'] = (df['t3_close'] - df['close']) / df['close'] * 100
    
    return df