"""
analyzer.py
-----------
수집된 재무/시세 데이터를 바탕으로 종목별 점수를 매기고 추천 순위를 만듭니다.

점수 매기는 방식 (백분위 랭킹 방식):
  - PER, PBR : 낮을수록 저평가 → "낮을수록 높은 점수"
  - ROE, 영업이익률 : 높을수록 우량 → "높을수록 높은 점수"
  - 각 지표를 전체 종목 중 백분위(0~100)로 환산한 뒤, config.DEFAULT_WEIGHTS 가중치로 합산

[문법 포인트] pandas의 rank(pct=True)
  - 값들을 정렬했을 때 각 값이 전체에서 몇 번째 백분위인지(0~1 사이 값)를 계산해줍니다.
  - 예: [10, 20, 30] → rank(pct=True) = [0.33, 0.67, 1.0]
  - 절대값 대신 "상대적 순위"로 점수를 매기면, 종목군이 바뀌어도(코스피200 → 전체 등)
    같은 방식의 점수 체계를 그대로 쓸 수 있어 유지보수가 편합니다.
"""

import pandas as pd

import config


def _percentile_score(series: pd.Series, higher_is_better: bool) -> pd.Series:
    """
    시리즈(한 컬럼)를 0~100점 사이의 점수로 변환합니다.
    NaN(결측치)은 랭킹 계산에서 자동으로 제외되고, 결과도 NaN으로 남습니다.
    """
    pct = series.rank(pct=True, na_option="keep")
    if not higher_is_better:
        pct = 1 - pct
    return (pct * 100).round(1)


def score_universe(df: pd.DataFrame, weights: dict | None = None,
                    trend_weight: float = None) -> pd.DataFrame:
    """
    df 컬럼 요구사항: code, name, per, pbr, roe, operating_margin, (선택)mention_count

    [문법 포인트] 기본 인자 값으로 None을 쓰고 함수 안에서 실제 기본값을 채우는 패턴
      - `weights: dict = config.DEFAULT_WEIGHTS` 처럼 "가변 객체(dict)"를 기본값으로 직접
        쓰면, 여러 번 호출될 때 그 dict가 실수로 공유/변경될 위험이 있습니다.
        그래서 None을 기본값으로 두고, 함수 내부에서 `if weights is None: weights = ...`
        로 채우는 것이 파이썬의 안전한 관례입니다.
    """
    if weights is None:
        weights = config.DEFAULT_WEIGHTS
    if trend_weight is None:
        trend_weight = config.TREND_WEIGHT

    result = df.copy()

    # 이상치 제거: PER/PBR이 음수(적자 등으로 왜곡)이거나 비정상적으로 크면 랭킹에서 제외
    valid_per = result["per"].where((result["per"] > 0) & (result["per"] <= config.PER_MAX))
    valid_pbr = result["pbr"].where((result["pbr"] > 0) & (result["pbr"] <= config.PBR_MAX))

    result["per_score"] = _percentile_score(valid_per, higher_is_better=False)
    result["pbr_score"] = _percentile_score(valid_pbr, higher_is_better=False)
    result["roe_score"] = _percentile_score(result["roe"], higher_is_better=True)
    result["opm_score"] = _percentile_score(result["operating_margin"], higher_is_better=True)

    if "mention_count" in result.columns:
        result["trend_score"] = _percentile_score(result["mention_count"], higher_is_better=True)
    else:
        result["trend_score"] = 0.0

    # 결측 점수는 0점 처리 (해당 지표에서만 불이익, 전체 탈락시키지는 않음)
    score_cols = ["per_score", "pbr_score", "roe_score", "opm_score", "trend_score"]
    result[score_cols] = result[score_cols].fillna(0)

    result["total_score"] = (
        result["per_score"] * weights["per"]
        + result["pbr_score"] * weights["pbr"]
        + result["roe_score"] * weights["roe"]
        + result["opm_score"] * weights["opm"]
        + result["trend_score"] * trend_weight
    ).round(1)

    return result.sort_values("total_score", ascending=False).reset_index(drop=True)


def top_n(scored_df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """상위 n개 종목만 뽑아 보기 좋은 컬럼만 남깁니다."""
    cols = ["code", "name", "per", "pbr", "roe", "operating_margin",
            "per_score", "pbr_score", "roe_score", "opm_score", "trend_score", "total_score"]
    cols = [c for c in cols if c in scored_df.columns]
    return scored_df[cols].head(n)
