/**
 * 고객 조회 모듈
 */

export function initCustomerModule() {
    console.log('고객 모듈 초기화');
    
    const searchBtn = document.getElementById('customerSearchBtn');
    const searchInput = document.getElementById('customerSearch');
    
    if (searchBtn) {
        searchBtn.addEventListener('click', searchCustomers);
    }
    
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                searchCustomers();
            }
        });
    }
}

async function searchCustomers() {
    const keyword = document.getElementById('customerSearch').value.trim();
    const table = window.appState.currentTable;
    
    if (!keyword) {
        alert('검색어를 입력해주세요.');
        return;
    }
    
    try {
        const response = await fetch(
            `/api/customers/search?keyword=${encodeURIComponent(keyword)}&table=${table}`
        );
        
        if (!response.ok) {
            throw new Error('고객 검색 실패');
        }
        
        const result = await response.json();
        displayCustomers(result.data);
        
        // 이력 숨기기
        document.getElementById('customerHistory').style.display = 'none';
        
    } catch (error) {
        console.error('고객 검색 오류:', error);
        alert('고객 검색 중 오류가 발생했습니다.');
    }
}

function displayCustomers(customers) {
    const tbody = document.querySelector('#customerTable tbody');
    tbody.innerHTML = '';
    
    if (customers.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5">검색 결과가 없습니다.</td></tr>';
        return;
    }
    
    customers.forEach(customer => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${customer.고객명}</td>
            <td>${window.formatNumber(customer.purchase_count)}</td>
            <td>${window.formatCurrency(customer.total_amount)}</td>
            <td>${window.formatDate(customer.last_purchase)}</td>
            <td>
                <button class="btn-detail" data-customer="${customer.고객명}">
                    상세보기
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    // 상세보기 버튼 이벤트
    document.querySelectorAll('.btn-detail').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const customerName = e.target.dataset.customer;
            loadCustomerHistory(customerName);
        });
    });
}

async function loadCustomerHistory(customerName) {
    const table = window.appState.currentTable;
    
    try {
        const response = await fetch(
            `/api/customers/${encodeURIComponent(customerName)}/history?table=${table}`
        );
        
        if (!response.ok) {
            throw new Error('고객 이력 로드 실패');
        }
        
        const result = await response.json();
        displayCustomerHistory(customerName, result.data);
        
    } catch (error) {
        console.error('고객 이력 로드 오류:', error);
        alert('고객 이력을 불러오는 중 오류가 발생했습니다.');
    }
}

function displayCustomerHistory(customerName, history) {
    const historyDiv = document.getElementById('customerHistory');
    const historyName = document.getElementById('historyCustomerName');
    const tbody = document.querySelector('#historyTable tbody');
    
    historyName.textContent = `${customerName} 고객 구매 이력`;
    tbody.innerHTML = '';
    
    if (history.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7">구매 이력이 없습니다.</td></tr>';
    } else {
        history.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${window.formatDate(item.날짜)}</td>
                <td>${item.판매자 || '-'}</td>
                <td>${item.품목 || '-'}</td>
                <td>${window.formatNumber(item.수량)}</td>
                <td>${window.formatCurrency(item.단가)}</td>
                <td>${window.formatCurrency(item.금액)}</td>
                <td>${item.비고 || '-'}</td>
            `;
            tbody.appendChild(tr);
        });
    }
    
    historyDiv.style.display = 'block';
    historyDiv.scrollIntoView({ behavior: 'smooth' });
}
