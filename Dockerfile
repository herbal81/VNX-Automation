# Sử dụng Python 3.10 bản rút gọn để tối ưu dung lượng
FROM python:3.10-slim

# Thiết lập múi giờ Việt Nam (CỰC KỲ QUAN TRỌNG cho app giao dịch)
ENV TZ="Asia/Ho_Chi_Minh"
RUN apt-get update && apt-get install -y tzdata && \
    ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Tạo thư mục làm việc trong Container
WORKDIR /app

# Copy file requirements và cài đặt thư viện
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ mã nguồn vào Container
COPY . .

# Mở cổng 8000 để giao tiếp ra bên ngoài
EXPOSE 8000

# Lệnh khởi chạy server khi Container bật lên
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]