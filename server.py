"""
판매 데이터 관리 시스템 - FastAPI 서버
PostgreSQL (Supabase) 연동
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import io
import json
from typing import Optional, List
from config import PG_HOST, PG_USER, PG_PASS, PG_DB, PG_PORT, TABLE_ACE, TABLE_ESSA, SELLERS

app = FastAPI(title="판매 데이터 관리 시스템")

# 정적 파일 서빙
app.mount("/static", StaticFiles(directory="static"), name="static")

# 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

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

@app.get("/")
async def read_root():
    """메인 페이지"""
    return FileResponse("static/index.html")

@app.get("/api/sales/daily")
async def get_daily_sales(
    start_date: str = Query(..., description="시작일 (YYYY-MM-DD)"),
    end_date: str = Query(..., description="종료일 (YYYY-MM-DD)"),
    table: str = Query("data_ACE", description="테이블명")
):
    """일별 매출 데이터 조회"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT 날짜, 판매자, 고객명, 품목, 수량, 단가, 금액, 비고
            FROM {table}
            WHERE 날짜 BETWEEN %s AND %s
            ORDER BY 날짜, 판매자
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        return {"data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/sales/summary")
async def get_sales_summary(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ACE")
):
    """매출 요약 통계"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT 
                COUNT(*) as total_count,
                SUM(금액) as total_amount,
                AVG(금액) as avg_amount,
                COUNT(DISTINCT 고객명) as unique_customers,
                COUNT(DISTINCT 판매자) as active_sellers
            FROM {table}
            WHERE 날짜 BETWEEN %s AND %s
        """
        cursor.execute(query, (start_date, end_date))
        result = cursor.fetchone()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/sales/by-seller")
async def get_sales_by_seller(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ACE")
):
    """판매자별 매출 통계"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT 
                판매자,
                COUNT(*) as count,
                SUM(금액) as total_amount,
                AVG(금액) as avg_amount
            FROM {table}
            WHERE 날짜 BETWEEN %s AND %s
            GROUP BY 판매자
            ORDER BY total_amount DESC
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        return {"data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/chart/seller-sales")
async def get_seller_sales_chart(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ACE")
):
    """판매자별 매출 차트 생성"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT 판매자, SUM(금액) as total
            FROM {table}
            WHERE 날짜 BETWEEN %s AND %s
            GROUP BY 판매자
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
        ax.set_xlabel('판매자')
        ax.set_ylabel('매출액 (원)')
        ax.set_title(f'판매자별 매출 ({start_date} ~ {end_date})')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        
        return Response(content=buf.getvalue(), media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/chart/daily-trend")
async def get_daily_trend_chart(
    start_date: str = Query(...),
    end_date: str = Query(...),
    table: str = Query("data_ACE")
):
    """일별 매출 추이 차트"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT 날짜, SUM(금액) as total
            FROM {table}
            WHERE 날짜 BETWEEN %s AND %s
            GROUP BY 날짜
            ORDER BY 날짜
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        
        if not results:
            raise HTTPException(status_code=404, detail="데이터가 없습니다")
        
        dates = [r['날짜'] for r in results]
        amounts = [float(r['total']) for r in results]
        
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(dates, amounts, marker='o', linewidth=2, markersize=4)
        ax.set_xlabel('날짜')
        ax.set_ylabel('매출액 (원)')
        ax.set_title(f'일별 매출 추이 ({start_date} ~ {end_date})')
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()
        
        return Response(content=buf.getvalue(), media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/customers/search")
async def search_customers(
    keyword: str = Query(..., min_length=1),
    table: str = Query("data_ACE")
):
    """고객 검색"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT DISTINCT 고객명, 
                   COUNT(*) as purchase_count,
                   SUM(금액) as total_amount,
                   MAX(날짜) as last_purchase
            FROM {table}
            WHERE 고객명 LIKE %s
            GROUP BY 고객명
            ORDER BY total_amount DESC
        """
        cursor.execute(query, (f'%{keyword}%',))
        results = cursor.fetchall()
        return {"data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/customers/{customer_name}/history")
async def get_customer_history(
    customer_name: str,
    table: str = Query("data_ACE"),
    limit: int = Query(50, le=200)
):
    """고객 구매 이력"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        query = f"""
            SELECT 날짜, 판매자, 품목, 수량, 단가, 금액, 비고
            FROM {table}
            WHERE 고객명 = %s
            ORDER BY 날짜 DESC
            LIMIT %s
        """
        cursor.execute(query, (customer_name, limit))
        results = cursor.fetchall()
        return {"data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/calendar/monthly")
async def get_monthly_calendar(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    table: str = Query("data_ACE")
):
    """월별 캘린더 데이터"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        start_date = f"{year}-{month:02d}-01"
        if month == 12:
            end_date = f"{year+1}-01-01"
        else:
            end_date = f"{year}-{month+1:02d}-01"
        
        query = f"""
            SELECT 날짜, SUM(금액) as daily_total, COUNT(*) as count
            FROM {table}
            WHERE 날짜 >= %s AND 날짜 < %s
            GROUP BY 날짜
            ORDER BY 날짜
        """
        cursor.execute(query, (start_date, end_date))
        results = cursor.fetchall()
        return {"data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/config/sellers")
async def get_sellers():
    """판매자 목록"""
    return {"sellers": SELLERS}

@app.get("/api/config/tables")
async def get_tables():
    """테이블 목록"""
    return {"tables": [TABLE_ACE, TABLE_ESSA]}

if __name__ == "__main__":
    import uvicorn
    from config import SERVER_HOST, SERVER_PORT
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
