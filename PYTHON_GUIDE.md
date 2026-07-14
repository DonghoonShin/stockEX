# 🐍 파이썬 문법 가이드 (이 프로젝트 코드 기준)

다른 언어 개발 경험이 있다는 전제로, "파이썬만의 특이한 점" 위주로 정리했습니다.
각 키워드/문법이 **이 프로젝트의 어느 파일에서 어떻게 쓰였는지**를 예시로 들었으니,
해당 파일을 열어 실제 문맥에서 다시 확인하면 이해가 빨라집니다.

---

## 1. 제어 흐름 키워드

| 키워드 | 용도 | 사용법 / 예시 |
|---|---|---|
| `if / elif / else` | 조건 분기 | `if fs is None: return None` (dart_collector.py). 중괄호 `{}` 없이 **들여쓰기(보통 스페이스 4칸)** 로 블록을 구분하는 것이 자바/C계열과 가장 다른 점입니다. |
| `for ... in ...` | 반복 (배열의 index가 아니라 "값 자체"를 순회) | `for name, ticker in GLOBAL_INDICES.items():` (yahoo_collector.py). C의 `for(i=0;i<n;i++)`와 달리 컬렉션의 원소를 직접 꺼냅니다. |
| `while` | 조건이 참인 동안 반복 | 이 프로젝트에는 없지만 문법은 `while 조건:` 형태로 if와 동일 |
| `break` | 반복문 즉시 탈출 | 가장 가까운 for/while 하나만 빠져나옵니다 |
| `continue` | 이번 반복만 건너뛰고 다음 반복으로 | `dart_collector.py`의 `find_amount()`에서 매칭 실패 시 다음 후보 이름으로 넘어갈 때 사용 |
| `pass` | "아무것도 안 함"을 명시 (문법상 코드가 필요한 자리를 채움) | 이 프로젝트엔 없지만, 예: `except Exception: pass` |

## 2. 함수 / 클래스 관련 키워드

| 키워드 | 용도 | 사용법 / 예시 |
|---|---|---|
| `def` | 함수 정의 | `def get_price_info(stock_code: str) -> dict \| None:` (naver_collector.py) |
| `return` | 값을 반환하고 함수 종료 | 함수 어디서든 여러 번 쓸 수 있음 (조기 반환으로 중첩을 줄이는 것이 파이썬 스타일) |
| `class` | 클래스 정의 | 이 프로젝트는 함수형 스타일 위주라 직접 정의한 클래스는 없지만, `OpenDartReader`, `BeautifulSoup` 등이 모두 클래스입니다 |
| `self` | 인스턴스 메서드의 첫 번째 매개변수 (자기 자신을 가리킴) | 자바의 `this`와 동일한 역할이지만, 파이썬은 **명시적으로 매개변수에 적어줘야** 합니다: `def method(self, ...)` |
| `lambda` | 이름 없는 짧은 함수 | `lambda x: x*2` 형태. 이 프로젝트엔 없지만 `sorted(list, key=lambda x: x["score"])`처럼 정렬 기준을 줄 때 자주 씀 |
| `yield` | 함수를 "제너레이터"로 만듦 (호출할 때마다 값을 하나씩 내어줌) | `db.py`의 `db_cursor()` 함수에서 `@contextmanager`와 함께 사용. `yield` 이전/이후 코드가 각각 with문의 "진입 시/종료 시"에 대응됩니다 |
| `global` | 함수 안에서 모듈 전역 변수에 값을 "다시 대입"할 때 필요 | `dart_collector.py`의 `get_client()`에서 `_dart` 캐시 변수를 채울 때 사용 |

## 3. 예외 처리 키워드

| 키워드 | 용도 | 사용법 / 예시 |
|---|---|---|
| `try` | 예외가 날 수 있는 코드 블록 시작 | 외부 API/크롤링 호출은 전부 `try`로 감쌈 (naver_collector.py, dart_collector.py 등) |
| `except` | 특정 예외를 잡아 처리 | `except requests.RequestException as e:` 처럼 예외 타입을 지정하면 "그 종류의 에러만" 잡습니다. 그냥 `except:`로 다 잡는 것은 버그를 숨길 수 있어 지양합니다 |
| `finally` | 예외 발생 여부와 상관없이 항상 실행 | `db.py`의 `db_cursor()`에서 커넥션을 항상 닫기 위해 사용 |
| `raise` | 예외를 직접 발생시킴 | `dart_collector.py`의 `get_client()`에서 API 키가 없으면 `raise RuntimeError(...)` |

## 4. 자원 관리: `with` 문 (Context Manager)

```python
with sqlite3.connect(...) as conn:
    ...
# 블록이 끝나면 conn이 자동으로 닫힘 (에러가 나도 닫힘)
```
파일, DB 커넥션, 네트워크 연결처럼 "다 쓰면 반드시 정리해야 하는 자원"을 다룰 때
`open()/close()`를 직접 짝지어 호출하는 대신 `with`를 씁니다.
`@contextmanager` 데코레이터를 쓰면 직접 만든 함수도 `with`에서 쓸 수 있게 됩니다 (`db.py` 참고).

## 5. 비교/논리 연산자

| 연산자 | 용도 | 비고 |
|---|---|---|
| `is` / `is not` | "같은 객체인가"를 비교 (특히 `None` 체크에 사용) | `if fs is None:` — `== None`보다 `is None`을 관례적으로 사용 |
| `==` / `!=` | "값이 같은가"를 비교 | 대부분의 값 비교에는 이걸 사용 |
| `and / or / not` | 논리 연산 (자바의 `&&, \|\|, !`에 대응) | `if net_income is not None and equity and equity != 0:` (dart_collector.py) |
| `in` | 포함 여부 확인 (또는 반복문에서 순회) | `if "mention_count" in result.columns:` (analyzer.py) |

## 6. 자료구조 & 컴프리헨션

- **리스트** `[1, 2, 3]`, **딕셔너리** `{"key": "value"}`, **튜플** `(1, 2)` — 자바의 배열/HashMap과 유사하지만 타입을 미리 선언하지 않습니다.
- **리스트 컴프리헨션**: `[표현식 for 항목 in 리스트 if 조건]`
  예: `naver_collector.py`의 `[tag.get_text(strip=True) for tag in soup.select("a") if ...]`
  → for문 + 빈 리스트 만들고 append 하는 코드를 한 줄로 줄인 것입니다.
- **딕셔너리 컴프리헨션**: `{키: 값 for 항목 in 리스트}` — 딕셔너리 버전 (yahoo_collector.py 설명 참고)
- **언패킹(unpacking)**: `for code, name in companies:` 처럼 튜플/리스트를 여러 변수에 한 번에 나눠 받는 문법

## 7. 타입 힌트 (선택 사항, 강제 아님)

```python
def get_financial_ratios(stock_code: str, year: int) -> dict | None:
```
- `stock_code: str` → "이 매개변수는 문자열이어야 한다"는 **힌트**입니다. 실제로 다른 타입을 넣어도 에러가 나지 않습니다(자바의 컴파일 타입 체크와 다름).
- `-> dict | None` → 반환 타입 힌트. `A | B`는 "A 또는 B 타입"이라는 뜻입니다.
- 실행에는 영향이 없지만, 함수를 어떻게 써야 하는지 코드만 보고 알 수 있어 협업/유지보수에 큰 도움이 됩니다.

## 8. 문자열 포맷팅: f-string

```python
url = f"https://finance.naver.com/item/main.naver?code={stock_code}"
```
`f"...{표현식}..."` 형태로 문자열 안에 변수/계산식을 바로 넣습니다. `+`로 문자열을 이어붙이는 것보다 가독성이 좋아 파이썬에서는 사실상 표준입니다.

## 9. 데코레이터 (`@`)

```python
@contextmanager
def db_cursor():
    ...
```
`@무언가` 형태로 함수/메서드 위에 붙여서, 그 함수의 동작을 감싸거나 바꿔주는 문법입니다.
"함수를 인자로 받아 또 다른 함수를 반환하는 함수"라고 이해하면 됩니다. (`db.py`의 `db_cursor`가 예시)

## 10. 모듈/패키지 import

| 문법 | 의미 |
|---|---|
| `import config` | config.py 파일 전체를 가져와 `config.DB_PATH`처럼 접근 |
| `from collectors import dart_collector` | `collectors` 패키지 안의 `dart_collector` 모듈을 가져옴 |
| `from contextlib import contextmanager` | 특정 이름 하나만 콕 집어서 가져옴 (이후 `contextmanager`만 쓰면 됨) |
| `import pandas as pd` | 긴 이름에 별칭(alias)을 붙여 짧게 사용 (`pd.DataFrame`) |

`collectors/__init__.py` 파일이 (내용이 비어있더라도) 존재해야 `collectors` 폴더를
"패키지"로 인식해서 `from collectors import ...`가 동작합니다.

## 11. `if __name__ == "__main__":`

```python
if __name__ == "__main__":
    run()
```
이 파일을 **직접 실행**했을 때만 아래 코드를 실행하고, 다른 파일에서 **import** 했을 때는
실행하지 않도록 막는 관용구입니다. (`batch_update.py` 참고) 재사용 가능한 모듈이면서
동시에 실행 스크립트로도 쓰고 싶을 때 파이썬에서 거의 항상 쓰는 패턴입니다.
