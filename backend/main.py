from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, date
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
import threading
import os
import json
from vnstock import Quote
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

# Import các module nội bộ
from backend import models
from backend.database import engine, SessionLocal
from backend.scanner import run_market_scan
from backend.agent_bot import run_bot_in_background
# [CHÚ Ý]: Import biến BACKTEST_STATUS lấy thẳng từ RAM
from backend.backtest import run_system_backtest, BACKTEST_STATUS 

models.Base.metadata.create_all(bind=engine)

# =====================================================================
# TÁC VỤ CHẠY NGẦM HÀNG NGÀY (SCANNER)
# =====================================================================
def daily_scan_task():
    print(f"[{datetime.now()}] Bắt đầu tiến trình quét tự động...")
    db = SessionLocal()
    try:
        scan_data = run_market_scan()
        for item in scan_data:
            db_record = models.ScanResult(
                ticker=item['ticker'],
                pattern=item['pattern'],
                close_price=item['price'],
                volume=item['volume']
            )
            db.add(db_record)
        db.commit()
        print(f"[{datetime.now()}] Hoàn thành. Đã lưu {len(scan_data)} mã vào Database.")
    except Exception as e:
        print(f"Lỗi khi chạy ngầm: {e}")
    finally:
        db.close()

scheduler = BackgroundScheduler()
scheduler.add_job(daily_scan_task, 'cron', day_of_week='mon-fri', hour=14, minute=30)

# =====================================================================
# QUẢN LÝ VÒNG ĐỜI HỆ THỐNG
# =====================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Khởi động hệ thống...")
    scheduler.start()
    bot_thread = threading.Thread(target=run_bot_in_background, daemon=True)
    bot_thread.start()
    yield 
    print("Tắt hệ thống...")
    scheduler.shutdown()

app = FastAPI(title="VNX Stock Scanner", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# =====================================================================
# API DASHBOARD
# =====================================================================
@app.get("/api/results/today")
def get_todays_results(db: Session = Depends(get_db)):
    today_start = datetime.combine(date.today(), datetime.min.time())
    db_results = db.query(models.ScanResult).filter(models.ScanResult.scan_date >= today_start).all()
    
    formatted_results = [{"ticker": r.ticker, "pattern": r.pattern, "price": r.close_price, "volume": r.volume} for r in db_results]
    return {"date": str(date.today()), "total_scanned": len(formatted_results), "results": formatted_results}

# =====================================================================
# API BACKTEST (ĐỌC TỪ RAM)
# =====================================================================
@app.get("/api/backtest/results")
def get_backtest_results():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_dir, "backtest_data.json")
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"summary": [], "details": {}}

@app.get("/api/backtest/status")
def get_backtest_status():
    # Nhả dữ liệu tức thời từ RAM, triệt tiêu 100% lỗi kẹt File
    return BACKTEST_STATUS

@app.post("/api/backtest/run")
def trigger_backtest(background_tasks: BackgroundTasks):
    # Trả biến RAM về 0 trước khi khởi động tiến trình mới
    BACKTEST_STATUS["progress"] = 0
    BACKTEST_STATUS["status"] = "running"
    BACKTEST_STATUS["message"] = "Đang khởi động cỗ máy Backtest..."
    
    background_tasks.add_task(run_system_backtest)
    return {"status": "success"}

# =====================================================================
# GIAO DIỆN WEB (ALL-IN-ONE)
# =====================================================================
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")

app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

@app.get("/")
def home_redirect():
    return RedirectResponse(url="/app/index.html")