from backend.main import daily_scan_task

# Bắt buộc phải có khối này khi chạy Multiprocessing trên Windows
if __name__ == '__main__':
    daily_scan_task()