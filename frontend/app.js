const API_BASE = "http://127.0.0.1:8000";

async function loadDashboard() {
    try {
        // [FIX BỘ NHỚ ĐỆM]: Thêm timestamp để ép trình duyệt luôn lấy data mới nhất
        const noCacheUrl = `${API_BASE}/api/results/today?t=${new Date().getTime()}`;
        const res = await fetch(noCacheUrl, { cache: "no-store" });
        const data = await res.json();
        
        document.getElementById('scan-date').innerText = data.date;
        const tbody = document.getElementById('results-body');
        tbody.innerHTML = '';

        if (!data.results || data.results.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="5" class="text-warning py-4 fs-5 border-0">
                        <i class="fas fa-exclamation-triangle"></i> Hôm nay chưa có dữ liệu quét.<br>
                        <span class="text-light fs-6">Vui lòng mở ứng dụng Telegram và gõ lệnh <b>/scan_now</b> để kích hoạt Agent chạy thuật toán!</span>
                    </td>
                </tr>`;
            return;
        }

        data.results.forEach(item => {
            const row = `
                <tr>
                    <td><span class="ticker-badge fs-5">${item.ticker}</span></td>
                    <td class="text-info fw-bold">${item.pattern}</td>
                    <td class="text-light">${item.price.toLocaleString()}</td>
                    <td class="text-light">${item.volume.toLocaleString()}</td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="openChart('${item.ticker}')">
                            <i class="fas fa-chart-line"></i> Xem Chart
                        </button>
                    </td>
                </tr>
            `;
            tbody.insertAdjacentHTML('beforeend', row);
        });
    } catch (error) {
        console.error("Lỗi tải data:", error);
        document.getElementById('results-body').innerHTML = `<tr><td colspan="5" class="text-danger py-4 border-0">Lỗi kết nối Server! Đảm bảo uvicorn đang chạy.</td></tr>`;
    }
}

function openChart(ticker) {
    window.open(`https://vn.tradingview.com/chart/?symbol=HOSE:${ticker}`, '_blank');
}

function updateTime() {
    const now = new Date();
    const options = { hour: '2-digit', minute: '2-digit', second: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric' };
    document.getElementById('current-time').innerText = now.toLocaleString('vi-VN', options);
}
setInterval(updateTime, 1000);
updateTime();

loadDashboard();