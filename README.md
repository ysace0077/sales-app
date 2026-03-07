# 판매 데이터 관리 시스템 v2.0

ACE와 ESSA 두 브랜드의 판매 데이터를 관리하는 웹 기반 시스템입니다.

## 🌐 배포 정보

- **배포 URL**: https://sales-app-hhlx.onrender.com
- **배포 플랫폼**: Render
- **데이터베이스**: Supabase (PostgreSQL)
- **상태**: ✅ 운영 중

## ✨ 주요 기능

- 📋 **목록 조회**: 실시간 검색, 필터링, 페이지네이션 (ACE/ESSA 브랜드별)
- 📅 **매출 캘린더**: 월별 캘린더 뷰, 일별 매출 시각화
- 📊 **매출 리포트**: Python matplotlib 기반 차트 분석 (판매자별, 일별 트렌드)
- 👥 **고객 조회**: 고객별 구매 이력 및 통계

## �️ 데이터베이스 구조

### 테이블
- `data_ace`: ACE 브랜드 판매 데이터
- `data_essa`: ESSA 브랜드 판매 데이터

### 컬럼 매핑
| 표시명 | 실제 컬럼명 | 타입 | 설명 |
|--------|-------------|------|------|
| 날짜 | 판매일 | TEXT | DATE로 캐스팅 |
| 금액 | 할인가 | INTEGER | 판매 금액 |
| 판매자 | 판매자 | TEXT | 판매자 이름 |
| 고객명 | 고객명 | TEXT | 고객 이름 |
| 품목 | 상품명 | TEXT | 상품명 |
| 수량 | 수량 | INTEGER | 판매 수량 |
| 단가 | 할인가 | INTEGER | 단가 |
| 비고 | 구매용도 | TEXT | 구매 용도 |

## 🚀 로컬 실행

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

또는 Windows에서:
```bash
run.bat
```

### 4. 접속
브라우저에서 http://localhost:8000 접속

## 📁 프로젝트 구조

```
sales_app/
├── config.py              # 설정 관리 (DB 연결 정보)
├── server.py              # FastAPI 서버 (메인 API)
├── upload_excel.py        # Excel 데이터 업로드 유틸리티
├── requirements.txt       # Python 패키지 목록
├── .python-version        # Python 버전 (3.11.9)
├── runtime.txt           # Render 배포용 Python 버전
├── .env.example          # 환경 변수 예시
├── .gitignore            # Git 제외 파일
├── README.md             # 프로젝트 문서
├── run.bat               # Windows 실행 스크립트
└── static/
    ├── index.html        # 메인 HTML (탭 UI)
    ├── css/
    │   └── styles.css    # 스타일시트
    └── js/
        ├── main.js              # 메인 로직 및 탭 관리
        ├── calendar-module.js   # 매출 캘린더 모듈
        ├── report-module.js     # 매출 리포트 모듈
        └── customer-module.js   # 고객 조회 모듈
```

## 🔧 기술 스택

- **Backend**: FastAPI, Python 3.11.9
- **Database**: PostgreSQL (Supabase)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Charts**: matplotlib (Python, server-side rendering)
- **Deployment**: Render (자동 배포)
- **Version Control**: Git, GitHub

## 📊 API 엔드포인트

### 공통 API
- `GET /api/sales/summary` - 매출 요약 통계
- `GET /api/sales/by-seller` - 판매자별 매출
- `GET /api/sales/daily` - 일별 매출 상세
- `GET /api/calendar/monthly` - 월별 캘린더 데이터
- `GET /api/customers/search` - 고객 검색
- `GET /api/customers/{name}/history` - 고객 구매 이력
- `GET /api/chart/seller-sales` - 판매자별 차트 (PNG)
- `GET /api/chart/daily-trend` - 일별 트렌드 차트 (PNG)

### ACE 전용 API
- `GET /api/ACE/list` - ACE 목록 조회
- `GET /api/ACE/sellers-list` - 판매자 목록
- `GET /api/ACE/years` - 연도 목록
- `GET /api/ACE/purposes` - 품목 목록

### ESSA 전용 API
- `GET /api/ESSA/list` - ESSA 목록 조회
- `GET /api/ESSA/sellers-list` - 판매자 목록
- `GET /api/ESSA/years` - 연도 목록
- `GET /api/ESSA/purposes` - 품목 목록

## 🔐 보안

- PostgreSQL 연결 정보는 `config.py`에 하드코딩 (환경 변수 사용 권장)
- `.gitignore`로 민감 정보 제외
- CORS 설정 필요 시 추가

## 🐛 알려진 이슈

- ⚠️ 차트에서 한글 폰트가 깨질 수 있음 (Render 환경에 한글 폰트 미설치)
- 해결: 경고 메시지는 억제되었으나, 차트의 한글은 네모 박스로 표시될 수 있음

## 📝 최근 업데이트

### v2.0 (2026-03-07)
- ✅ 판매 금액 매핑을 "합계"에서 "할인가"로 변경
- ✅ TRIM 함수 제거 (integer 타입 호환성 개선)
- ✅ data_ace, data_essa 모두 정상 작동
- ✅ 모든 API 200 OK 응답
- ✅ matplotlib 한글 폰트 경고 억제

### v1.0 (2026-03-06)
- ✅ sales_app과 sales_integrated_viewer 통합
- ✅ Python matplotlib 기반 차트 생성
- ✅ 3개 탭 추가: 매출 캘린더, 매출 리포트, 고객 조회
- ✅ Render 배포 완료
- ✅ PostgreSQL 테이블명 소문자 통일 (data_ace, data_essa)

## 📞 문의

프로젝트 관련 문의사항은 GitHub Issues를 이용해주세요.

## 📄 라이선스

내부 사용 목적
