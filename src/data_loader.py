"""
원두 검색광고 데이터 로더

data/ 폴더의 원본 CSV(네이버·구글 광고 리포트 export 형식, UTF-8 BOM, 퍼센트 문자열 포함)를
분석·시각화하기 쉬운 형태의 pandas DataFrame으로 변환한다.

원본 CSV는 절대 수정하지 않는다 (data/ 는 read-only 원본으로 취급).
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _pct_to_float(series: pd.Series) -> pd.Series:
    """'3.34%' 같은 문자열 컬럼을 float(3.34, 단위=%) 로 변환."""
    return (
        series.astype(str)
        .str.replace("%", "", regex=False)
        .str.strip()
        .replace({"": None, "nan": None})
        .astype(float)
    )


def _read_csv(name: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name, encoding="utf-8-sig", **kwargs)


def load_campaign_daily() -> tuple[pd.DataFrame, pd.Series]:
    """일별 캠페인 추이. 마지막 '합계' 행은 분리해서 별도로 반환한다.

    Returns:
        (일별 DataFrame(합계 제외, 날짜 오름차순, 학습기간 bool 컬럼 포함), 합계 Series)
    """
    df = _read_csv("campaign_daily.csv")
    total_row = df[df["날짜"] == "합계"].iloc[0]
    df = df[df["날짜"] != "합계"].copy()

    df["날짜"] = pd.to_datetime(df["날짜"])
    df["CTR"] = _pct_to_float(df["CTR"])
    df["전환율"] = _pct_to_float(df["전환율"])
    df["학습기간"] = df["학습 기간"].fillna("").str.strip().eq("Y")
    df = df.drop(columns=["학습 기간"]).sort_values("날짜").reset_index(drop=True)
    return df, total_row


def load_ad_groups() -> pd.DataFrame:
    df = _read_csv("ad_groups.csv")
    df["CTR"] = _pct_to_float(df["CTR"])
    return df


def load_keywords() -> pd.DataFrame:
    df = _read_csv("keywords.csv")
    df["CTR"] = _pct_to_float(df["CTR"])
    df["고객 아님"] = df["고객 아님"].fillna("").str.strip().eq("Y")
    return df


def load_search_terms() -> pd.DataFrame:
    df = _read_csv("search_terms.csv")
    df["CTR"] = _pct_to_float(df["CTR"])
    df["무관 검색어"] = df["관련도"].eq("무관")
    return df


def load_device_hour() -> tuple[pd.DataFrame, pd.DataFrame]:
    """device_hour.csv 는 '구분' 컬럼에 기기/시간대 두 차원이 섞여 있어 분리한다."""
    df = _read_csv("device_hour.csv")
    df["CTR"] = _pct_to_float(df["CTR"])

    device_df = df[df["구분"] == "기기"].drop(columns=["구분"]).rename(columns={"값": "기기"}).reset_index(drop=True)

    hour_df = df[df["구분"] == "시간대"].drop(columns=["구분"]).rename(columns={"값": "시간대"}).reset_index(drop=True)
    hour_df["시"] = hour_df["시간대"].str.slice(0, 2).astype(int)
    hour_df = hour_df.sort_values("시").reset_index(drop=True)

    return device_df, hour_df


def load_placements() -> pd.DataFrame:
    """플레이스먼트(게재위치) 리포트. 검색 캠페인이라 데이터가 없을 수 있다."""
    return _read_csv("placements.csv")


def load_diagnosis() -> tuple[dict, pd.DataFrame]:
    """diagnosis.csv 는 (계정 메타정보) + (빈 줄) + (진단 테이블) 구조의 비정형 CSV.

    Returns:
        (meta dict, 진단 이슈 DataFrame[심각도,문제,설명,근거,조치])
    """
    raw = (DATA_DIR / "diagnosis.csv").read_text(encoding="utf-8-sig").splitlines()

    meta: dict[str, str] = {}
    table_start = None
    for i, line in enumerate(raw):
        if not line.strip():
            continue
        if line.startswith("심각도,문제"):
            table_start = i
            break
        key, _, value = line.partition(",")
        meta[key.strip()] = value.strip()

    table_text = "\n".join(raw[table_start:])
    from io import StringIO

    issues = pd.read_csv(StringIO(table_text))

    severity_order = {"높음": 0, "보통": 1, "낮음": 2}
    issues["_순서"] = issues["심각도"].map(severity_order).fillna(9)
    issues = issues.sort_values("_순서").drop(columns="_순서").reset_index(drop=True)

    return meta, issues


def won(value: float) -> str:
    """숫자를 '₩12,345' 형식으로 표시."""
    if pd.isna(value):
        return "-"
    return f"₩{value:,.0f}"


def pct(value: float) -> str:
    if pd.isna(value):
        return "-"
    return f"{value:.2f}%"
