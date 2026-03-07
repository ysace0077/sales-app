/**
 * 메인 JavaScript - 탭 전환 및 초기화
 */
import { initListModule, reloadListData } from './list-module.js';
import { initReportModule } from './report-module.js';
import { initCalendarModule } from './calendar-module.js';
import { initCustomerModule } from './customer-module.js';

// 전역 상태
window.appState = {
    currentTable: 'data_ace',
    currentTab: 'list'
};

// 탭 전환
function switchTab(tabName) {
    // 모든 탭 버튼 비활성화
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // 모든 탭 컨텐츠 숨기기
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // 선택된 탭 활성화
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
    document.getElementById(`${tabName}-tab`).classList.add('active');
    
    window.appState.currentTab = tabName;
}

// 테이블 선택 변경
function handleTableChange(e) {
    window.appState.currentTable = e.target.value;
    console.log('테이블 변경:', window.appState.currentTable);
    
    // 현재 탭에 따라 데이터 재로드
    if (window.appState.currentTab === 'list') {
        reloadListData();
    }
}

// 날짜 포맷 유틸리티
window.formatDate = function(date) {
    if (!date) return '';
    const d = new Date(date);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
};

// 숫자 포맷 유틸리티
window.formatNumber = function(num) {
    if (!num) return '0';
    return Number(num).toLocaleString('ko-KR');
};

// 금액 포맷 유틸리티
window.formatCurrency = function(amount) {
    if (!amount) return '0원';
    return `${Number(amount).toLocaleString('ko-KR')}원`;
};

// 초기화
document.addEventListener('DOMContentLoaded', () => {
    console.log('애플리케이션 초기화 시작');
    
    // 탭 버튼 이벤트
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const tabName = e.target.dataset.tab;
            switchTab(tabName);
        });
    });
    
    // 테이블 선택 이벤트
    document.getElementById('tableSelect').addEventListener('change', handleTableChange);
    
    // 각 모듈 초기화
    initListModule();
    initReportModule();
    initCalendarModule();
    initCustomerModule();
    
    // 기본 날짜 설정 (최근 30일)
    const today = new Date();
    const thirtyDaysAgo = new Date(today);
    thirtyDaysAgo.setDate(today.getDate() - 30);
    
    const reportStartDate = document.getElementById('reportStartDate');
    const reportEndDate = document.getElementById('reportEndDate');
    
    if (reportStartDate && reportEndDate) {
        reportStartDate.value = formatDate(thirtyDaysAgo);
        reportEndDate.value = formatDate(today);
    }
    
    console.log('애플리케이션 초기화 완료');
});
