"""
collectors/dart_collector.py
----------------------------
DART(전자공시시스템) Open API를 이용해 재무제표를 가져오고,
ROE(자기자본이익률), 영업이익률, EPS, BPS 를 계산합니다.

DART는 "공식 API"라서 크롤링보다 안정적입니다. (단, API 키 필요 - config.py 참고)

[문법 포인트] None 체크: `if x is None`
  - 파이썬에서 "값이 없음"을 표현하는 특수 값이 None입니다.
  - 값이 있는지 없는지 비교할 때는 `== None`이 아니라 `is None`을 씁니다.
    (커스텀 클래스가 == 연산자를 재정의했을 수도 있어서, 신뢰할 수 있는 is를 씁니다)

[문법 포인트] try / except
  - 예외(에러)가 날 수 있는 코드를 try 블록에 넣고, except에서 처리합니다.
  - 외부 API 호출은 언제든 실패할 수 있으므로(네트워크 오류, 데이터 누락 등)
    try/except로 감싸 프로그램 전체가 죽지 않도록 방어합니다.
"""

import OpenDartReader
import config

_dart = None  # 모듈 전역에서 재사용할 DART 클라이언트 (매번 새로 만들지 않기 위함)


def get_client():
    """
    OpenDartReader 클라이언트를 최초 1회만 생성해 재사용합니다.
    [문법 포인트] global 키워드
      - 함수 안에서 모듈 최상단의 변수(_dart)를 "다시 대입"하려면 global 선언이 필요합니다.
        (단순히 읽기만 한다면 global 없이도 가능하지만, 대입하려면 반드시 필요)
    """
    global _dart
    if _dart is None:
        if not config.DART_API_KEY:
            raise RuntimeError(
                "DART_API_KEY가 설정되지 않았습니다. "
                "https://opendart.fss.or.kr 에서 키를 발급받아 "
                "환경변수 DART_API_KEY로 등록해주세요."
            )
        _dart = OpenDartReader(config.DART_API_KEY)
    return _dart


def get_financial_ratios(stock_code: str, year: int, reprt_code: str = "11011") -> dict | None:
    """
    특정 종목의 사업연도 재무제표를 받아와 주요 지표를 계산합니다.

    reprt_code: 11011=사업보고서(연간), 11012=반기, 11013=1분기, 11014=3분기

    반환값: {"eps", "bps", "roe", "operating_margin", "revenue",
             "operating_income", "net_income", "equity"} 또는 실패 시 None

    [문법 포인트] -> dict | None  (반환 타입 힌트)
      - 이 함수가 dict를 반환하거나 실패하면 None을 반환한다는 뜻을 코드로 남긴 것입니다.
        실행에는 영향 없지만(강제 아님), 읽는 사람이 함수 사용법을 바로 알 수 있어 유용합니다.
    """
    dart = get_client()
    try:
        fs = dart.finstate(stock_code, year, reprt_code=reprt_code)
    except Exception as e:
        print(f"[dart] {stock_code} 재무제표 조회 실패: {e}")
        return None

    if fs is None or len(fs) == 0:
        return None

    def find_amount(account_names: list[str]) -> float | None:
        """
        계정과목명 리스트 중 하나라도 일치하는 행을 찾아 당기 금액을 반환합니다.
        DART는 회사마다 계정과목명이 조금씩 달라서(예: "매출액" vs "수익(매출액)")
        여러 후보명을 순서대로 찾아봅니다.

        [문법 포인트] for ... in ...:  / continue
          - 리스트를 순서대로 하나씩 꺼내 변수에 담아 반복합니다.
          - continue는 "이번 반복은 건너뛰고 다음 반복으로 넘어가라"는 뜻입니다.
        """
        for name in account_names:
            matched = fs[fs["account_nm"] == name]
            if matched.empty:
                continue
            try:
                # thstrm_amount = 당기(이번 회계기간) 금액. 쉼표(,) 제거 후 숫자로 변환.
                raw = matched.iloc[0]["thstrm_amount"]
                return float(str(raw).replace(",", ""))
            except (ValueError, TypeError):
                continue
        return None

    revenue = find_amount(["매출액", "수익(매출액)", "영업수익"])
    operating_income = find_amount(["영업이익", "영업이익(손실)"])
    net_income = find_amount(["당기순이익", "당기순이익(손실)"])
    equity = find_amount(["자본총계"])
    shares = find_amount(["발행주식총수(보통주)", "유통주식수"])  # 없을 수 있음

    roe = None
    if net_income is not None and equity and equity != 0:
        roe = round(net_income / equity * 100, 2)

    operating_margin = None
    if operating_income is not None and revenue and revenue != 0:
        operating_margin = round(operating_income / revenue * 100, 2)

    eps = None
    bps = None
    if shares and shares != 0:
        if net_income is not None:
            eps = round(net_income / shares, 2)
        if equity is not None:
            bps = round(equity / shares, 2)

    return {
        "eps": eps,
        "bps": bps,
        "roe": roe,
        "operating_margin": operating_margin,
        "revenue": revenue,
        "operating_income": operating_income,
        "net_income": net_income,
        "equity": equity,
    }
