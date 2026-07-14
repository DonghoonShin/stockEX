"""
batch_update.py
----------------
하루 한 번(또는 원하는 주기로) 실행해서 최신 재무/시세/뉴스 데이터를 모두 모아
DB에 저장하고, 스코어까지 계산해두는 배치 스크립트입니다.

실행 방법:
    export DART_API_KEY="발급받은키"
    python batch_update.py

리눅스 crontab 예시 (매일 오전 8시 실행):
    0 8 * * * cd /경로/stock_recommender && /usr/bin/python3 batch_update.py >> update.log 2>&1

[문법 포인트] if __name__ == "__main__":
  - 이 파일을 "직접 실행"했을 때만 아래 코드가 동작하게 만드는 관용구입니다.
  - 다른 파일에서 `import batch_update` 로 불러쓸 때는 이 블록이 실행되지 않습니다.
    (재사용 가능한 모듈과, 실행 스크립트를 겸하게 해주는 파이썬의 표준 패턴)
"""

import datetime
import time

import pandas as pd

import config
import db
import analyzer
from collectors import dart_collector, naver_collector, news_collector


def load_universe() -> pd.DataFrame:
    """분석 대상 종목 리스트(코스피200 CSV)를 읽어옵니다."""
    return pd.read_csv(config.KOSPI200_CSV, dtype={"code": str})


def collect_one(code: str, name: str, year: int) -> dict | None:
    """
    종목 하나에 대해 DART(재무) + 네이버(시세)를 모두 모아 하나의 딕셔너리로 합칩니다.
    둘 중 하나라도 실패하면 None을 반환해 해당 종목은 이번 배치에서 건너뜁니다.
    """
    fin = dart_collector.get_financial_ratios(code, year)
    price = naver_collector.get_price_info(code)

    if fin is None or price is None:
        return None

    # 네이버가 제공하는 PER/PBR을 우선 사용하고, 없으면 DART 기반 EPS/BPS로 직접 계산
    per = price.get("per")
    pbr = price.get("pbr")
    if per is None and fin.get("eps"):
        per = round(price["close"] / fin["eps"], 2) if fin["eps"] else None
    if pbr is None and fin.get("bps"):
        pbr = round(price["close"] / fin["bps"], 2) if fin["bps"] else None

    return {
        "code": code,
        "name": name,
        "per": per,
        "pbr": pbr,
        "roe": fin.get("roe"),
        "operating_margin": fin.get("operating_margin"),
        "close": price.get("close"),
        "market_cap": price.get("market_cap"),
        "financials_raw": fin,
    }


def run(year: int | None = None, sleep_sec: float = 0.3):
    """
    전체 배치 실행: 종목 리스트 순회 → 수집 → DB 저장 → 스코어 계산 → 저장.

    sleep_sec: 종목마다 요청 사이에 잠깐 쉬어주는 시간(초).
               너무 빠르게 연속 요청하면 크롤링 대상 사이트에서 차단될 수 있어
               예의상(?) 약간의 지연을 둡니다.
    """
    db.init_db()

    year = year or (datetime.date.today().year - 1)  # 사업보고서는 보통 전년도 기준
    today = datetime.date.today().isoformat()

    universe = load_universe()
    companies = list(zip(universe["code"], universe["name"]))

    # 한경 뉴스 언급 빈도는 종목 전체에 대해 한 번만 계산 (헤드라인 목록 자체는 공통)
    headlines = news_collector.get_recent_headlines()
    mentions = news_collector.count_mentions(headlines, companies)

    rows = []
    for _, row in universe.iterrows():
        code, name = row["code"], row["name"]
        db.upsert_company(code, name, row.get("market", ""))

        data = collect_one(code, name, year)
        time.sleep(sleep_sec)

        if data is None:
            print(f"[skip] {name}({code}) 데이터 수집 실패")
            continue

        db.save_financials(code, today, data["financials_raw"])
        db.save_price(code, today, {
            "close": data["close"], "market_cap": data["market_cap"],
            "per": data["per"], "pbr": data["pbr"],
        })
        db.save_news_trend(code, today, mentions.get(code, 0))

        rows.append({
            "code": code, "name": name,
            "per": data["per"], "pbr": data["pbr"],
            "roe": data["roe"], "operating_margin": data["operating_margin"],
            "mention_count": mentions.get(code, 0),
        })
        print(f"[ok] {name}({code}) 수집 완료")

    if not rows:
        print("수집된 데이터가 없습니다. DART_API_KEY 및 네트워크 상태를 확인하세요.")
        return

    scored = analyzer.score_universe(pd.DataFrame(rows))
    db.save_scores(today, scored.to_dict("records"))
    print(f"총 {len(rows)}개 종목 스코어 계산 및 저장 완료 (기준일: {today})")


if __name__ == "__main__":
    run()
