/**
 * 매출 리포트 모듈
 */

export function initReportModule() {
    console.log('리포트 모듈 초기화');
    
    const searchBtn = document.getElementById('reportSearchBtn');
    if (searchBtn) {
        searchBtn.addEventListener('click', loadReportData);
    }
}

async function loadReportData() {
    const startDate = document.getElementById('reportStartDate').value;
    const endDate = document.getElementById('reportEndDate').value;
    const table = window.appState.currentTable;
    
    if (!startDate || !endDate) {
        alert('시작일과 종료일을 선택해주세요.');
        return;
    }
    
    try {
        // 요약 통계 로드
        await loadSummary(startDate, endDate, table);
        
        // 판매자별 통계 로드
        await loadSellerStats(startDate, endDate, table);
        
        // 차트 로드
        await loadCharts(startDate, endDate, table);
        
    } catch (error) {
        console.error('데이터 로드 오류:', error);
        alert('데이터를 불러오는 중 오류가 발생했습니다.');
    }
}

async function loadSummary(startDate, endDate, table) {
    const response = await fetch(
        `/api/sales/summary?start_date=${startDate}&end_date=${endDate}&table=${table}`
    );
    
    if (!response.ok) {
        throw new Error('요약 통계 로드 실패');
    }
    
    const data = await response.json();
    
    document.getElementById('totalAmount').textContent = 
        window.formatCurrency(data.total_amount);
    document.getElementById('totalCount').textContent = 
        window.formatNumber(data.total_count);
    document.getElementById('avgAmount').textContent = 
        window.formatCurrency(data.avg_amount);
    document.getElementById('uniqueCustomers').textContent = 
        window.formatNumber(data.unique_customers);
}

async function loadSellerStats(startDate, endDate, table) {
    const response = await fetch(
        `/api/sales/by-seller?start_date=${startDate}&end_date=${endDate}&table=${table}`
    );
    
    if (!response.ok) {
        throw new Error('판매자 통계 로드 실패');
    }
    
    const result = await response.json();
    const tbody = document.querySelector('#sellerTable tbody');
    tbody.innerHTML = '';
    
    result.data.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${row.판매자 || '-'}</td>
            <td>${window.formatNumber(row.count)}</td>
            <td>${window.formatCurrency(row.total_amount)}</td>
            <td>${window.formatCurrency(row.avg_amount)}</td>
        `;
        tbody.appendChild(tr);
    });
}

async function loadCharts(startDate, endDate, table) {
    // 판매자별 매출 차트
    const sellerChartUrl = `/api/chart/seller-sales?start_date=${startDate}&end_date=${endDate}&table=${table}`;
    const sellerChart = document.getElementById('sellerChart');
    const sellerLoading = document.getElementById('sellerChartLoading');
    
    sellerChart.src = sellerChartUrl;
    sellerChart.style.display = 'block';
    sellerLoading.style.display = 'none';
    
    // 일별 추이 차트
    const trendChartUrl = `/api/chart/daily-trend?start_date=${startDate}&end_date=${endDate}&table=${table}`;
    const trendChart = document.getElementById('trendChart');
    const trendLoading = document.getElementById('trendChartLoading');
    
    trendChart.src = trendChartUrl;
    trendChart.style.display = 'block';
    trendLoading.style.display = 'none';
}
