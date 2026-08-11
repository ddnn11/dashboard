"""
원두 검색광고 마케팅 대시보드 (Streamlit)

실행:
    venv\\Scripts\\streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import data_loader as dl

st.set_page_config(page_title="원두 검색광고 대시보드", page_icon="☕", layout="wide")


@st.cache_data
def load_all():
    daily, daily_total = dl.load_campaign_daily()
    ad_groups = dl.load_ad_groups()
    keywords = dl.load_keywords()
    search_terms = dl.load_search_terms()
    device_df, hour_df = dl.load_device_hour()
    placements = dl.load_placements()
    meta, issues = dl.load_diagnosis()
    return {
        "daily": daily,
        "daily_total": daily_total,
        "ad_groups": ad_groups,
        "keywords": keywords,
        "search_terms": search_terms,
        "device_df": device_df,
        "hour_df": hour_df,
        "placements": placements,
        "meta": meta,
        "issues": issues,
    }


data = load_all()
daily = data["daily"]
daily_total = data["daily_total"]
meta = data["meta"]

# ---------------------------------------------------------------- 헤더 / 필터
st.title("☕ 원두 검색광고 대시보드")
st.caption(
    f"{meta.get('업체', '-')} · {meta.get('업종', '-')} · {meta.get('캠페인', '-')} · "
    f"목표: {meta.get('목표', '-')} · 입찰 전략: {meta.get('입찰 전략', '-')} · 기간: {meta.get('기간', '-')}"
)

min_date, max_date = daily["날짜"].min().date(), daily["날짜"].max().date()
date_range = st.sidebar.date_input(
    "기간 선택", value=(min_date, max_date), min_value=min_date, max_value=max_date
)
exclude_learning = st.sidebar.checkbox("학습 기간(초반 3일) 제외", value=False)

st.sidebar.divider()
st.sidebar.caption(
    "학습 기간 동안은 스마트 입찰이 데이터를 모으며 다양한 입찰을 시도합니다. "
    "이 기간 성과는 정상보다 낮게 나오는 것이 정상입니다."
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:
    start, end = min_date, max_date

mask = (daily["날짜"].dt.date >= start) & (daily["날짜"].dt.date <= end)
if exclude_learning:
    mask &= ~daily["학습기간"]
view = daily[mask]

# ---------------------------------------------------------------- KPI
imps = int(view["노출수"].sum())
clicks = int(view["클릭수"].sum())
cost = int(view["비용"].sum())
conv = float(view["구독 신청"].sum())
ctr = (clicks / imps * 100) if imps else 0.0
cpc = (cost / clicks) if clicks else 0.0
cpa = (cost / conv) if conv else None

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("노출수", f"{imps:,}")
c2.metric("클릭수", f"{clicks:,}")
c3.metric("CTR", dl.pct(ctr))
c4.metric("평균 CPC", dl.won(cpc))
c5.metric("비용", dl.won(cost))
c6.metric("구독 신청(전환)", f"{conv:,.0f}", help="선택 기간 내 전환 수. 0이면 광고비 대비 전환이 발생하지 않은 것입니다.")

if conv == 0:
    st.error(
        f"⚠️ 선택한 기간 동안 **구독 신청 전환이 0건**입니다. 총 {dl.won(cost)}을 지출했지만 전환당비용(CPA)을 계산할 수 없습니다. "
        "아래 '진단 리포트' 탭에서 원인과 조치를 확인하세요.",
        icon="⚠️",
    )

st.divider()

tab_trend, tab_targeting, tab_context, tab_diagnosis = st.tabs(
    ["📈 일별 추이", "🎯 타겟팅 성과 (광고그룹·키워드·검색어)", "📱 기기·시간대", "🩺 진단 리포트"]
)

# ---------------------------------------------------------------- 일별 추이
with tab_trend:
    left, right = st.columns([2, 1])

    with left:
        fig = go.Figure()
        fig.add_bar(x=view["날짜"], y=view["비용"], name="비용(₩)", opacity=0.35, yaxis="y2")
        fig.add_scatter(x=view["날짜"], y=view["클릭수"], name="클릭수", mode="lines+markers")
        learning_days = view[view["학습기간"]]
        if not learning_days.empty:
            fig.add_scatter(
                x=learning_days["날짜"],
                y=learning_days["클릭수"],
                name="학습 기간",
                mode="markers",
                marker=dict(size=12, symbol="star", color="orange"),
            )
        fig.update_layout(
            title="일별 클릭수 vs 비용",
            yaxis=dict(title="클릭수"),
            yaxis2=dict(title="비용(₩)", overlaying="y", side="right", showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            height=420,
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig_ctr = px.line(view, x="날짜", y="CTR", markers=True, title="일별 CTR(%) 추이")
        fig_ctr.update_layout(height=420)
        st.plotly_chart(fig_ctr, use_container_width=True)

    dow_order = ["월", "화", "수", "목", "금", "토", "일"]
    by_dow = view.groupby("요일", as_index=False)[["노출수", "클릭수", "비용"]].sum()
    by_dow["요일"] = pd.Categorical(by_dow["요일"], categories=dow_order, ordered=True)
    by_dow = by_dow.sort_values("요일")
    by_dow["CTR"] = (by_dow["클릭수"] / by_dow["노출수"] * 100).round(2)

    fig_dow = px.bar(by_dow, x="요일", y="비용", text="CTR", title="요일별 비용 (막대 위 숫자 = CTR %)")
    fig_dow.update_traces(texttemplate="%{text}%", textposition="outside")
    st.plotly_chart(fig_dow, use_container_width=True)

    with st.expander("일별 원본 데이터 보기"):
        st.dataframe(view, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------- 타겟팅 성과
with tab_targeting:
    st.subheader("광고그룹별 성과")
    ag = data["ad_groups"]
    fig_ag = px.bar(
        ag, x="광고그룹", y=["노출수", "클릭수"], barmode="group", title="광고그룹별 노출수 · 클릭수"
    )
    c1, c2 = st.columns([1, 1])
    c1.plotly_chart(fig_ag, use_container_width=True)
    fig_ag_cost = px.bar(ag, x="광고그룹", y="비용", color="평균 품질평가점수", title="광고그룹별 비용 (색상=품질평가점수)")
    c2.plotly_chart(fig_ag_cost, use_container_width=True)
    st.dataframe(ag, use_container_width=True, hide_index=True)

    st.subheader("키워드별 성과")
    kw = data["keywords"]
    st.caption("🚩 '고객 아님' = 비즈니스 타겟과 어긋나 진단 리포트에서 제외 권고된 키워드")

    def _highlight_not_customer(row):
        return ["background-color: #ffe4e1" if row["고객 아님"] else "" for _ in row]

    st.dataframe(
        kw.style.apply(_highlight_not_customer, axis=1).format({"CTR": "{:.2f}%", "비용": "₩{:,.0f}", "평균 CPC": "₩{:,.0f}"}),
        use_container_width=True,
        hide_index=True,
    )
    not_customer_cost = int(kw.loc[kw["고객 아님"], "비용"].sum())
    st.warning(f"'고객 아님'으로 표시된 키워드에 지출된 비용: **{dl.won(not_customer_cost)}** (키워드 전체 비용의 {not_customer_cost / kw['비용'].sum() * 100:.1f}%)")

    st.subheader("검색어 리포트 — 무관 검색어로 새는 비용")
    st_df = data["search_terms"]
    waste = st_df.loc[st_df["무관 검색어"], "비용"].sum()
    total_st_cost = st_df["비용"].sum()
    fig_pie = px.pie(
        st_df.groupby("무관 검색어", as_index=False)["비용"].sum().replace({True: "무관", False: "관련"}),
        names="무관 검색어",
        values="비용",
        title=f"검색어 관련도별 비용 배분 (무관 비용 {dl.won(waste)} / 전체 {dl.won(total_st_cost)})",
        color_discrete_sequence=["#ef553b", "#636efa"],
    )
    c1, c2 = st.columns([1, 2])
    c1.plotly_chart(fig_pie, use_container_width=True)
    top_waste = st_df[st_df["무관 검색어"]].sort_values("비용", ascending=False).head(10)
    c2.dataframe(
        top_waste[["검색어", "일치 키워드", "광고그룹", "노출수", "클릭수", "비용"]].style.format({"비용": "₩{:,.0f}"}),
        use_container_width=True,
        hide_index=True,
    )
    with st.expander("검색어 전체 데이터 보기"):
        st.dataframe(st_df, use_container_width=True, hide_index=True)

    placements = data["placements"]
    if placements.empty:
        st.info("게재위치(디스플레이) 리포트 데이터가 없습니다. 검색 캠페인만 운영 중이라 해당 리포트가 비어 있는 것이 정상입니다.")

# ---------------------------------------------------------------- 기기 · 시간대
with tab_context:
    device_df = data["device_df"]
    hour_df = data["hour_df"]

    c1, c2 = st.columns(2)
    fig_dev = px.pie(device_df, names="기기", values="비용", title="기기별 비용 배분")
    c1.plotly_chart(fig_dev, use_container_width=True)
    st.dataframe(device_df, use_container_width=True, hide_index=True)

    fig_hour = px.bar(hour_df, x="시간대", y="클릭수", title="시간대별 클릭수")
    c2.plotly_chart(fig_hour, use_container_width=True)

    fig_hour_ctr = px.line(hour_df, x="시간대", y="CTR", markers=True, title="시간대별 CTR(%)")
    st.plotly_chart(fig_hour_ctr, use_container_width=True)

# ---------------------------------------------------------------- 진단 리포트
with tab_diagnosis:
    st.subheader("계정 진단 요약")
    meta_cols = st.columns(len(meta))
    for col, (k, v) in zip(meta_cols, meta.items()):
        col.metric(k, v)

    st.divider()
    severity_color = {"높음": "🔴", "보통": "🟡", "낮음": "🟢"}
    for _, row in data["issues"].iterrows():
        icon = severity_color.get(row["심각도"], "⚪")
        with st.expander(f"{icon} [{row['심각도']}] {row['문제']}", expanded=(row["심각도"] == "높음")):
            st.markdown(f"**설명**\n\n{row['설명']}")
            st.markdown(f"**근거**\n\n{row['근거']}")
            st.markdown(f"**조치**\n\n{row['조치']}")
