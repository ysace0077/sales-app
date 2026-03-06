/**
 * 매출 캘린더 모듈
 */

let currentYear = new Date().getFullYear();
let currentMonth = new Date().getMonth() + 1;

export function initCalendarModule() {
    console.log('캘린더 모듈 초기화');
    
    document.getElementById('prevMonth').addEventListener('click', () => {
        changeMonth(-1);
    });
    
    document.getElementById('nextMonth').addEventListener('click', () => {
        changeMonth(1);
    });
    
    renderCalendar();
}

function changeMonth(delta) {
    currentMonth += delta;
    if (currentMonth > 12) {
        currentMonth = 1;
        currentYear++;
    } else if (currentMonth < 1) {
        currentMonth = 12;
        currentYear--;
    }
    renderCalendar();
}

async function renderCalendar() {
    document.getElementById('currentMonth').textContent = 
        `${currentYear}년 ${currentMonth}월`;
    
    const table = window.appState.currentTable;
    
    try {
        const response = await fetch(
            `/api/calendar/monthly?year=${currentYear}&month=${currentMonth}&table=${table}`
        );
        
        if (!response.ok) {
            throw new Error('캘린더 데이터 로드 실패');
        }
        
        const result = await response.json();
        const salesData = {};
        
        result.data.forEach(item => {
            const day = new Date(item.날짜).getDate();
            salesData[day] = {
                total: item.daily_total,
                count: item.count
            };
        });
        
        drawCalendar(salesData);
        
    } catch (error) {
        console.error('캘린더 로드 오류:', error);
        drawCalendar({});
    }
}

function drawCalendar(salesData) {
    const calendar = document.getElementById('calendar');
    calendar.innerHTML = '';
    
    // 요일 헤더
    const weekdays = ['일', '월', '화', '수', '목', '금', '토'];
    weekdays.forEach(day => {
        const dayHeader = document.createElement('div');
        dayHeader.className = 'calendar-day-header';
        dayHeader.textContent = day;
        calendar.appendChild(dayHeader);
    });
    
    // 첫 날의 요일
    const firstDay = new Date(currentYear, currentMonth - 1, 1).getDay();
    
    // 해당 월의 마지막 날
    const lastDate = new Date(currentYear, currentMonth, 0).getDate();
    
    // 빈 칸 채우기
    for (let i = 0; i < firstDay; i++) {
        const emptyCell = document.createElement('div');
        emptyCell.className = 'calendar-day empty';
        calendar.appendChild(emptyCell);
    }
    
    // 날짜 채우기
    for (let day = 1; day <= lastDate; day++) {
        const dayCell = document.createElement('div');
        dayCell.className = 'calendar-day';
        
        const dayNumber = document.createElement('div');
        dayNumber.className = 'day-number';
        dayNumber.textContent = day;
        dayCell.appendChild(dayNumber);
        
        if (salesData[day]) {
            const salesInfo = document.createElement('div');
            salesInfo.className = 'sales-info';
            salesInfo.innerHTML = `
                <div class="sales-amount">${window.formatCurrency(salesData[day].total)}</div>
                <div class="sales-count">${salesData[day].count}건</div>
            `;
            dayCell.appendChild(salesInfo);
            dayCell.classList.add('has-sales');
            
            dayCell.addEventListener('click', () => {
                showDayDetail(day, salesData[day]);
            });
        }
        
        calendar.appendChild(dayCell);
    }
}

async function showDayDetail(day, salesInfo) {
    const dateStr = `${currentYear}-${String(currentMonth).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
    const table = window.appState.currentTable;
    
    try {
        const response = await fetch(
            `/api/sales/daily?start_date=${dateStr}&end_date=${dateStr}&table=${table}`
        );
        
        if (!response.ok) {
            throw new Error('상세 데이터 로드 실패');
        }
        
        const result = await response.json();
        
        const detailDiv = document.getElementById('dayDetail');
        const detailDate = document.getElementById('detailDate');
        const detailContent = document.getElementById('detailContent');
        
        detailDate.textContent = `${currentYear}년 ${currentMonth}월 ${day}일 매출 상세`;
        
        let html = `
            <div class="detail-summary">
                <p>총 매출: ${window.formatCurrency(salesInfo.total)}</p>
                <p>거래 건수: ${salesInfo.count}건</p>
            </div>
            <table class="detail-table">
                <thead>
                    <tr>
                        <th>판매자</th>
                        <th>고객명</th>
                        <th>품목</th>
                        <th>수량</th>
                        <th>금액</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        result.data.forEach(item => {
            html += `
                <tr>
                    <td>${item.판매자 || '-'}</td>
                    <td>${item.고객명 || '-'}</td>
                    <td>${item.품목 || '-'}</td>
                    <td>${window.formatNumber(item.수량)}</td>
                    <td>${window.formatCurrency(item.금액)}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        detailContent.innerHTML = html;
        detailDiv.style.display = 'block';
        
    } catch (error) {
        console.error('상세 데이터 로드 오류:', error);
        alert('상세 데이터를 불러오는 중 오류가 발생했습니다.');
    }
}
