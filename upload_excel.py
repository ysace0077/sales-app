"""
엑셀 데이터를 PostgreSQL로 업로드하는 스크립트
"""
import openpyxl
import psycopg2
from datetime import datetime
from config import PG_HOST, PG_USER, PG_PASS, PG_DB, PG_PORT, EXCEL_PATH, TABLE_ACE, TABLE_ESSA

def create_table_if_not_exists(cursor, table_name):
    """테이블이 없으면 생성"""
    create_table_query = f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        id SERIAL PRIMARY KEY,
        날짜 DATE,
        판매자 VARCHAR(50),
        고객명 VARCHAR(100),
        품목 VARCHAR(200),
        수량 INTEGER,
        단가 INTEGER,
        금액 INTEGER,
        비고 TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE INDEX IF NOT EXISTS idx_{table_name}_날짜 ON {table_name}(날짜);
    CREATE INDEX IF NOT EXISTS idx_{table_name}_판매자 ON {table_name}(판매자);
    CREATE INDEX IF NOT EXISTS idx_{table_name}_고객명 ON {table_name}(고객명);
    """
    cursor.execute(create_table_query)
    print(f"✓ 테이블 {table_name} 준비 완료")

def upload_excel_to_postgres(excel_path, table_name):
    """엑셀 파일을 PostgreSQL에 업로드"""
    try:
        # PostgreSQL 연결
        conn = psycopg2.connect(
            host=PG_HOST,
            user=PG_USER,
            password=PG_PASS,
            database=PG_DB,
            port=PG_PORT
        )
        cursor = conn.cursor()
        
        # 테이블 생성
        create_table_if_not_exists(cursor, table_name)
        
        # 엑셀 파일 열기
        wb = openpyxl.load_workbook(excel_path, data_only=True)
        
        total_inserted = 0
        
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            print(f"\n처리 중: {sheet_name}")
            
            # 헤더 찾기 (첫 번째 행에서 '날짜' 찾기)
            header_row = None
            for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=10), start=1):
                if any(cell.value and '날짜' in str(cell.value) for cell in row):
                    header_row = row_idx
                    break
            
            if not header_row:
                print(f"  ⚠️ 헤더를 찾을 수 없습니다. 건너뜁니다.")
                continue
            
            # 헤더 읽기
            headers = [cell.value for cell in sheet[header_row]]
            
            # 컬럼 인덱스 찾기
            col_indices = {}
            for idx, header in enumerate(headers):
                if header:
                    header_str = str(header).strip()
                    if '날짜' in header_str:
                        col_indices['날짜'] = idx
                    elif '판매자' in header_str:
                        col_indices['판매자'] = idx
                    elif '고객명' in header_str or '고객' in header_str:
                        col_indices['고객명'] = idx
                    elif '품목' in header_str:
                        col_indices['품목'] = idx
                    elif '수량' in header_str:
                        col_indices['수량'] = idx
                    elif '단가' in header_str:
                        col_indices['단가'] = idx
                    elif '금액' in header_str:
                        col_indices['금액'] = idx
                    elif '비고' in header_str:
                        col_indices['비고'] = idx
            
            if '날짜' not in col_indices:
                print(f"  ⚠️ 필수 컬럼(날짜)이 없습니다. 건너뜁니다.")
                continue
            
            # 데이터 삽입
            inserted_count = 0
            for row in sheet.iter_rows(min_row=header_row + 1):
                try:
                    # 날짜 값 확인
                    date_cell = row[col_indices['날짜']].value
                    if not date_cell:
                        continue
                    
                    # 날짜 변환
                    if isinstance(date_cell, datetime):
                        date_value = date_cell.date()
                    elif isinstance(date_cell, str):
                        date_value = datetime.strptime(date_cell, '%Y-%m-%d').date()
                    else:
                        continue
                    
                    # 데이터 추출
                    data = {
                        '날짜': date_value,
                        '판매자': row[col_indices.get('판매자', 0)].value if '판매자' in col_indices else None,
                        '고객명': row[col_indices.get('고객명', 0)].value if '고객명' in col_indices else None,
                        '품목': row[col_indices.get('품목', 0)].value if '품목' in col_indices else None,
                        '수량': row[col_indices.get('수량', 0)].value if '수량' in col_indices else 0,
                        '단가': row[col_indices.get('단가', 0)].value if '단가' in col_indices else 0,
                        '금액': row[col_indices.get('금액', 0)].value if '금액' in col_indices else 0,
                        '비고': row[col_indices.get('비고', 0)].value if '비고' in col_indices else None
                    }
                    
                    # 금액이 0이면 건너뛰기
                    if not data['금액'] or data['금액'] == 0:
                        continue
                    
                    # 데이터 삽입
                    insert_query = f"""
                        INSERT INTO {table_name} 
                        (날짜, 판매자, 고객명, 품목, 수량, 단가, 금액, 비고)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    cursor.execute(insert_query, (
                        data['날짜'], data['판매자'], data['고객명'], data['품목'],
                        data['수량'], data['단가'], data['금액'], data['비고']
                    ))
                    inserted_count += 1
                    
                except Exception as e:
                    print(f"  ⚠️ 행 처리 오류: {e}")
                    continue
            
            print(f"  ✓ {inserted_count}개 행 삽입 완료")
            total_inserted += inserted_count
        
        conn.commit()
        print(f"\n✅ 총 {total_inserted}개 데이터 업로드 완료!")
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

if __name__ == "__main__":
    print("=" * 50)
    print("엑셀 데이터 업로드 시작")
    print("=" * 50)
    
    # ACE 테이블에 업로드
    print(f"\n📁 파일: {EXCEL_PATH}")
    print(f"📊 테이블: {TABLE_ACE}")
    
    upload_excel_to_postgres(EXCEL_PATH, TABLE_ACE)
    
    print("\n" + "=" * 50)
    print("업로드 완료")
    print("=" * 50)
