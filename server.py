"""
판매 데이터 관리 시스템 - FastAPI 서버
PostgreSQL (Supabase) 연동
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
from typing import Optional
import io
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Matplotlib 설정
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    try:
        plt.rcParams['font.family'] = 'DejaVu Sans'
    except:
        pass
    plt.rcParams['axes.unicode_minus'] = False
except Exception as e:
    logger.error(f"Matplotlib setup warning: {e}")

from config import PG_HOST, PG_USER, PG_PASS, PG_DB, PG_PORT, TABLE_ACE, TABLE_ESSA, SELLERS
import os

app = FastAPI(title="Sales Data Management System")

# 정적 파일 서빙 (폴더가 있을 때만)
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")
else:
    logger.warning("static folder not found")

# 허용된 테이블 화이트리스트 (SQL 인젝션 방지)
ALLOWED_TABLES = {"data_ace", "data_essa"}

def safe_table(name: str) -> str:
    """테이블명 소문자 변환 후 화이트리스트 검증"""
    normalized = name.lower()
    if normalized not in ALLOWED_TABLES:
        raise HTTPException(status_code=400, detail=f"허용되지 않은 테이블: {name}")
    return f'"{normalized}"'

def get_db_connection():
    """PostgreSQL 데이터베이스 연결"""
    try:
        conn = psycopg2.connect(
            host=PG_HOST,
            user=PG_USER,
            password=PG_PASS,
            database=PG_DB,
            port=PG_PORT
        )
        return conn
    except Exception as e:
        print(f"DB 연결 오류: {e}")
        raise HTTPException(status_code=500, detail=f"데이터베이스 연결 실패: {str(e)}")

@app.on_event("startup")
async def startup_event():
    """서버 시작 시 DB 연결 테스트"""
    print("=" * 60)
    print("Sales Data Management System v2.0")
    print("=" * 60)
    print(f"DB Host: {PG_HOST}:{PG_PORT}")
    print(f"DB User: {PG_USER}")
    print("=" * 60)
    print("Starting server...")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
        tables = [row[0] for row in cursor.fetchall()]
        print(f"DB connected! Tables: {tables}")
        # 컬럼명도 함께 출력
        for tbl in tables:
            cursor.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema='public' AND table_name=%s
                ORDER BY ordinal_position
            """, (tbl,))
            cols = [r[0] for r in cursor.fetchall()]
            print(f"  {tbl} columns: {cols}")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"DB connection failed: {e}")

@app.get("/")
async def read_root():
    """메인 페이지"""
    return FileResponse("static/index.html")

@app.get("/test/db")
async def test_db():
    """DB 연결 테스트"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f'SELECT COUNT(*) FROM "{TABLE_ACE}"')
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return {"status": "ok", "ace_count": count}
    except Exception as e:
        logger.error(f"DB test error: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}

@app.get("/test/columns")
async def test_columns():
    """실제 DB 컬럼명 확인 (디버그용)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        result = {}
        for tbl in ["data_ace", "data_essa"]:
            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %s
                ORDER BY ordinal_position
            """, (tbl,))
            result[tbl] = [{"name": row[0], "type": row[1]} for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

# ACE 데이터 API
@app.get("/api/ACE/list")
async def get_ace_list(
    search: str = Query(""),
    seller: str = Query(""),
    year: str = Query(""),
    month: str = Query(""),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200)
):
    """ACE 데이터 목록 조회"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        where_clauses = []
        params = []

        if search:
            where_clauses.append('("고객명" LIKE %s OR "품목" LIKE %s)')
            params.extend([f'%{search}%', f'%{search}%'])

        if seller:
            where_clauses.append('"판매자" = %s')
            params.append(seller)

        if year and month:
            where_clauses.append('EXTRACT(YEAR FROM "날짜") = %s AND EXTRACT(MONTH FROM "날짜") = %s')
            params.extend([int(year), int(month)])
        elif year:
            where_clauses.append('EXTRACT(YEAR FROM "날짜") = %s')
            params.append(int(year))

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        tbl = f'"{TABLE_ACE}"'

        count_query = f'SELECT COUNT(*) as total FROM {tbl} WHERE {where_sql}'
        cursor.execute(count_query, params)
        total = cursor.fetchone()['total']

        offset = (page - 1) * size
        query = f"""
            SELECT "날짜", "판매자", "고객명", "품목", "수량", "단가", "금액", "비고"
            FROM {tbl}
            WHERE {where_sql}
            ORDER BY "날짜" DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, params + [size, offset])
        results = cursor.fetchall()

        for row in results:
            if row.get('날짜'):
                row['날짜'] = str(row['날짜'])

        return {
            "data": results,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size
        }
    except Exception as e:
        print(f"Error in get_ace_list: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn:
            conn.close()

@app.get("/api/ACE/sellers-list")
async def get_sellers_list():
    """판매자 목록"""
    return {"sellers": SELLERS}

@app.get("/api/ACE/years")
async def get_years():
    """연도 목록"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f'SELECT DISTINCT EXTRACT(YEAR FROM "날짜") as year FROM "{TABLE_ACE}" ORDER BY year DESC'
        cursor.execute(query)
        years = [int(row[0]) for row in cursor.fetchall()]
        return {"years": years}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/ACE/purposes")
async def get_purposes():
    """용도 목록 (품목 기반)"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f'SELECT DISTINCT "품목" FROM "{TABLE_ACE}" WHERE "품목" IS NOT NULL AND "품목" != \'\' ORDER BY "품목"'
        cursor.execute(query)
        purposes = [row[0] for row in cursor.fetchall() if row[0] and str(row[0]).strip()]
        return {"purposes": purposes[:50] if purposes else []}
    except Exception as e:
        print(f"purposes 조회 오류: {e}")
        return {"purposes": []}
    finally:
        if conn:
            conn.close()

@app.get("/api/ACE/customer-filters")
async def get_customer_filters():
    """고객 필터 목록"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f'SELECT DISTINCT "고객명" FROM "{TABLE_ACE}" WHERE "고객명" IS NOT NULL ORDER BY "고객명" LIMIT 100'
        cursor.execute(query)
        customers = [row[0] for row in cursor.fetchall() if row[0]]
        return {"customers": customers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/ACE/calendar")
async def get_calendar(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    seller: str = Query("")
):
    """월별 캘린더 데이터"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        where_clauses = [
            'EXTRACT(YEAR FROM "날짜") = %s',
            'EXTRACT(MONTH FROM "날짜") = %s'
        ]
        params = [year, month]

        if seller:
            where_clauses.append('"판매자" = %s')
            params.append(seller)

        where_sql = " AND ".join(where_clauses)

        query = f"""
            SELECT "날짜", SUM("금액") as daily_total, COUNT(*) as count
            FROM "{TABLE_ACE}"
            WHERE {where_sql}
            GROUP BY "날짜"
            ORDER BY "날짜"
        """
        cursor.execute(query, params)
        results = cursor.fetchall()
        return {"data": results if results else []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/sales/daily")
async def get_sales_daily(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ace")
):
    """일별 매출 데이터 조회"""
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT "날짜", "판매자", "고객명", "품목", "수량", "단가", "금액", "비고"
            FROM {tbl}
            WHERE "날짜" BETWEEN %s AND %s
            ORDER BY "날짜", "판매자"
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        return {"data": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/sales/summary")
async def get_sales_summary(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ace")
):
    """매출 요약 통계"""
    conn = None
    tbl = safe_table(table)
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT
                COUNT(*) as total_count,
                COALESCE(SUM("금액"), 0) as total_amount,
                COALESCE(AVG("금액"), 0) as avg_amount,
                COUNT(DISTINCT "고객명") as unique_customers,
                COUNT(DISTINCT "판매자") as active_sellers
            FROM {tbl}
            WHERE "날짜" BETWEEN %s AND %s
        """
        cursor.execute(query, (start_date, end_date))
        result = cursor.fetchone()
        return {
            "total_count": int(result['total_count']) if result['total_count'] else 0,
            "total_amount": float(result['total_amount']) if result['total_amount'] else 0,
            "avg_amount": float(result['avg_amount']) if result['avg_amount'] else 0,
            "unique_customers": int(result['unique_customers']) if result['unique_customers'] else 0,
            "active_sellers": int(result['active_sellers']) if result['active_sellers'] else 0
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_sales_summary: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn:
            conn.close()

@app.get("/api/sales/by-seller")
async def get_sales_by_seller(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ace")
):
    """판매자별 매출 통계"""
    conn = None
    tbl = safe_table(table)
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT
                "판매자",
                COUNT(*) as count,
                SUM("금액") as total_amount,
                AVG("금액") as avg_amount
            FROM {tbl}
            WHERE "날짜" BETWEEN %s AND %s
            GROUP BY "판매자"
            ORDER BY total_amount DESC
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()

        serialized_results = []
        for row in results:
            serialized_results.append({
                "판매자": row['판매자'],
                "count": int(row['count']) if row.get('count') else 0,
                "total_amount": float(row['total_amount']) if row.get('total_amount') else 0,
                "avg_amount": float(row['avg_amount']) if row.get('avg_amount') else 0
            })
        return {"data": serialized_results}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in get_sales_by_seller: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn:
            conn.close()

@app.get("/api/chart/seller-sales")
async def get_seller_sales_chart(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ace")
):
    """판매자별 매출 차트"""
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT "판매자", SUM("금액") as total
            FROM {tbl}
            WHERE "날짜" BETWEEN %s AND %s
            GROUP BY "판매자"
            ORDER BY total DESC
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()

        if not results:
            raise HTTPException(status_code=404, detail="데이터가 없습니다")

        sellers = [r['판매자'] for r in results]
        amounts = [float(r['total']) for r in results]

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(sellers, amounts, color='steelblue')
        ax.set_xlabel('Seller')
        ax.set_ylabel('Amount (KRW)')
        ax.set_title(f'Sales by Seller ({start_date} ~ {end_date})')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        return Response(content=buf.getvalue(), media_type="image/png")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/chart/daily-trend")
async def get_daily_trend_chart(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ace")
):
    """일별 매출 추이 차트"""
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT "날짜", SUM("금액") as total
            FROM {tbl}
            WHERE "날짜" BETWEEN %s AND %s
            GROUP BY "날짜"
            ORDER BY "날짜"
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()

        if not results:
            raise HTTPException(status_code=404, detail="데이터가 없습니다")

        dates = [str(r['날짜']) for r in results]
        amounts = [float(r['total']) for r in results]

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(dates, amounts, marker='o', linewidth=2, markersize=4)
        ax.set_xlabel('Date')
        ax.set_ylabel('Amount (KRW)')
        ax.set_title(f'Daily Sales Trend ({start_date} ~ {end_date})')
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        return Response(content=buf.getvalue(), media_type="image/png")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/customers/search")
async def search_customers(
    keyword: str = Query(..., min_length=1),
    table: str = Query("data_ace")
):
    """고객 검색"""
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT DISTINCT "고객명",
                   COUNT(*) as purchase_count,
                   SUM("금액") as total_amount,
                   MAX("날짜") as last_purchase
            FROM {tbl}
            WHERE "고객명" LIKE %s
            GROUP BY "고객명"
            ORDER BY total_amount DESC
        """
        cursor.execute(query, (f'%{keyword}%',))
        results = cursor.fetchall()
        return {"data": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/customers/{customer_name}/history")
async def get_customer_history(
    customer_name: str,
    table: str = Query("data_ace"),
    limit: int = Query(50, le=200)
):
    """고객 구매 이력"""
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT "날짜", "판매자", "품목", "수량", "단가", "금액", "비고"
            FROM {tbl}
            WHERE "고객명" = %s
            ORDER BY "날짜" DESC
            LIMIT %s
        """
        cursor.execute(query, (customer_name, limit))
        results = cursor.fetchall()
        return {"data": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/calendar/monthly")
async def get_monthly_calendar(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    table: str = Query("data_ace")
):
    """월별 캘린더 데이터"""
    conn = None
    tbl = safe_table(table)
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        query = f"""
            SELECT "날짜", SUM("금액") as daily_total, COUNT(*) as count
            FROM {tbl}
            WHERE EXTRACT(YEAR FROM "날짜") = %s
              AND EXTRACT(MONTH FROM "날짜") = %s
            GROUP BY "날짜"
            ORDER BY "날짜"
        """
        cursor.execute(query, (year, month))
        results = cursor.fetchall()

        serialized_results = []
        for row in results:
            serialized_results.append({
                "날짜": str(row['날짜']) if row.get('날짜') else None,
                "daily_total": float(row['daily_total']) if row.get('daily_total') else 0,
                "count": int(row['count']) if row.get('count') else 0
            })
        return {"data": serialized_results}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in get_monthly_calendar: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn:
            conn.close()

# ESSA 데이터 API
@app.get("/api/ESSA/list")
async def get_essa_list(
    search: str = Query(""),
    seller: str = Query(""),
    year: str = Query(""),
    month: str = Query(""),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200)
):
    """ESSA 데이터 목록 조회"""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        where_clauses = []
        params = []

        if search:
            where_clauses.append('("고객명" LIKE %s OR "품목" LIKE %s)')
            params.extend([f'%{search}%', f'%{search}%'])

        if seller:
            where_clauses.append('"판매자" = %s')
            params.append(seller)

        if year and month:
            where_clauses.append('EXTRACT(YEAR FROM "날짜") = %s AND EXTRACT(MONTH FROM "날짜") = %s')
            params.extend([int(year), int(month)])
        elif year:
            where_clauses.append('EXTRACT(YEAR FROM "날짜") = %s')
            params.append(int(year))

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        tbl = f'"{TABLE_ESSA}"'

        count_query = f'SELECT COUNT(*) as total FROM {tbl} WHERE {where_sql}'
        cursor.execute(count_query, params)
        total = cursor.fetchone()['total']

        offset = (page - 1) * size
        query = f"""
            SELECT "날짜", "판매자", "고객명", "품목", "수량", "단가", "금액", "비고"
            FROM {tbl}
            WHERE {where_sql}
            ORDER BY "날짜" DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, params + [size, offset])
        results = cursor.fetchall()

        for row in results:
            if row.get('날짜'):
                row['날짜'] = str(row['날짜'])

        return {
            "data": results,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size
        }
    except Exception as e:
        print(f"Error in get_essa_list: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn:
            conn.close()

@app.get("/api/ESSA/sellers-list")
async def get_essa_sellers_list():
    """ESSA 판매자 목록"""
    return {"sellers": SELLERS}

@app.get("/api/ESSA/years")
async def get_essa_years():
    """ESSA 연도 목록"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f'SELECT DISTINCT EXTRACT(YEAR FROM "날짜") as year FROM "{TABLE_ESSA}" ORDER BY year DESC'
        cursor.execute(query)
        years = [int(row[0]) for row in cursor.fetchall()]
        return {"years": years}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/ESSA/purposes")
async def get_essa_purposes():
    """ESSA 용도 목록"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f'SELECT DISTINCT "품목" FROM "{TABLE_ESSA}" WHERE "품목" IS NOT NULL AND "품목" != \'\' ORDER BY "품목"'
        cursor.execute(query)
        purposes = [row[0] for row in cursor.fetchall() if row[0] and str(row[0]).strip()]
        return {"purposes": purposes[:50] if purposes else []}
    except Exception as e:
        print(f"ESSA purposes 조회 오류: {e}")
        return {"purposes": []}
    finally:
        if conn:
            conn.close()

@app.get("/api/ESSA/customer-filters")
async def get_essa_customer_filters():
    """ESSA 고객 필터 목록"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        query = f'SELECT DISTINCT "고객명" FROM "{TABLE_ESSA}" WHERE "고객명" IS NOT NULL ORDER BY "고객명" LIMIT 100'
        cursor.execute(query)
        customers = [row[0] for row in cursor.fetchall() if row[0]]
        return {"customers": customers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/ESSA/calendar")
async def get_essa_calendar(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    seller: str = Query("")
):
    """ESSA 월별 캘린더 데이터"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        where_clauses = [
            'EXTRACT(YEAR FROM "날짜") = %s',
            'EXTRACT(MONTH FROM "날짜") = %s'
        ]
        params = [year, month]

        if seller:
            where_clauses.append('"판매자" = %s')
            params.append(seller)

        where_sql = " AND ".join(where_clauses)

        query = f"""
            SELECT "날짜", SUM("금액") as daily_total, COUNT(*) as count
            FROM "{TABLE_ESSA}"
            WHERE {where_sql}
            GROUP BY "날짜"
            ORDER BY "날짜"
        """
        cursor.execute(query, params)
        results = cursor.fetchall()
        return {"data": results if results else []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    from config import SERVER_HOST, SERVER_PORT
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
