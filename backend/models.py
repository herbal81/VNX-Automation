from sqlalchemy import Column, Integer, String, Float, DateTime
from backend.database import Base  # <-- Sửa dòng này
from datetime import datetime

class ScanResult(Base):
    __tablename__ = "scan_results"

    id = Column(Integer, primary_key=True, index=True)
    scan_date = Column(DateTime, default=datetime.now) # Lưu thời gian thực tế tại VN
    ticker = Column(String, index=True)
    pattern = Column(String)
    close_price = Column(Float)
    volume = Column(Float)