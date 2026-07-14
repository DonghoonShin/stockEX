"""
collectors/yahoo_collector.py
------------------------------
Yahoo Finance(yfinance 라이브러리)로 글로벌 지수 동향을 가져옵니다.
개별 종목 스코어링에 직접 쓰기보다는, 전체적인 "시장 분위기"를 참고 지표로
화면에 함께 보여주는 용도로 사용합니다. (예: 미국 증시가 급락한 날엔 국내 대형주도
단기적으로 흔들릴 수 있다는 맥락 정보)

[문법 포인트] 딕셔너리 컴프리헨션(dict comprehension)
  - {키표현식: 값표현식 for 항목 in 리스트} 형태로 딕셔너리를 한 줄로 만드는 문법입니다.
    for문 + 빈 dict 만들고 하나씩 추가하는 코드를 한 줄로 줄여줍니다.
"""

import yfinance as yf

# 참고할 글로벌/국내 지수 목록 (Yahoo Finance 티커 기준)
GLOBAL_INDICES = {
    "S&P500": "^GSPC",
    "NASDAQ": "^IXIC",
    "다우존스": "^DJI",
    "코스피": "^KS11",
}


def get_global_market_trend(period: str = "5d") -> dict:
    """
    주요 지수의 최근 등락률을 딕셔너리로 반환합니다.
    반환 예: {"S&P500": 1.23, "NASDAQ": -0.45, ...}  (단위: %)
    """
    result = {}
    for name, ticker in GLOBAL_INDICES.items():
        try:
            hist = yf.Ticker(ticker).history(period=period)
            if len(hist) < 2:
                result[name] = None
                continue
            start_price = hist["Close"].iloc[0]
            end_price = hist["Close"].iloc[-1]
            change_pct = round((end_price - start_price) / start_price * 100, 2)
            result[name] = change_pct
        except Exception as e:
            print(f"[yahoo] {name}({ticker}) 조회 실패: {e}")
            result[name] = None
    return result
