import os
import json
import time
import threading
import numpy as np
import pandas as pd
from vnstock import Quote
from datetime import datetime, date

from backend.database import SessionLocal
from backend.models import ScanResult

os.environ['VNSTOCK_API_KEY'] = 'vnstock_5744bbfbd019e8b46b5f8dadc2513279'
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BACKTEST_STATUS = {
    "progress": 0,
    "status": "idle",
    "message": "Hệ thống sẵn sàng."
}

def update_status(progress, status="running", msg=""):
    global BACKTEST_STATUS
    BACKTEST_STATUS["progress"] = progress
    BACKTEST_STATUS["status"] = status
    BACKTEST_STATUS["message"] = msg
    print(f"[Tiến trình Backtest] {progress}% - {msg}") 

def apply_vectorized_strategy(df, pattern):
    df.columns = [col.lower() for col in df.columns]
    df['ma20'] = df['close'].rolling(window=20).mean()
    df['avg_vol_20'] = df['volume'].rolling(window=20).mean()
    
    if "No Supply Bar" in pattern or "NSB" in pattern:
        is_uptrend = df['close'] > df['ma20']
        is_down_bar = df['close'] <= df['close'].shift(1)
        narrow_spread = (df['high'] - df['low']) < (df['high'].shift(1) - df['low'].shift(1))
        is_drying_vol = (df['volume'] < df['volume'].shift(1)) & (df['volume'] < df['volume'].shift(2)) & (df['volume'] < df['avg_vol_20'] * 0.7)
        df['signal'] = np.where(is_uptrend & is_down_bar & narrow_spread & is_drying_vol, 1, 0)
        
    elif "Breakout" in pattern:
        highest_20 = df['high'].shift(1).rolling(window=20).max()
        is_price_breakout = df['close'] > highest_20
        is_vol_breakout = df['volume'] > (df['avg_vol_20'] * 1.5)
        df['signal'] = np.where(is_price_breakout & is_vol_breakout, 1, 0)
    else:
        df['signal'] = 0

    df['t3_close'] = df['close'].shift(-3)
    df['t3_time'] = df['time'].shift(-3)
    df['pnl_value'] = df['t3_close'] - df['close']
    df['t3_profit_pct'] = (df['t3_close'] - df['close']) / df['close'] * 100
    
    return df

def process_single_backtest(task_data):
    ticker = task_data['ticker']
    pattern = task_data['pattern']
    try:
        quote = Quote(symbol=ticker, source='VCI')
        today_str = datetime.now().strftime('%Y-%m-%d')
        df = quote.history(start='2023-01-01', end=today_str, interval='1D')
        
        if df is None or len(df) < 100: return None
        
        df_tested = apply_vectorized_strategy(df, pattern)
        signals_df = df_tested[df_tested['signal'] == 1].copy()
        
        if signals_df.empty: return None
        signals_df = signals_df.dropna(subset=['t3_close'])
        if signals_df.empty: return None
        
        trades = pd.DataFrame()
        trades['Mã CK'] = [ticker] * len(signals_df)
        trades['Mô Hình'] = [pattern] * len(signals_df) 
        
        trades['Ngày Khớp'] = signals_df['time'].astype(str).str[:10].values
        trades['Giá Khớp'] = signals_df['close'].values
        trades['Ngày T+3'] = signals_df['t3_time'].astype(str).str[:10].values
        trades['Giá T+3'] = signals_df['t3_close'].values
        trades['P&L'] = signals_df['pnl_value'].values
        trades['P&L %'] = signals_df['t3_profit_pct'].values
        
        return {"ticker": ticker, "pattern": pattern, "trades": trades}
    except Exception as e:
        return None

def get_todays_tasks_from_db():
    db = SessionLocal()
    try:
        today_start = datetime.combine(date.today(), datetime.min.time())
        results = db.query(ScanResult.ticker, ScanResult.pattern).filter(ScanResult.scan_date >= today_start).all()
        tasks_dict = {row.ticker: row.pattern for row in results}
        return [{"ticker": k, "pattern": v} for k, v in tasks_dict.items()]
    finally:
        db.close()

class BacktestWorker(threading.Thread):
    def __init__(self, task_data):
        super().__init__()
        self.task_data = task_data
        self.result = None
        self.daemon = True

    def run(self):
        self.result = process_single_backtest(self.task_data)

def run_system_backtest():
    try:
        update_status(0, "running", "Đang nạp danh sách mã và mô hình từ DB...")
        tasks_to_test = get_todays_tasks_from_db()
        
        if not tasks_to_test:
            update_status(100, "completed", "Không có mã nào báo tín hiệu hôm nay để test.")
            export_path = os.path.join(BASE_DIR, "backtest_data.json")
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump({"summary": [], "details": {}}, f, ensure_ascii=False, indent=4)
            return
            
        all_trades_dict = {}
        summary_data = []
        total_tasks = len(tasks_to_test)
        completed = 0
        
        for task in tasks_to_test:
            ticker_name = task['ticker']
            
            worker = BacktestWorker(task)
            worker.start()
            worker.join(timeout=15.0)
            
            if worker.is_alive():
                print(f"⚠️ VNStock treo API ở mã {ticker_name}. Tự động bỏ qua.")
                res = None
            else:
                res = worker.result

            completed += 1
            current_progress = int((completed / total_tasks) * 100)
            update_status(current_progress, "running", f"Đã xử lý xong {ticker_name} ({completed}/{total_tasks} mã)...")
            
            if res and not res['trades'].empty:
                ticker = res['ticker']
                pattern = res['pattern']
                trades_df = res['trades']
                all_trades_dict[ticker] = trades_df
                
                total_trades = len(trades_df)
                win_count = len(trades_df[trades_df['P&L'] > 0])
                win_rate = (win_count / total_trades) * 100 if total_trades > 0 else 0
                avg_pct = trades_df['P&L %'].mean()
                
                summary_data.append({
                    "Mã CK": ticker,
                    "Mô Hình Test": pattern, 
                    "Tổng số lệnh": total_trades,
                    "Số lệnh Thắng": win_count,
                    "Win Rate (%)": round(win_rate, 2),
                    "Lãi TB T+3 (%)": round(avg_pct, 2)
                })
            
            # [ĐÃ FIX API LIMIT]: Nghỉ 1.1 giây mỗi mã để trốn bộ đếm của VNStock
            time.sleep(1.1) 

        if not all_trades_dict:
            update_status(100, "completed", "Không tìm thấy lệnh nào phù hợp.")
            export_path = os.path.join(BASE_DIR, "backtest_data.json")
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump({"summary": [], "details": {}}, f, ensure_ascii=False, indent=4)
            return

        summary_df = pd.DataFrame(summary_data).sort_values(by="Win Rate (%)", ascending=False)
        final_data = {"summary": summary_df.to_dict(orient="records"), "details": {}}
        
        for ticker, trades_df in all_trades_dict.items():
            trades_df = trades_df.fillna("") 
            final_data["details"][ticker] = trades_df.to_dict(orient="records")
            
        export_path = os.path.join(BASE_DIR, "backtest_data.json")
        with open(export_path, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, ensure_ascii=False, indent=4)
                
        update_status(100, "completed", "Hoàn tất Backtest!")
        
    except Exception as e:
        update_status(100, "completed", f"Có lỗi xảy ra: {str(e)}")
        print(f"Lỗi Backtest: {str(e)}")

if __name__ == '__main__':
    run_system_backtest()