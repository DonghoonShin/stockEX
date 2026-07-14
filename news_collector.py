"""
collectors/news_collector.py
------------------------------
한국경제(한경) 증권 섹션의 최근 뉴스 헤드라인을 읽어와,
코스피200 종목명이 헤드라인에 몇 번 등장하는지 세어 "뉴스 트렌드 점수"로 씁니다.
(투자 판단의 핵심 근거가 아니라, 재무 스코어에 더하는 작은 가산점 정도로만 사용합니다 - config.TREND_WEIGHT 참고)

주의: 이 모듈도 naver_collector처럼 HTML 크롤링 방식이라 사이트 구조가 바뀌면
      선택자를 다시 확인해야 합니다.

[문법 포인트] Counter (collections 모듈)
  - 리스트 안의 항목 개수를 세어주는 딕셔너리 비슷한 도구입니다.
    직접 for문 돌면서 dict에 +1 하는 코드를 대신 해줍니다.
"""

from collections import Counter

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

NEWS_LIST_URL = "https://www.hankyung.com/koreamarket"


def get_recent_headlines(max_count: int = 100) -> list[str]:
    """한경 증권(코리아마켓) 섹션의 최근 뉴스 제목들을 리스트로 반환합니다."""
    try:
        res = requests.get(NEWS_LIST_URL, headers=HEADERS, timeout=5)
        res.raise_for_status()
    except requests.RequestException as e:
        print(f"[hankyung] 뉴스 목록 요청 실패: {e}")
        return []

    soup = BeautifulSoup(res.text, "lxml")
    # 뉴스 리스트 영역의 제목 링크들을 폭넓게 선택 (사이트 구조 변경에 대비해 태그 자체를 넓게 탐색)
    titles = [tag.get_text(strip=True) for tag in soup.select("a") if tag.get_text(strip=True)]

    # 너무 짧은 텍스트(메뉴/버튼 등)는 뉴스 제목이 아닐 가능성이 높으므로 걸러냅니다.
    headlines = [t for t in titles if len(t) >= 8]
    return headlines[:max_count]


def count_mentions(headlines: list[str], companies: list[tuple[str, str]]) -> dict:
    """
    companies: [(code, name), ...] 형태.
    반환값: {code: 언급횟수} - 헤드라인 전체에서 종목명이 몇 번 등장했는지.

    [문법 포인트] 리스트 안의 튜플 언패킹: for code, name in companies
      - companies의 각 원소가 (code, name) 튜플일 때, 반복문에서 바로
        두 변수로 나눠 받을 수 있습니다. (code, name) = companies[i] 를 자동으로 해주는 셈.
    """
    joined_text = " ".join(headlines)
    counts = {}
    for code, name in companies:
        counts[code] = joined_text.count(name)
    return counts
