# 판매 데이터 관리 시스템

ACE와 ESSA 두 브랜드의 판매 데이터를 관리하는 웹 기반 시스템입니다.

## ✨ 주요 기능

- 📋 **목록 조회**: 실시간 검색, 필터링, 페이지네이션
- ➕ **신규 입력**: 단계별 입력 폼, 자동 계산
- 📅 **매출 캘린더**: 월별 캘린더 뷰, 일별 매출 시각화
- 📊 **매출 리포트**: Python 차트 기반 분석
- 👥 **고객 조회**: 고객별 구매 이력 검색

## 🚀 설치 및 실행

### 1. 패키지 설치
```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정
`.env.example` 파일을 `.env`로 복사하고 값을 수정하세요.

```bash
cp .env.example .env
```

### 3. 서버 실행
```bash
python server.py
```

### 4. 접속
브라우저에서 http://localhost:8000 접속

## 📁 프로젝트 구조

```
sales_app/
├── config.py              # 설정 관리
├── server.py              # FastAPI 서버
├── upload_excel.py        # 데이터 업로드
├── requirements.txt       # 패키지 목록
├── .env.example          # 환경 변수 예시
├── .gitignore            # Git 제외 파일
├── README.md             # 프로젝트 문서
└── static/
    ├── index.html        # 메인 HTML
    ├── css/
    │   └── styles.css    # 스타일시트
    └── js/
        ├── main.js       # 메인 로직
        ├── calendar-module.js
        ├── report-module.js
        └── customer-module.js
```

## 🔧 기술 스택

- **Backend**: FastAPI, PostgreSQL (Supabase)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Charts**: matplotlib (Python)
- **Database**: PostgreSQL

## 📝 라이선스

내부 사용 목적

## 👤 개발자

프로젝트_01
