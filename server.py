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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.font_manager as fm
    
    # 한글 폰트 설정 (Linux 환경)
    plt.rcParams['axes.unicode_minus'] = False
    
    # 사용 가능한 폰트 찾기
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    
    # 한글 지원 폰트 우선순위
    korean_fonts = ['NanumGothic', 'NanumBarunGothic', 'Malgun Gothic', 'DejaVu Sans']
    
    for font in korean_fonts:
        if font in available_fonts:
            plt.rcParams['font.family'] = font
            logger.info(f"Using font: {font}")
            break
    else:
        # 폰트를 찾지 못한 경우 경고 억제
        import warnings
        warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')
        logger.warning("No Korean font found, using default font")
        
except Exception as e:
    logger.error(f"Matplotlib setup warning: {e}")

from config import PG_HOST, PG_USER, PG_PASS, PG_DB, PG_PORT, TABLE_ACE, TABLE_ESSA, SELLERS
import os

app = FastAPI(title="Sales Data Management System")

if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")
else:
    logger.warning("static folder not found")

ALLOWED_TABLES = {"data_ace", "data_essa"}

# ──────────────────────────────────────────────
# 실제 DB 컬럼명 매핑
#   판매일 → TEXT  (::DATE 캐스팅 필요)
#   할인가 → data_ace/data_essa: TEXT  (::NUMERIC 캐스팅 필요)
# ──────────────────────────────────────────────
COL = {
    "날짜":  "판매일",
    "금액":  "할인가",  # 판매 금액은 할인가 컬럼 사용
    "품목":  "상품명",
    "단가":  "할인가",
    "수량":  "수량",
    "판매자": "판매자",
    "고객명": "고객명",
    "비고":  "구매용도",
}

# data_essa 테이블 전용 컬럼 매핑
COL_ESSA = {
    "날짜":  "판매일",
    "금액":  "할인가",  # 판매 금액은 할인가 컬럼 사용
    "품목":  "상품명",
    "단가":  "할인가",
    "수량":  "수량",
    "판매자": "판매자",
    "고객명": "고객명",
    "비고":  "구매용도",
}

def c(alias: str, table: str = "data_ace") -> str:
    """컬럼명 (큰따옴표)"""
    col_map = COL_ESSA if table.lower() == "data_essa" else COL
    return f'"{col_map[alias]}"'

def cd(alias: str, table: str = "data_ace") -> str:
    """날짜 컬럼: TEXT → DATE"""
    col_map = COL_ESSA if table.lower() == "data_essa" else COL
    return f'"{col_map[alias]}"::DATE'

def cn(alias: str, table: str = "data_ace") -> str:
    """숫자 컬럼: NUMERIC으로 캐스팅 (NULL이면 0 반환)"""
    col_map = COL_ESSA if table.lower() == "data_essa" else COL
    # 숫자 타입이므로 TRIM 없이 바로 COALESCE 사용
    return f'COALESCE("{col_map[alias]}", 0)'

def safe_table(name: str) -> str:
    normalized = name.lower()
    if normalized not in ALLOWED_TABLES:
        raise HTTPException(status_code=400, detail=f"허용되지 않은 테이블: {name}")
    return f'"{normalized}"'

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=PG_HOST, user=PG_USER, password=PG_PASS,
            database=PG_DB, port=PG_PORT
        )
        return conn
    except Exception as e:
        print(f"DB 연결 오류: {e}")
        raise HTTPException(status_code=500, detail=f"데이터베이스 연결 실패: {str(e)}")


@app.on_event("startup")
async def startup_event():
    print("=" * 60)
    print("Sales Data Management System v2.0")
    print("=" * 60)
    print(f"DB Host: {PG_HOST}:{PG_PORT}")
    print("Starting server...")
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
        tables = [row[0] for row in cursor.fetchall()]
        print(f"DB connected! Tables: {tables}")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"DB connection failed: {e}")


@app.get("/")
async def read_root():
    return FileResponse("static/index.html")


@app.get("/test/db")
async def test_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f'SELECT COUNT(*) FROM "{TABLE_ACE}"')
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return {"status": "ok", "ace_count": count}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/test/columns")
async def test_columns():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        result = {}
        for tbl in ["data_ace", "data_essa"]:
            cursor.execute("""
                SELECT column_name, data_type FROM information_schema.columns
                WHERE table_schema='public' AND table_name=%s
                ORDER BY ordinal_position
            """, (tbl,))
            result[tbl] = [{"name": r[0], "type": r[1]} for r in cursor.fetchall()]
        cursor.close()
        conn.close()
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ── ACE LIST ──────────────────────────────────
@app.get("/api/ACE/list")
async def get_ace_list(
    search: str = Query(""), seller: str = Query(""),
    year: str = Query(""), month: str = Query(""),
    page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200)
):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        where_clauses, params = [], []

        if search:
            where_clauses.append(f'({c("고객명")} LIKE %s OR {c("품목")} LIKE %s)')
            params.extend([f'%{search}%', f'%{search}%'])
        if seller:
            where_clauses.append(f'{c("판매자")} = %s')
            params.append(seller)
        if year and month:
            where_clauses.append(f'EXTRACT(YEAR FROM {cd("날짜")}) = %s AND EXTRACT(MONTH FROM {cd("날짜")}) = %s')
            params.extend([int(year), int(month)])
        elif year:
            where_clauses.append(f'EXTRACT(YEAR FROM {cd("날짜")}) = %s')
            params.append(int(year))

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        tbl = f'"{TABLE_ACE}"'

        cursor.execute(f'SELECT COUNT(*) as total FROM {tbl} WHERE {where_sql}', params)
        total = cursor.fetchone()['total']

        offset = (page - 1) * size
        query = f"""
            SELECT {cd("날짜")} as "날짜", {c("판매자")} as "판매자",
                   {c("고객명")} as "고객명", {c("품목")} as "품목",
                   {c("수량")} as "수량", {cn("단가")} as "단가",
                   {cn("금액")} as "금액", {c("비고")} as "비고"
            FROM {tbl} WHERE {where_sql}
            ORDER BY {cd("날짜")} DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(query, params + [size, offset])
        results = cursor.fetchall()
        for row in results:
            if row.get('날짜'):
                row['날짜'] = str(row['날짜'])
        return {"data": results, "total": total, "page": page, "size": size,
                "total_pages": (total + size - 1) // size}
    except Exception as e:
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn: conn.close()


@app.get("/api/ACE/sellers-list")
async def get_sellers_list():
    return {"sellers": SELLERS}


@app.get("/api/ACE/years")
async def get_years():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT DISTINCT EXTRACT(YEAR FROM {cd("날짜")}) as year FROM "{TABLE_ACE}" ORDER BY year DESC')
        years = [int(row[0]) for row in cursor.fetchall()]
        return {"years": years}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/ACE/purposes")
async def get_purposes():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT DISTINCT {c("품목")} FROM "{TABLE_ACE}" WHERE {c("품목")} IS NOT NULL ORDER BY {c("품목")}')
        purposes = [row[0] for row in cursor.fetchall() if row[0] and str(row[0]).strip()]
        return {"purposes": purposes[:50] if purposes else []}
    except Exception as e:
        return {"purposes": []}
    finally:
        if conn: conn.close()


@app.get("/api/ACE/customer-filters")
async def get_customer_filters():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT DISTINCT {c("고객명")} FROM "{TABLE_ACE}" WHERE {c("고객명")} IS NOT NULL ORDER BY {c("고객명")} LIMIT 100')
        customers = [row[0] for row in cursor.fetchall() if row[0]]
        return {"customers": customers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/ACE/calendar")
async def get_calendar(year: int = Query(...), month: int = Query(..., ge=1, le=12), seller: str = Query("")):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        where_clauses = [f'EXTRACT(YEAR FROM {cd("날짜")}) = %s', f'EXTRACT(MONTH FROM {cd("날짜")}) = %s']
        params = [year, month]
        if seller:
            where_clauses.append(f'{c("판매자")} = %s')
            params.append(seller)
        query = f"""
            SELECT {cd("날짜")} as "날짜", SUM({cn("금액")}) as daily_total, COUNT(*) as count
            FROM "{TABLE_ACE}" WHERE {" AND ".join(where_clauses)}
            GROUP BY {cd("날짜")} ORDER BY {cd("날짜")}
        """
        cursor.execute(query, params)
        results = cursor.fetchall()
        return {"data": results if results else []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


# ── 공통 매출 API ─────────────────────────────
@app.get("/api/sales/daily")
async def get_sales_daily(start_date: str = Query(...), end_date: str = Query(...), table: str = Query("data_ace")):
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT {cd("날짜")} as "날짜", {c("판매자")} as "판매자",
                   {c("고객명")} as "고객명", {c("품목")} as "품목",
                   {c("수량")} as "수량", {cn("단가")} as "단가",
                   {cn("금액")} as "금액", {c("비고")} as "비고"
            FROM {tbl}
            WHERE {cd("날짜")} BETWEEN %s::DATE AND %s::DATE
            ORDER BY {cd("날짜")}, {c("판매자")}
        """
        cursor.execute(query, (start_date, end_date))
        return {"data": cursor.fetchall()}
    except HTTPException: raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/sales/summary")
async def get_sales_summary(start_date: str = Query(...), end_date: str = Query(...), table: str = Query("data_ace")):
    conn = None
    tbl = safe_table(table)
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT COUNT(*) as total_count,
                   COALESCE(SUM({cn("금액", table)}), 0) as total_amount,
                   COALESCE(AVG({cn("금액", table)}), 0) as avg_amount,
                   COUNT(DISTINCT {c("고객명", table)}) as unique_customers,
                   COUNT(DISTINCT {c("판매자", table)}) as active_sellers
            FROM {tbl}
            WHERE {cd("날짜", table)} BETWEEN %s::DATE AND %s::DATE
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
    except HTTPException: raise
    except Exception as e:
        logger.error(f"Error in get_sales_summary: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn: conn.close()


@app.get("/api/sales/by-seller")
async def get_sales_by_seller(start_date: str = Query(...), end_date: str = Query(...), table: str = Query("data_ace")):
    conn = None
    tbl = safe_table(table)
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT {c("판매자")} as "판매자",
                   COUNT(*) as count,
                   SUM({cn("금액")}) as total_amount,
                   AVG({cn("금액")}) as avg_amount
            FROM {tbl}
            WHERE {cd("날짜")} BETWEEN %s::DATE AND %s::DATE
            GROUP BY {c("판매자")} ORDER BY total_amount DESC
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        serialized = [{
            "판매자": row['판매자'],
            "count": int(row['count']) if row.get('count') else 0,
            "total_amount": float(row['total_amount']) if row.get('total_amount') else 0,
            "avg_amount": float(row['avg_amount']) if row.get('avg_amount') else 0
        } for row in results]
        return {"data": serialized}
    except HTTPException: raise
    except Exception as e:
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn: conn.close()


@app.get("/api/chart/seller-sales")
async def get_seller_sales_chart(start_date: str = Query(...), end_date: str = Query(...), table: str = Query("data_ace")):
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT {c("판매자")} as "판매자", SUM({cn("금액")}) as total
            FROM {tbl}
            WHERE {cd("날짜")} BETWEEN %s::DATE AND %s::DATE
            GROUP BY {c("판매자")} ORDER BY total DESC
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        if not results:
            raise HTTPException(status_code=404, detail="데이터가 없습니다")

        sellers = [r['판매자'] for r in results]
        amounts = [float(r['total']) for r in results]

        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(range(len(sellers)), amounts, color='steelblue')
        ax.set_xticks(range(len(sellers)))
        ax.set_xticklabels(sellers, rotation=45, ha='right')
        ax.set_xlabel('Seller')
        ax.set_ylabel('Amount (KRW)')
        ax.set_title(f'Sales by Seller ({start_date} ~ {end_date})')
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        return Response(content=buf.getvalue(), media_type="image/png")
    except HTTPException: raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/chart/daily-trend")
async def get_daily_trend_chart(start_date: str = Query(...), end_date: str = Query(...), table: str = Query("data_ace")):
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT {cd("날짜")} as "날짜", SUM({cn("금액")}) as total
            FROM {tbl}
            WHERE {cd("날짜")} BETWEEN %s::DATE AND %s::DATE
            GROUP BY {cd("날짜")} ORDER BY {cd("날짜")}
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        if not results:
            raise HTTPException(status_code=404, detail="데이터가 없습니다")

        dates = [str(r['날짜']) for r in results]
        amounts = [float(r['total']) for r in results]

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(range(len(dates)), amounts, marker='o', linewidth=2, markersize=4)
        ax.set_xticks(range(len(dates)))
        ax.set_xticklabels(dates, rotation=45, ha='right')
        ax.set_xlabel('Date')
        ax.set_ylabel('Amount (KRW)')
        ax.set_title(f'Daily Sales Trend ({start_date} ~ {end_date})')
        ax.grid(True, alpha=0.3)
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        return Response(content=buf.getvalue(), media_type="image/png")
    except HTTPException: raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/customers/search")
async def search_customers(keyword: str = Query(..., min_length=1), table: str = Query("data_ace")):
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT DISTINCT {c("고객명")} as "고객명",
                   COUNT(*) as purchase_count,
                   SUM({cn("금액")}) as total_amount,
                   MAX({cd("날짜")}) as last_purchase
            FROM {tbl}
            WHERE {c("고객명")} LIKE %s
            GROUP BY {c("고객명")} ORDER BY total_amount DESC
        """
        cursor.execute(query, (f'%{keyword}%',))
        return {"data": cursor.fetchall()}
    except HTTPException: raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/customers/{customer_name}/history")
async def get_customer_history(customer_name: str, table: str = Query("data_ace"), limit: int = Query(50, le=200)):
    conn = get_db_connection()
    tbl = safe_table(table)
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT {cd("날짜")} as "날짜", {c("판매자")} as "판매자",
                   {c("품목")} as "품목", {c("수량")} as "수량",
                   {cn("단가")} as "단가", {cn("금액")} as "금액",
                   {c("비고")} as "비고"
            FROM {tbl}
            WHERE {c("고객명")} = %s
            ORDER BY {cd("날짜")} DESC LIMIT %s
        """
        cursor.execute(query, (customer_name, limit))
        return {"data": cursor.fetchall()}
    except HTTPException: raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/calendar/monthly")
async def get_monthly_calendar(
    year: int = Query(...), month: int = Query(..., ge=1, le=12), table: str = Query("data_ace")
):
    conn = None
    tbl = safe_table(table)
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT {cd("날짜")} as "날짜", SUM({cn("금액")}) as daily_total, COUNT(*) as count
            FROM {tbl}
            WHERE EXTRACT(YEAR FROM {cd("날짜")}) = %s
              AND EXTRACT(MONTH FROM {cd("날짜")}) = %s
            GROUP BY {cd("날짜")} ORDER BY {cd("날짜")}
        """
        cursor.execute(query, (year, month))
        results = cursor.fetchall()
        serialized = [{
            "날짜": str(row['날짜']) if row.get('날짜') else None,
            "daily_total": float(row['daily_total']) if row.get('daily_total') else 0,
            "count": int(row['count']) if row.get('count') else 0
        } for row in results]
        return {"data": serialized}
    except HTTPException: raise
    except Exception as e:
        print(f"Error in get_monthly_calendar: {e}")
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn: conn.close()


# ── ESSA API ──────────────────────────────────
@app.get("/api/ESSA/list")
async def get_essa_list(
    search: str = Query(""), seller: str = Query(""),
    year: str = Query(""), month: str = Query(""),
    page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200)
):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        where_clauses, params = [], []

        if search:
            where_clauses.append(f'({c("고객명")} LIKE %s OR {c("품목")} LIKE %s)')
            params.extend([f'%{search}%', f'%{search}%'])
        if seller:
            where_clauses.append(f'{c("판매자")} = %s')
            params.append(seller)
        if year and month:
            where_clauses.append(f'EXTRACT(YEAR FROM {cd("날짜")}) = %s AND EXTRACT(MONTH FROM {cd("날짜")}) = %s')
            params.extend([int(year), int(month)])
        elif year:
            where_clauses.append(f'EXTRACT(YEAR FROM {cd("날짜")}) = %s')
            params.append(int(year))

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
        tbl = f'"{TABLE_ESSA}"'

        cursor.execute(f'SELECT COUNT(*) as total FROM {tbl} WHERE {where_sql}', params)
        total = cursor.fetchone()['total']

        offset = (page - 1) * size
        query = f"""
            SELECT {cd("날짜")} as "날짜", {c("판매자")} as "판매자",
                   {c("고객명")} as "고객명", {c("품목")} as "품목",
                   {c("수량")} as "수량", {cn("단가")} as "단가",
                   {cn("금액")} as "금액", {c("비고")} as "비고"
            FROM {tbl} WHERE {where_sql}
            ORDER BY {cd("날짜")} DESC LIMIT %s OFFSET %s
        """
        cursor.execute(query, params + [size, offset])
        results = cursor.fetchall()
        for row in results:
            if row.get('날짜'):
                row['날짜'] = str(row['날짜'])
        return {"data": results, "total": total, "page": page, "size": size,
                "total_pages": (total + size - 1) // size}
    except Exception as e:
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn: conn.close()


@app.get("/api/ESSA/sellers-list")
async def get_essa_sellers_list():
    return {"sellers": SELLERS}


@app.get("/api/ESSA/years")
async def get_essa_years():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT DISTINCT EXTRACT(YEAR FROM {cd("날짜")}) as year FROM "{TABLE_ESSA}" ORDER BY year DESC')
        years = [int(row[0]) for row in cursor.fetchall()]
        return {"years": years}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/ESSA/purposes")
async def get_essa_purposes():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT DISTINCT {c("품목")} FROM "{TABLE_ESSA}" WHERE {c("품목")} IS NOT NULL ORDER BY {c("품목")}')
        purposes = [row[0] for row in cursor.fetchall() if row[0] and str(row[0]).strip()]
        return {"purposes": purposes[:50] if purposes else []}
    except Exception as e:
        return {"purposes": []}
    finally:
        if conn: conn.close()


@app.get("/api/ESSA/customer-filters")
async def get_essa_customer_filters():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT DISTINCT {c("고객명")} FROM "{TABLE_ESSA}" WHERE {c("고객명")} IS NOT NULL ORDER BY {c("고객명")} LIMIT 100')
        customers = [row[0] for row in cursor.fetchall() if row[0]]
        return {"customers": customers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()


@app.get("/api/ESSA/calendar")
async def get_essa_calendar(year: int = Query(...), month: int = Query(..., ge=1, le=12), seller: str = Query("")):
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        where_clauses = [f'EXTRACT(YEAR FROM {cd("날짜")}) = %s', f'EXTRACT(MONTH FROM {cd("날짜")}) = %s']
        params = [year, month]
        if seller:
            where_clauses.append(f'{c("판매자")} = %s')
            params.append(seller)
        query = f"""
            SELECT {cd("날짜")} as "날짜", SUM({cn("금액")}) as daily_total, COUNT(*) as count
            FROM "{TABLE_ESSA}" WHERE {" AND ".join(where_clauses)}
            GROUP BY {cd("날짜")} ORDER BY {cd("날짜")}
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
