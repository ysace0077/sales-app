// 목록 조회 모듈
let currentPage = 1;
let totalPages = 1;
const pageSize = 50;

export function initListModule() {
    loadSellers();
    loadYears();
    
    document.getElementById('listSearchBtn').addEventListener('click', searchList);
    document.getElementById('prevPage').addEventListener('click', () => changePage(-1));
    document.getElementById('nextPage').addEventListener('click', () => changePage(1));
    
    // 엔터키로 검색
    document.getElementById('listSearch').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') searchList();
    });
    
    // 초기 로드
    searchList();
}

async function loadSellers() {
    const table = window.appState.currentTable;
    const endpoint = table === 'data_ace' ? '/api/ACE/sellers-list' : '/api/ESSA/sellers-list';
    
    try {
        const response = await fetch(endpoint);
        const data = await response.json();
        
        const select = document.getElementById('listSeller');
        select.innerHTML = '<option value="">전체 판매자</option>';
        
        data.sellers.forEach(seller => {
            const option = document.createElement('option');
            option.value = seller;
            option.textContent = seller;
            select.appendChild(option);
        });
    } catch (error) {
        console.error('판매자 목록 로드 실패:', error);
    }
}

async function loadYears() {
    const table = window.appState.currentTable;
    const endpoint = table === 'data_ace' ? '/api/ACE/years' : '/api/ESSA/years';
    
    try {
        const response = await fetch(endpoint);
        const data = await response.json();
        
        const select = document.getElementById('listYear');
        select.innerHTML = '<option value="">전체 연도</option>';
        
        data.years.forEach(year => {
            const option = document.createElement('option');
            option.value = year;
            option.textContent = year + '년';
            select.appendChild(option);
        });
    } catch (error) {
        console.error('연도 목록 로드 실패:', error);
    }
}

async function searchList() {
    const table = window.appState.currentTable;
    const search = document.getElementById('listSearch').value;
    const seller = document.getElementById('listSeller').value;
    const year = document.getElementById('listYear').value;
    const month = document.getElementById('listMonth').value;
    
    const endpoint = table === 'data_ace' ? '/api/ACE/list' : '/api/ESSA/list';
    const params = new URLSearchParams({
        page: currentPage,
        size: pageSize,
        search: search,
        seller: seller,
        year: year,
        month: month
    });
    
    try {
        const response = await fetch(`${endpoint}?${params}`);
        const result = await response.json();
        
        displayList(result.data);
        updatePagination(result.page, result.total_pages, result.total);
    } catch (error) {
        console.error('목록 조회 실패:', error);
        alert('데이터를 불러오는 중 오류가 발생했습니다.');
    }
}

function displayList(data) {
    const tbody = document.querySelector('#listTable tbody');
    tbody.innerHTML = '';
    
    if (!data || data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;">데이터가 없습니다.</td></tr>';
        return;
    }
    
    data.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${row.날짜 || ''}</td>
            <td>${row.판매자 || ''}</td>
            <td>${row.고객명 || ''}</td>
            <td>${row.품목 || ''}</td>
            <td>${row.수량 || 0}</td>
            <td>${formatNumber(row.단가)}</td>
            <td>${formatNumber(row.금액)}</td>
            <td>${row.비고 || ''}</td>
        `;
        tbody.appendChild(tr);
    });
}

function updatePagination(page, total, totalCount) {
    currentPage = page;
    totalPages = total;
    
    document.getElementById('pageInfo').textContent = `${page} / ${total} (총 ${totalCount}건)`;
    document.getElementById('prevPage').disabled = page <= 1;
    document.getElementById('nextPage').disabled = page >= total;
}

function changePage(delta) {
    const newPage = currentPage + delta;
    if (newPage >= 1 && newPage <= totalPages) {
        currentPage = newPage;
        searchList();
    }
}

function formatNumber(num) {
    if (num === null || num === undefined) return '0';
    return Number(num).toLocaleString('ko-KR');
}

// 테이블 변경 시 재로드
export function reloadListData() {
    currentPage = 1;
    loadSellers();
    loadYears();
    searchList();
}
