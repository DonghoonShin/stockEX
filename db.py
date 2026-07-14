"""
db.py
-----
SQLite 데이터베이스를 다루는 함수들을 모아둔 모듈입니다.
배치 수집기(batch_update.py)는 이 모듈을 통해 데이터를 "저장"하고,
Streamlit 앱(app.py)은 이 모듈을 통해 데이터를 "조회"합니다.
즉, DB 접근 코드를 한 곳에 모아두면 다른 파일들은 SQL을 몰라도 됩니다.

[문법 포인트] with 문 (context manager)
  - `with sqlite3.connect(...) as conn:` 처럼 쓰면, 블록이 끝날 때
    conn.close()를 자동으로 호출해줍니다. 파일/DB/네트워크 연결처럼
    "다 쓰면 반드시 닫아야 하는 자원"을 다룰 때 with문을 쓰는 것이 관례입니다.
    (직접 conn.close()를 매번 호출하는 것보다 안전합니다 - 예외가 나도 닫힘)

[문법 포인트] ? 플레이스홀더
  - SQL 문자열에 값을 f-string으로 직접 끼워넣지 않고 `?`로 비워둔 뒤
    execute(sql, (값1, 값2))처럼 넘기는 것을 "파라미터 바인딩"이라 합니다.
    SQL 인젝션 공격을 막아주므로 항상 이 방식을 씁니다.
"""

import sqlite3
from contextlib import contextmanager

import config


def get_connection():
    """DB 커넥션을 하나 만들어 반환합니다."""
    return sqlite3.connect(config.DB_PATH)


@contextmanager
def db_cursor():
    """
    with db_cursor() as cur: 형태로 쓸 수 있는 커스텀 컨텍스트 매니저.
    [문법 포인트] @contextmanager 데코레이터
      - 함수를 with문에서 쓸 수 있는 객체로 바꿔주는 파이썬 표준 도구입니다.
      - yield 이전 코드는 "with 진입 시" 실행되고,
        yield 이후 코드는 "with 블록이 끝날 때" 실행됩니다.
      - 여기서는 커밋(저장)과 커넥션 종료를 자동으로 처리해줍니다.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    finally:
        conn.close()


def init_db():
    """테이블이 없으면 생성합니다. (있으면 아무 일도 하지 않음)"""
    with db_cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                code TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                market TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS financials (
                code TEXT,
                date TEXT,
                eps REAL,
                bps REAL,
                roe REAL,
                operating_margin REAL,
                revenue REAL,
                operating_income REAL,
                net_income REAL,
                equity REAL,
                PRIMARY KEY (code, date)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS prices (
                code TEXT,
                date TEXT,
                close REAL,
                market_cap REAL,
                per REAL,
                pbr REAL,
                PRIMARY KEY (code, date)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS news_trend (
                code TEXT,
                date TEXT,
                mention_count INTEGER,
                PRIMARY KEY (code, date)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                code TEXT,
                date TEXT,
                per_score REAL,
                pbr_score REAL,
                roe_score REAL,
                opm_score REAL,
                trend_score REAL,
                total_score REAL,
                PRIMARY KEY (code, date)
            )
        """)


def upsert_company(code: str, name: str, market: str):
    """
    종목 기본정보를 저장(없으면 삽입, 있으면 갱신)합니다.
    [문법 포인트] INSERT OR REPLACE
      - 같은 PRIMARY KEY(code)가 이미 있으면 덮어쓰고, 없으면 새로 추가합니다.
        파이썬의 dict[key] = value 와 비슷한 "upsert" 동작입니다.
    """
    with db_cursor() as cur:
        cur.execute(
            "INSERT OR REPLACE INTO companies (code, name, market) VALUES (?, ?, ?)",
            (code, name, market),
        )


def save_financials(code: str, date: str, data: dict):
    with db_cursor() as cur:
        cur.execute("""
            INSERT OR REPLACE INTO financials
            (code, date, eps, bps, roe, operating_margin, revenue, operating_income, net_income, equity)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code, date,
            data.get("eps"), data.get("bps"), data.get("roe"),
            data.get("operating_margin"), data.get("revenue"),
            data.get("operating_income"), data.get("net_income"), data.get("equity"),
        ))


def save_price(code: str, date: str, data: dict):
    with db_cursor() as cur:
        cur.execute("""
            INSERT OR REPLACE INTO prices (code, date, close, market_cap, per, pbr)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (code, date, data.get("close"), data.get("market_cap"),
              data.get("per"), data.get("pbr")))


def save_news_trend(code: str, date: str, mention_count: int):
    with db_cursor() as cur:
        cur.execute("""
            INSERT OR REPLACE INTO news_trend (code, date, mention_count)
            VALUES (?, ?, ?)
        """, (code, date, mention_count))


def save_scores(date: str, rows: list):
    """
    rows: [{"code":..., "per_score":..., ...}, ...] 형태의 리스트를 한 번에 저장.
    [문법 포인트] executemany
      - execute()를 반복문으로 여러 번 부르는 것보다 executemany()가 더 빠릅니다.
        (리스트 안의 튜플들을 한 번에 DB로 보냄)
    """
    values = [
        (r["code"], date, r["per_score"], r["pbr_score"], r["roe_score"],
         r["opm_score"], r["trend_score"], r["total_score"])
        for r in rows
    ]
    with db_cursor() as cur:
        cur.executemany("""
            INSERT OR REPLACE INTO scores
            (code, date, per_score, pbr_score, roe_score, opm_score, trend_score, total_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, values)


def get_latest_date(table: str):
    """특정 테이블에서 가장 최근 date 값을 하나 가져옵니다."""
    with db_cursor() as cur:
        cur.execute(f"SELECT MAX(date) FROM {table}")
        row = cur.fetchone()
        return row[0] if row else None


def fetch_dataframe(sql: str, params: tuple = ()):
    """
    조회 결과를 pandas DataFrame으로 바로 받고 싶을 때 쓰는 헬퍼.
    Streamlit 화면에 표를 그릴 때 DataFrame이 다루기 편합니다.
    """
    import pandas as pd
    conn = get_connection()
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
