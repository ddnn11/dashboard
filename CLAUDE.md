# CLAUDE.md

이 파일은 이 저장소에서 작업하는 Claude Code에게 주는 가이드입니다.

## 프로젝트 개요

'원두'(식품/F&B, 커피 원두 구독 서비스) 검색광고 계정의 성과 데이터를 분석하고,
Streamlit 대시보드로 시각화하는 프로젝트입니다. 원본 데이터는 네이버/구글 검색광고
리포트를 CSV로 export한 것이며 `data/` 폴더에 있습니다.

- 광고 목표: 판매(구독 신청 전환) · 입찰 전략: 클릭수 최대화
- 분석 기간: 2026-07-06 ~ 2026-08-04 (30일)
- **핵심 이슈: 이 기간 동안 구독 신청(전환)이 0건입니다.** 총 비용 ₩49,726을 지출했지만
  전환이 발생하지 않았습니다. 원인 분석과 조치 제안이 `data/diagnosis.csv`에 정리되어
  있으며, 대시보드의 "진단 리포트" 탭에서 볼 수 있습니다. 이 배경을 모르고 코드를 보면
  "왜 전환율/CPA 계산 로직에서 자꾸 0이나 None이 나오지?"라고 오해하기 쉬우니 주의하세요.
  버그가 아니라 실제 데이터 상태입니다.

## 환경 설정 & 실행 명령어

가상환경은 `venv/`에 이미 만들어져 있습니다 (Python 3.14).

```bash
# 가상환경 활성화 (PowerShell)
.\venv\Scripts\Activate.ps1

# 의존성 설치 (이미 설치되어 있음. requirements.txt 변경 시에만 실행)
pip install -r requirements.txt

# 대시보드 실행
streamlit run app.py
```

패키지 버전을 `==`로 완전히 고정(풀 freeze)하지 마세요. `requirements.txt`는 일부러
`streamlit>=1.39`처럼 하한선만 지정합니다 — 로컬 개발 머신은 Python 3.14(최신)라서
`pip freeze` 그대로 고정하면 Streamlit Community Cloud(보통 더 오래된 Python 버전 제공)에서
그 정확한 버전의 wheel을 못 찾아 배포가 실패합니다. 새 패키지를 추가할 때도 최소 버전만
적어두고, 로컬 venv에는 `pip install <패키지명>`으로 최신 버전을 설치해 개발하세요.

## 폴더 구조

```
marketing_dashboard/
├── data/                  # 원본 CSV (읽기 전용 — 절대 수정하지 않는다)
├── src/
│   └── data_loader.py     # CSV → 정제된 DataFrame 변환 함수 모음
├── app.py                 # Streamlit 대시보드 (단일 페이지, 탭 구조) — 실제 배포 대상
├── build_static_site.py   # docs/index.html을 생성하는 스크립트 (GitHub Pages용 정적 백업)
├── docs/index.html        # 생성된 정적 스냅샷 (직접 수정 금지, build_static_site.py로만 갱신)
├── requirements.txt
└── CLAUDE.md
```

이 프로젝트는 배포 형태가 두 가지입니다. 헷갈리지 않게 구분하세요:
- **`app.py` (Streamlit)** — 실제로 쓰는 인터랙티브 대시보드. Streamlit Community Cloud에
  배포. 기간 필터 등 동적 기능은 여기에만 있습니다.
- **`docs/index.html` (정적 HTML+Plotly)** — GitHub Pages는 서버를 못 띄우므로 Streamlit
  앱을 그대로 호스팅할 수 없어서 만든 읽기 전용 스냅샷/백업입니다. 데이터가 바뀌면
  `python build_static_site.py`로 재생성하세요. 새 기능은 원칙적으로 `app.py`에 먼저
  만들고, 필요할 때만 `build_static_site.py`에도 반영합니다.

새 분석/차트를 추가할 때는 데이터 정제 로직은 `src/data_loader.py`에, 화면 구성은
`app.py`에 두는 역할 분리를 유지하세요. 노트북(`.ipynb`)으로 탐색할 경우 `notebooks/`
폴더를 새로 만들어 사용하고, 결과가 확정되면 `data_loader.py`로 옮기세요.

## 데이터 스키마 & 주의사항 (중요)

모든 CSV는 **UTF-8 BOM**(`utf-8-sig`)으로 인코딩되어 있습니다. `pd.read_csv`에
`encoding="utf-8-sig"`를 반드시 지정하세요 (`data_loader._read_csv`가 이미 처리함).

| 파일 | 내용 | 주의사항 |
|---|---|---|
| `campaign_daily.csv` | 일별 성과 추이 | 마지막 행이 `날짜== "합계"`인 합계 행. 일별 집계/차트에서 반드시 제외할 것 (`load_campaign_daily()`가 분리해서 반환). `학습 기간` 컬럼은 처음 3일만 `Y` — 스마트 입찰 학습 기간이라 성과가 낮게 나오는 게 정상. |
| `ad_groups.csv` | 광고그룹별 집계 (원두 구독 / 취향 맞춤 추천) | 2개 그룹뿐, 소규모 데이터 |
| `keywords.csv` | 키워드별 성과 | `고객 아님` 컬럼(Y/N) = 비즈니스 타겟과 어긋나 제외 권고된 키워드. 이 계정은 **키워드 6개 전부** Y (비용의 100%가 여기 해당) |
| `search_terms.csv` | 실제 검색어 리포트 | `관련도` 컬럼이 `정확 일치`/`무관`. `무관` 검색어가 전체 비용의 약 73%를 차지 — 낭비 지출의 핵심 근거 |
| `device_hour.csv` | 기기별 + 시간대별 성과가 **한 파일에 섞여** 있음 | `구분` 컬럼으로 `기기`/`시간대`를 먼저 분리해야 함 (`load_device_hour()`가 처리, 두 DataFrame으로 분리 반환) |
| `placements.csv` | 게재위치(디스플레이) 리포트 | **헤더만 있고 데이터 없음** — 검색 캠페인만 운영 중이라 정상. `.empty` 체크 후 안내 메시지 처리할 것 |
| `diagnosis.csv` | 계정 진단 리포트 | 일반 CSV가 아님: 상단 몇 줄은 `키,값` 메타정보 → 빈 줄 → `심각도,문제,설명,근거,조치` 표. `load_diagnosis()`가 파싱해서 `(meta dict, issues DataFrame)`로 반환 |

숫자 관련 컬럼:
- `CTR`, `전환율`은 `"3.34%"` 형태의 **문자열**로 들어옵니다. `data_loader._pct_to_float()`로
  숫자(퍼센트 단위, 예: `3.34`)로 변환해서 사용하세요.
- `비용`, `평균 CPC`, `노출수`, `클릭수`는 이미 숫자(원 단위, 콤마 없음)입니다.
- `구독 신청`은 float이며 이 데이터셋에서는 전부 `0.00`입니다.
- 금액/퍼센트를 화면에 표시할 때는 `data_loader.won()` / `data_loader.pct()` 헬퍼로
  포맷을 통일하세요 (`₩12,345`, `4.56%`).

## 코딩 컨벤션

- 컬럼명은 원본 한글 컬럼명을 그대로 유지합니다 (영문으로 임의 변환하지 않음). 사용자와
  이해관계자가 원본 리포트 용어(노출수, 클릭수, CTR, 전환당비용 등)에 익숙하기 때문입니다.
- 데이터 로딩 함수는 `src/data_loader.py`에만 두고 `@st.cache_data`는 `app.py`의
  최상위 `load_all()`에서 한 번만 적용합니다 (data_loader는 Streamlit에 의존하지 않는
  순수 pandas 함수로 유지 — 노트북/스크립트에서도 재사용 가능하게).
- 새 차트는 `plotly.express`/`plotly.graph_objects` 사용 (Streamlit 내장 차트보다
  툴팁·색상 커스터마이징이 자유로움).
- 원본 CSV(`data/*.csv`)는 절대 덮어쓰거나 정제된 값으로 수정하지 않습니다. 정제는 항상
  `data_loader.py`의 함수 안에서, 로드 시점에 수행합니다.

## 배포 (Streamlit Community Cloud)

GitHub Pages는 정적 파일만 서빙하므로 Streamlit 앱은 열 수 없습니다. 실제 서비스는
[share.streamlit.io](https://share.streamlit.io)(Streamlit Community Cloud, 무료)에
GitHub 저장소(`github.com/ddnn11/dashboard`)를 연결해서 배포합니다:

1. share.streamlit.io에 GitHub 계정으로 로그인 (Claude가 대신 로그인할 수 없음 — 사용자가 직접)
2. "New app" → repository: `ddnn11/dashboard`, branch: `main`, main file path: `app.py`
3. Deploy 클릭. 빌드 로그에서 `requirements.txt` 설치가 실패하면 버전 하한선을 더
   낮추거나(예: `numpy>=1.26`) Advanced settings에서 Python 버전을 조정
4. 배포 후 URL은 보통 `https://<임의문자열>.streamlit.app` 형태

`data/*.csv`도 저장소에 커밋되어 있어야 배포된 앱이 데이터를 읽을 수 있습니다(현재
포함되어 있음). 데이터를 갱신하면 `git push`만 하면 Streamlit Cloud가 자동 재배포합니다.

## 앞으로 데이터가 추가될 때

- 새 기간 데이터가 추가되면 같은 스키마의 CSV를 `data/`에 그대로 덮어쓰기(또는 날짜별
  파일 분리)하면 됩니다. `campaign_daily.csv`의 합계 행 재계산 여부만 확인하세요.
- 전환(구독 신청)이 실제로 발생하기 시작하면 `app.py`의 CPA 계산·"전환 0건" 경고 배너
  로직이 정상적인 값으로 자연스럽게 전환되도록 이미 방어적으로 작성되어 있습니다
  (`cpa = cost / conv if conv else None`).
