# 📈 재무 지표 기반 주식 스코어링 웹앱

DART 전자공시(재무) · 네이버 금융(시세) · 한국경제(뉴스 트렌드) · Yahoo Finance(글로벌 지표)
데이터를 모아 **PER · PBR · ROE · 영업이익률** 기준으로 종목 점수를 매기고
Streamlit 웹 화면에서 상위 종목을 보여주는 프로젝트입니다.

> ⚠️ 투자 조언 도구가 아닙니다. 공개 데이터를 기계적으로 계산한 참고 자료이며,
> 최종 투자 판단과 책임은 본인에게 있습니다.

---

## 1. 아키텍처 & 결정 사항 요약

| 결정 | 선택 | 이유 |
|---|---|---|
| 웹 프레임워크 | **Streamlit** | 파이썬만으로 빠르게 개발 가능, 데이터 앱에 최적화 |
| 데이터 수집 방식 | **배치(1일 1회) + SQLite 저장** | 응답 속도/안정성 확보, 이력 데이터 축적 가능 |
| 분석 대상 | **코스피 대형주 (샘플 40종목)** | 초기 버전으로 관리 용이, `data/kospi200.csv`만 수정하면 확장 가능 |
| DB | **SQLite** | 파일 하나로 동작, 별도 서버 설치 불필요 (초보자 친화적) |
| 재무 데이터 | DART Open API (`OpenDartReader`) | 공식 API라 안정적 |
| 시세 데이터 | 네이버 금융 크롤링 | 실시간 PER/PBR/현재가를 무료로 제공하는 사실상 표준 |
| 글로벌 지표 | Yahoo Finance (`yfinance`) | 종목별 점수엔 미반영, 시장 분위기 참고용 |
| 뉴스 트렌드 | 한경 헤드라인 언급 빈도 | 가중치를 낮게(5%) 두어 "보조 지표"로만 사용 |

## 2. 폴더 구조

```
stock_recommender/
├── app.py                  # Streamlit 웹 화면 (실행 진입점)
├── batch_update.py         # 데이터 수집 배치 스크립트 (실행 진입점)
├── analyzer.py             # PER/PBR/ROE/영업이익률 스코어링 로직
├── db.py                   # SQLite 저장/조회
├── config.py               # 설정값 (API 키, 가중치 등)
├── requirements.txt
├── collectors/
│   ├── dart_collector.py   # DART 재무제표 → ROE/영업이익률/EPS/BPS 계산
│   ├── naver_collector.py  # 네이버 금융 → 현재가/시가총액/PER/PBR 크롤링
│   ├── yahoo_collector.py  # Yahoo Finance → 글로벌 지수 동향
│   └── news_collector.py   # 한경 뉴스 → 종목 언급 빈도
└── data/
    ├── kospi200.csv        # 분석 대상 종목 리스트 (자유롭게 추가/수정)
    └── stock.db             # SQLite DB (최초 실행 시 자동 생성)
```

## 3. 설치 및 실행

### 3-1. 패키지 설치
```bash
pip install -r requirements.txt
```

### 3-2. DART API 키 발급 및 등록
1. https://opendart.fss.or.kr 에서 무료로 API 키 발급
2. 환경변수로 등록
```bash
export DART_API_KEY="발급받은키"     # Windows는 set DART_API_KEY=발급받은키
```

### 3-3. 데이터 수집 배치 실행 (최초 1회 + 원할 때마다)
```bash
python batch_update.py
```
- 종목마다 DART/네이버 요청을 하나씩 보내므로 종목 수에 따라 수 분 정도 걸릴 수 있습니다.
- 매일 아침 자동 갱신하고 싶다면 `README`의 `batch_update.py` 상단 crontab 예시를 참고하세요.

### 3-4. 웹앱 실행
```bash
streamlit run app.py
```
브라우저가 자동으로 열리지 않으면 터미널에 출력된 `http://localhost:8501` 주소로 접속하세요.

## 4. 종목 리스트 확장하기
`data/kospi200.csv`를 열어 `code,name,market` 형식으로 원하는 종목을 추가하면 됩니다.
(종목코드는 네이버 금융 URL의 6자리 숫자와 동일합니다)

## 5. 알려진 제한사항 (크롤링 기반이라 발생하는 이슈)
- 네이버 금융/한경 페이지 구조가 바뀌면 `naver_collector.py`, `news_collector.py`의
  CSS 선택자(`select_one("#_per")` 등)를 다시 확인해야 합니다.
- DART는 회사마다 계정과목명이 조금씩 달라(`매출액` vs `수익(매출액)`) 일부 종목은
  자동 매칭이 안 될 수 있습니다. 이 경우 `dart_collector.py`의 `find_amount()` 후보 리스트에
  해당 회사가 쓰는 계정명을 추가해주세요.
- 과도하게 빠른 연속 요청은 차단될 수 있어 `batch_update.py`에 종목당 약간의 지연(`sleep`)을
  넣어두었습니다. 종목이 많아지면 전체 실행 시간이 늘어납니다.

## 6. 파이썬 문법이 궁금하다면
이 프로젝트 코드 곳곳에 문법 설명 주석을 달아두었고, 키워드별로 정리한
`PYTHON_GUIDE.md`도 함께 준비했습니다. 코드를 읽다가 낯선 문법이 나오면 그 파일에서 찾아보세요.
