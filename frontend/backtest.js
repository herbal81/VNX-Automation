const API_BASE = "http://127.0.0.1:8000";
let backtestData = null; // Biến toàn cục lưu data
let pollingInterval;     // Biến toàn cục để theo dõi tiến độ

async function fetchBacktestData() {
    try {
        const res = await fetch(`${API_BASE}/api/backtest/results`);
        backtestData = await res.json();
        
        if (backtestData && backtestData.summary) {
            renderSummary(backtestData.summary);
        }
    } catch (err) {
        console.error("Lỗi tải data:", err);
    }
}

function renderSummary(summaryList) {
    const tbody = document.getElementById('bt-summary-body');
    tbody.innerHTML = '';
    
    summaryList.forEach(item => {
        // Tô màu Winrate: >55% Xanh, <50% Đỏ
        let wrColor = item["Win Rate (%)"] >= 55 ? 'text-success' : (item["Win Rate (%)"] < 50 ? 'text-danger' : 'text-warning');
        
        const row = `
            <tr>
                <td><span class="ticker-badge fs-5">${item["Mã CK"]}</span></td>
                <td class="text-info fw-bold">${item["Mô Hình Test"]}</td>
                <td>${item["Tổng số lệnh"]}</td>
                <td>${item["Số lệnh Thắng"]}</td>
                <td class="fw-bold fs-5 ${wrColor}">${item["Win Rate (%)"]}%</td>
                <td>${item["Lãi TB T+3 (%)"]}%</td>
                <td>
                    <button class="btn btn-sm btn-outline-info" onclick="openDetails('${item["Mã CK"]}')">
                        <i class="fas fa-list"></i> Xem Lịch Sử
                    </button>
                </td>
            </tr>
        `;
        tbody.insertAdjacentHTML('beforeend', row);
    });
}

function openDetails(ticker) {
    document.getElementById('tradesModalLabel').innerText = `Nhật Ký Lệnh (Trade Log) - Mã: ${ticker}`;
    const tbody = document.getElementById('bt-details-body');
    tbody.innerHTML = '';

    const trades = backtestData.details[ticker];
    if (trades) {
        trades.forEach(t => {
            let pnlColor = t["P&L"] > 0 ? 'text-success' : 'text-danger';
            
            const row = `
                <tr>
                    <td>${t["Ngày Khớp"]}</td>
                    <td>${t["Giá Khớp"].toLocaleString()}</td>
                    <td>${t["Ngày T+3"]}</td>
                    <td>${t["Giá T+3"].toLocaleString()}</td>
                    <td class="fw-bold ${pnlColor}">${t["P&L"].toLocaleString()}</td>
                    <td class="fw-bold ${pnlColor}">${t["P&L %"].toFixed(2)}%</td>
                    <td>
                        <a href="https://vn.tradingview.com/chart/?symbol=HOSE:${ticker}" target="_blank" class="btn btn-sm btn-primary">
                            <i class="fas fa-external-link-alt"></i> Chart
                        </a>
                    </td>
                </tr>
            `;
            tbody.insertAdjacentHTML('beforeend', row);
        });
    }
    
    new bootstrap.Modal(document.getElementById('tradesModal')).show();
}

// ==========================================
// CƠ CHẾ CHẠY BACKTEST VÀ THEO DÕI TIẾN ĐỘ
// ==========================================

async function runBacktest() {
    const btn = document.getElementById('btn-run');
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang xử lý...';
    btn.disabled = true;

    // Hiện thanh Loading
    document.getElementById('progress-container').style.display = 'block';
    
    try {
        // Gửi lệnh kích hoạt Backtest ở chế độ chạy ngầm
        await fetch(`${API_BASE}/api/backtest/run`, { method: 'POST' });
        
        // Cứ mỗi 1.5 giây, gọi API hỏi xem tiến độ được bao nhiêu % rồi
        pollingInterval = setInterval(checkProgress, 1500);
        
    } catch (err) {
        alert("Lỗi kết nối tới Server!");
        resetBtn();
    }
}

async function checkProgress() {
    try {
        const res = await fetch(`${API_BASE}/api/backtest/status`);
        const data = await res.json();
        
        // Cập nhật UI thanh Loading
        document.getElementById('progress-bar').style.width = data.progress + '%';
        document.getElementById('progress-percent').innerText = data.progress + '%';
        document.getElementById('progress-text').innerHTML = `<i class="fas fa-cog fa-spin"></i> ${data.message}`;
        
        // Nếu Server báo đã quét xong 100%
        if (data.status === "completed") {
            clearInterval(pollingInterval);
            document.getElementById('progress-text').innerHTML = `<i class="fas fa-check text-success"></i> Đã tải xong! Đang làm mới dữ liệu...`;
            
            // Chờ 1 giây cho user kịp nhìn chữ 100% rồi tự động F5 trang
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        }
    } catch (error) {
        console.error("Lỗi cập nhật tiến độ:", error);
    }
}

function resetBtn() {
    const btn = document.getElementById('btn-run');
    btn.innerHTML = '<i class="fas fa-play"></i> Chạy Backtest Mới';
    btn.disabled = false;
    document.getElementById('progress-container').style.display = 'none';
}

// Khởi chạy ngay khi mở Web
fetchBacktestData();