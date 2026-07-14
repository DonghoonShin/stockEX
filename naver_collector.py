"""
collectors/naver_collector.py
------------------------------
네이버 금융(finance.naver.com) 종목 페이지에서 실시간 시세 정보를 가져옵니다.
DART와 달리 "공식 API가 아니라 HTML을 직접 읽는(크롤링) 방식"이라
네이버가 페이지 구조를 바꾸면 이 코드도 함께 고쳐야 합니다.
(운영 중 갑자기 값이 안 들어오면 가장 먼저 이 파일의 CSS 선택자를 의심하세요)

[문법 포인트] f-string
  - f"...{변수}..." 형태로 문자열 안에 변수 값을 바로 끼워넣는 문법입니다.
    "https://..." + code + "..." 처럼 + 로 이어붙이는 것보다 훨씬 읽기 쉽습니다.

[문법 포인트] 딕셔너리(dict)
  - {"close": 75000, "market_cap": ...} 처럼 key: value 쌍을 담는 자료구조입니다.
    이 프로젝트에서는 함수가 여러 값을 반환할 때 딕셔너리를 자주 씁니다.
"""

import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    # 일반 브라우저처럼 보이도록 User-Agent를 지정 (없으면 차단될 수 있음)
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def _to_float(text: str | None) -> float | None:
    """'75,000' 같은 문자열을 75000.0 으로 바꿉니다. 실패하면 None."""
    if not text:
        return None
    cleaned = text.replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_market_cap(soup: BeautifulSoup) -> float | None:
    """
    시가총액은 '438조 2,660' 처럼 '조'와 '억' 단위가 나뉘어 표시됩니다.
    최종적으로 '억원' 단위의 숫자 하나로 통일해서 반환합니다.
    """
    cell = soup.select_one("#_market_sum")
    if cell is None:
        return None
    text = cell.get_text(" ", strip=True)  # 예: "438조 2,660"

    total_eok = 0.0
    jo_match = re.search(r"([\d,]+)\s*조", text)
    if jo_match:
        total_eok += _to_float(jo_match.group(1)) * 10000  # 1조 = 10,000억

    eok_match = re.search(r"조?\s*([\d,]+)\s*$", text.replace(jo_match.group(0), "") if jo_match else text)
    if eok_match:
        remainder = _to_float(eok_match.group(1))
        if remainder is not None:
            total_eok += remainder

    return total_eok if total_eok > 0 else None


def get_price_info(stock_code: str) -> dict | None:
    """
    네이버 금융 종목 메인 페이지를 읽어 현재가/시가총액/PER/PBR을 반환합니다.
    stock_code: '005930' 같은 6자리 종목코드
    """
    url = f"https://finance.naver.com/item/main.naver?code={stock_code}"
    try:
        res = requests.get(url, headers=HEADERS, timeout=5)
        res.raise_for_status()  # 200이 아니면 예외 발생시킴
    except requests.RequestException as e:
        print(f"[naver] {stock_code} 요청 실패: {e}")
        return None

    # 네이버 금융 페이지는 EUC-KR 인코딩이라 명시적으로 지정해줘야 한글이 깨지지 않습니다.
    res.encoding = "euc-kr"
    soup = BeautifulSoup(res.text, "lxml")

    close = _to_float(
        soup.select_one("p.no_today span.blind").get_text(strip=True)
        if soup.select_one("p.no_today span.blind") else None
    )

    per_em = soup.select_one("#_per")
    pbr_em = soup.select_one("#_pbr")
    per = _to_float(per_em.get_text(strip=True)) if per_em else None
    pbr = _to_float(pbr_em.get_text(strip=True)) if pbr_em else None

    market_cap = _parse_market_cap(soup)

    if close is None:
        # 현재가조차 못 읽었다면 페이지 구조가 바뀌었거나 종목코드가 잘못된 것
        return None

    return {"close": close, "market_cap": market_cap, "per": per, "pbr": pbr}
