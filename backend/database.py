from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Tạo file DB trực tiếp trong thư mục dự án
SQLALCHEMY_DATABASE_URL = "sqlite:///./vnx_trading.db"

# connect_args={"check_same_thread": False} là yêu cầu bắt buộc của SQLite khi dùng với FastAPI
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()