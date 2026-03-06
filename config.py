"""
환경 변수 및 설정 관리
"""
import os
from pathlib import Path

# .env 파일 로드 시도
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent / '.env'
    load_dotenv(dotenv_path=env_path)
except ImportError:
    print("Warning: python-dotenv not installed. Using environment variables or defaults.")

# 데이터베이스 설정
DB_PATH = os.getenv('DB_PATH', r"G:\내 드라이브\SQL_DATA\sales_data.db")

# 서버 설정
SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
SERVER_PORT = int(os.getenv('SERVER_PORT', '8000'))

# PostgreSQL (Supabase) 설정
PG_HOST = os.getenv('PG_HOST', 'aws-1-ap-northeast-2.pooler.supabase.com')
PG_USER = os.getenv('PG_USER', 'postgres.cepeweianvazyigbyyem')
PG_PASS = os.getenv('PG_PASS', 'acebed6540077')
PG_DB = os.getenv('PG_DB', 'postgres')
PG_PORT = int(os.getenv('PG_PORT', '6543'))

# 엑셀 파일 경로
EXCEL_PATH = os.getenv('EXCEL_PATH', r"C:\Users\3vict\Dropbox\data\SQUARE_DATA\판매일보양식_2023년.xlsx")

# 판매자 목록
SELLERS = ["전광훈", "이호만", "이창훈", "박정은", "김승진", "임재상", "김경선", "강민주", "오희정"]

# 테이블 이름 (따옴표로 감싸서 대소문자 구분)
TABLE_ACE = '"data_ACE"'
TABLE_ESSA = '"data_ESSA"'

# 설정 확인
print(f"Config loaded - DB: {PG_HOST}:{PG_PORT}")
