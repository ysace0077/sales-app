/**
 * 메인 JavaScript - 사이드바 네비게이션 및 초기화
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

// 스토어 전환 (ACE/ESSA)
function switchStore(store) {
    window.appState.currentTable = store === 'ACE' ? 'data_ace' : 'data_essa';
    
    const isAce = store === 'ACE';
    document.getElementById('header-title').textContent = store + ' 매장';
    document.getElementById('header-title').style.color = isAce ? 'var(--ace)' : 'var(--essa)';
    
    // 버튼 스타일
    document.getElementById('btn-ace').className = 'btn btn-sm ' + (isAce ? 'btn-primary' : 'btn-ghost');
    document.getElementById('btn-essa').className = 'btn btn-sm ' + (!isAce ? 'btn-essa' : 'btn-ghost');
    
    // 사이드바 active 색상
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.remove('ace', 'essa');
    });
    const activeNav = document.querySelector('.nav-item.active');
    if (activeNav) {
        activeNav.classList.add(isAce ? 'ace' : 'essa');
    }
    
    // 현재 탭 데이터 재로드
    if (window.appState.currentTab === 'list') {
        reloadListData();
    }
}

// 페이지 전환
function showPage(page) {
    // 모든 탭 컨텐츠 숨기기
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // 선택된 탭 활성화
    const tabEl = document.getElementById(`${page}-tab`);
    if (tabEl) {
        tabEl.classList.add('active');
    }
    
    // 사이드바 active 상태
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.remove('active', 'ace', 'essa');
    });
    const navEl = document.getElementById(`nav-${page}`);
    if (navEl) {
        navEl.classList.add('active');
        navEl.classList.add(window.appState.currentTable === 'data_ace' ? 'ace' : 'essa');
    }
    
    window.appState.currentTab = page;
    
    // 페이지별 초기화
    if (page === 'calendar') initCalendarModule().catch(e => console.error('캘린더 오류:', e));
    if (page === 'report') initReportModule().catch(e => console.error('리포트 오류:', e));
    if (page === 'customer') initCustomerModule().catch(e => console.error('고객조회 오류:', e));
    if (page === 'list') reloadListData();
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
    
    // 스토어 전환 버튼
    document.getElementById('btn-ace').addEventListener('click', () => switchStore('ACE'));
    document.getElementById('btn-essa').addEventListener('click', () => switchStore('ESSA'));
    
    // 사이드바 네비게이션
    document.getElementById('nav-list').addEventListener('click', () => showPage('list'));
    document.getElementById('nav-report').addEventListener('click', () => showPage('report'));
    document.getElementById('nav-calendar').addEventListener('click', () => showPage('calendar'));
    document.getElementById('nav-customer').addEventListener('click', () => showPage('customer'));
    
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
