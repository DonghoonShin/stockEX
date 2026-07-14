"""
app.py
------
Streamlit으로 만든 웹 화면입니다. 아래 명령으로 실행합니다.

    streamlit run app.py

Streamlit의 핵심 아이디어: 이 파일은 "위에서 아래로 한 번 쭉 실행되는 평범한 파이썬 스크립트"입니다.
화면에서 슬라이더를 움직이거나 버튼을 누르면, 이 스크립트 전체가 처음부터 다시 실행되면서
새로운 화면을 그립니다. (별도의 "이벤트 핸들러"를 작성할 필요가 없는 것이 특징)

[문법 포인트] st.session_state
  - 스크립트가 매번 처음부터 다시 실행되기 때문에, 일반 변수는 값이 유지되지 않습니다.
  - "다시 실행돼도 유지하고 싶은 값"은 st.session_state라는 딕셔너리 같은 저장소에 넣어둡니다.
"""

import datetime

import pandas as pd
import streamlit as st

import config
import db
import analyzer
from collectors import yahoo_collector

st.set_page_config(page_title="주식 가치 스코어링", page_icon="📈", layout="wide")
db.init_db()

st.title("📈 재무 지표 기반 주식 스코어링")
st.caption(
    "재무: DART 전자공시 · 시세: 네이버 금융 · 글로벌 참고: Yahoo Finance · 뉴스 트렌드: 한국경제(한경)"
)
st.warning(
    "⚠️ 이 화면은 공개 재무/시세 데이터를 기계적으로 계산한 참고 자료이며, "
    "투자 조언이나 매수/매도 추천이 아닙니다. 투자 판단과 그 결과에 대한 책임은 본인에게 있습니다.",
    icon="⚠️",
)

# ── 사이드바: 가중치 설정 ────────────────────────────────────────
st.sidebar.header("⚙️ 스코어 가중치 설정")
st.sidebar.caption("네 지표의 중요도를 직접 조절해보세요. (합이 100이 아니어도 내부적으로 비율 계산됩니다)")

w_per = st.sidebar.slider("PER (저평가, 낮을수록 좋음)", 0, 100, int(config.DEFAULT_WEIGHTS["per"] * 100))
w_pbr = st.sidebar.slider("PBR (저평가, 낮을수록 좋음)", 0, 100, int(config.DEFAULT_WEIGHTS["pbr"] * 100))
w_roe = st.sidebar.slider("ROE (수익성, 높을수록 좋음)", 0, 100, int(config.DEFAULT_WEIGHTS["roe"] * 100))
w_opm = st.sidebar.slider("영업이익률 (본업 수익성, 높을수록 좋음)", 0, 100, int(config.DEFAULT_WEIGHTS["opm"] * 100))

weight_sum = max(w_per + w_roe + w_pbr + w_opm, 1)  # 0으로 나누는 것 방지
weights = {
    "per": w_per / weight_sum,
    "pbr": w_pbr / weight_sum,
    "roe": w_roe / weight_sum,
    "opm": w_opm / weight_sum,
}

top_n = st.sidebar.number_input("추천 종목 수", min_value=5, max_value=40, value=10, step=5)

st.sidebar.divider()
st.sidebar.caption(
    "데이터는 실시간이 아니라, batch_update.py를 실행한 시점 기준의 스냅샷입니다.\n\n"
    "최신 데이터로 갱신하려면 터미널에서 아래 명령을 실행하세요:\n"
    "`python batch_update.py`"
)

# ── 글로벌 시장 동향 (참고용) ────────────────────────────────────
with st.expander("🌍 글로벌 시장 동향 (참고 지표)", expanded=False):
    trend = yahoo_collector.get_global_market_trend()
    cols = st.columns(len(trend))
    # [문법 포인트] zip(cols, trend.items())
    #   - 두 개의 반복 가능한 객체(리스트, 딕셔너리 등)를 짝지어 동시에 순회할 때 zip을 씁니다.
    for col, (name, pct) in zip(cols, trend.items()):
        if pct is None:
            col.metric(name, "N/A")
        else:
            col.metric(name, f"{pct:+.2f}%")

# ── 최신 스코어 데이터 로드 ──────────────────────────────────────
latest_date = db.get_latest_date("scores")

if latest_date is None:
    st.info(
        "아직 수집된 데이터가 없습니다. 먼저 터미널에서 다음 명령을 실행해주세요:\n\n"
        "```bash\nexport DART_API_KEY=발급받은키\npython batch_update.py\n```"
    )
    st.stop()  # 이후 코드를 실행하지 않고 여기서 멈춤

raw = db.fetch_dataframe(
    """
    SELECT s.code, c.name, p.per, p.pbr, f.roe, f.operating_margin,
           n.mention_count
    FROM scores s
    JOIN companies c ON c.code = s.code
    LEFT JOIN prices p ON p.code = s.code AND p.date = s.date
    LEFT JOIN financials f ON f.code = s.code AND f.date = s.date
    LEFT JOIN news_trend n ON n.code = s.code AND n.date = s.date
    WHERE s.date = ?
    """,
    (latest_date,),
)

st.subheader(f"🏆 추천 상위 {top_n}개 종목 (기준일: {latest_date})")

if raw.empty:
    st.warning("스코어 데이터를 불러오지 못했습니다.")
    st.stop()

scored = analyzer.score_universe(raw, weights=weights)
result = analyzer.top_n(scored, n=top_n)

display_df = result.rename(columns={
    "code": "종목코드", "name": "종목명", "per": "PER", "pbr": "PBR",
    "roe": "ROE(%)", "operating_margin": "영업이익률(%)",
    "per_score": "PER점수", "pbr_score": "PBR점수",
    "roe_score": "ROE점수", "opm_score": "영업이익률점수",
    "trend_score": "뉴스트렌드점수", "total_score": "종합점수",
})

st.dataframe(
    display_df,
    width="stretch",
    hide_index=True,
    column_config={
        "종합점수": st.column_config.ProgressColumn(
            "종합점수", min_value=0, max_value=100, format="%.1f"
        ),
    },
)

# ── 종목 상세 보기 ───────────────────────────────────────────────
st.subheader("🔍 종목 상세")
selected_name = st.selectbox("종목을 선택하세요", result["name"].tolist())
detail = result[result["name"] == selected_name].iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("PER", f"{detail['per']:.2f}" if pd.notna(detail["per"]) else "N/A")
c2.metric("PBR", f"{detail['pbr']:.2f}" if pd.notna(detail["pbr"]) else "N/A")
c3.metric("ROE", f"{detail['roe']:.2f}%" if pd.notna(detail["roe"]) else "N/A")
c4.metric("영업이익률", f"{detail['operating_margin']:.2f}%" if pd.notna(detail["operating_margin"]) else "N/A")

st.bar_chart(
    detail[["per_score", "pbr_score", "roe_score", "opm_score", "trend_score"]]
    .rename({
        "per_score": "PER", "pbr_score": "PBR", "roe_score": "ROE",
        "opm_score": "영업이익률", "trend_score": "뉴스트렌드",
    })
)

st.caption(f"마지막 데이터 갱신: {latest_date} · 오늘 날짜: {datetime.date.today().isoformat()}")
