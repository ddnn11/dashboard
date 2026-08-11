"""
정적 GitHub Pages용 대시보드 빌더.

Streamlit 앱(app.py)은 파이썬 서버가 필요해 GitHub Pages(정적 호스팅)에서는 열리지
않는다. 이 스크립트는 같은 데이터를 바탕으로 순수 HTML+Plotly.js(CDN) 페이지를 만들어
`docs/index.html`에 저장한다. GitHub Pages를 "main 브랜치 /docs 폴더"로 설정하면 바로
접속 가능하다.

실행:
    venv\\Scripts\\python.exe build_static_site.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from src import data_loader as dl

# ---------------------------------------------------------------------------
# 팔레트 (dataviz 스킬의 검증된 기본 팔레트 — 값 그대로 사용, 재검증 불필요)
# ---------------------------------------------------------------------------
CAT = {
    "blue": "#2a78d6",
    "orange": "#eb6834",
    "aqua": "#1baf7a",
    "yellow": "#eda100",
}
STATUS = {
    "good": "#0ca30c",
    "warning": "#fab219",
    "serious": "#ec835a",
    "critical": "#d03b3b",
}
SEQ_BLUE = ["#cde2fb", "#86b6ef", "#3987e5", "#256abf", "#104281"]
INK = {"primary": "#0b0b0b", "secondary": "#52514e", "muted": "#898781", "grid": "#e1e0d9"}
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"

CHART_CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def _base_layout(title: str, height: int = 360) -> dict:
    return dict(
        title=dict(text=title, font=dict(size=15, color=INK["primary"], family=FONT), x=0.02, xanchor="left"),
        font=dict(family=FONT, color=INK["secondary"], size=12),
        paper_bgcolor="#fcfcfb",
        plot_bgcolor="#fcfcfb",
        margin=dict(l=48, r=24, t=48, b=40),
        height=height,
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
        xaxis=dict(showgrid=False, linecolor=INK["grid"], tickfont=dict(color=INK["muted"])),
        yaxis=dict(showgrid=True, gridcolor=INK["grid"], gridwidth=1, zeroline=False, tickfont=dict(color=INK["muted"])),
    )


def _to_div(fig: go.Figure, div_id: str) -> str:
    return fig.to_html(include_plotlyjs=False, full_html=False, div_id=div_id, config=CHART_CONFIG)


def build_daily_charts(daily: pd.DataFrame) -> dict[str, str]:
    learning = daily[daily["학습기간"]]

    clicks_fig = go.Figure()
    clicks_fig.add_scatter(
        x=daily["날짜"], y=daily["클릭수"], name="클릭수", mode="lines+markers",
        line=dict(color=CAT["blue"], width=2), marker=dict(size=6, line=dict(width=2, color="#fcfcfb")),
    )
    if not learning.empty:
        clicks_fig.add_scatter(
            x=learning["날짜"], y=learning["클릭수"], name="학습 기간", mode="markers",
            marker=dict(size=11, symbol="star", color=STATUS["warning"], line=dict(width=1, color="#fcfcfb")),
        )
    clicks_fig.update_layout(**_base_layout("일별 클릭수"))

    cost_fig = go.Figure()
    cost_fig.add_bar(x=daily["날짜"], y=daily["비용"], name="비용(₩)", marker=dict(color=CAT["blue"]))
    try:
        cost_fig.update_traces(marker_cornerradius=4)
    except Exception:
        pass
    cost_fig.update_layout(**_base_layout("일별 비용(₩)"))
    cost_fig.update_layout(showlegend=False)

    ctr_fig = go.Figure()
    ctr_fig.add_scatter(
        x=daily["날짜"], y=daily["CTR"], name="CTR(%)", mode="lines+markers",
        line=dict(color=CAT["orange"], width=2), marker=dict(size=6, line=dict(width=2, color="#fcfcfb")),
    )
    ctr_fig.update_layout(**_base_layout("일별 CTR(%)"))
    ctr_fig.update_layout(showlegend=False)

    dow_order = ["월", "화", "수", "목", "금", "토", "일"]
    by_dow = daily.groupby("요일", as_index=False)[["노출수", "클릭수", "비용"]].sum()
    by_dow["요일"] = pd.Categorical(by_dow["요일"], categories=dow_order, ordered=True)
    by_dow = by_dow.sort_values("요일")
    by_dow["CTR"] = (by_dow["클릭수"] / by_dow["노출수"] * 100).round(2)

    dow_fig = go.Figure()
    dow_fig.add_bar(
        x=by_dow["요일"], y=by_dow["비용"], marker=dict(color=CAT["blue"]),
        text=by_dow["CTR"].map(lambda v: f"{v:.2f}%"), textposition="outside",
        textfont=dict(color=INK["secondary"]),
    )
    try:
        dow_fig.update_traces(marker_cornerradius=4)
    except Exception:
        pass
    dow_fig.update_layout(**_base_layout("요일별 비용 (막대 위 숫자 = CTR)"))
    dow_fig.update_layout(showlegend=False)

    return {
        "daily_clicks": _to_div(clicks_fig, "chart-daily-clicks"),
        "daily_cost": _to_div(cost_fig, "chart-daily-cost"),
        "daily_ctr": _to_div(ctr_fig, "chart-daily-ctr"),
        "dow_cost": _to_div(dow_fig, "chart-dow-cost"),
    }


def build_ad_group_charts(ag: pd.DataFrame) -> dict[str, str]:
    fig = go.Figure()
    fig.add_bar(x=ag["광고그룹"], y=ag["노출수"], name="노출수", marker=dict(color=CAT["blue"]))
    fig.add_bar(x=ag["광고그룹"], y=ag["클릭수"], name="클릭수", marker=dict(color=CAT["orange"]))
    try:
        fig.update_traces(marker_cornerradius=4)
    except Exception:
        pass
    fig.update_layout(**_base_layout("광고그룹별 노출수 · 클릭수"))
    fig.update_layout(barmode="group")

    fig2 = go.Figure()
    fig2.add_bar(
        x=ag["광고그룹"], y=ag["비용"], marker=dict(
            color=ag["평균 품질평가점수"], colorscale=[[0, SEQ_BLUE[0]], [1, SEQ_BLUE[-1]]],
            colorbar=dict(title=dict(text="품질평가<br>점수", font=dict(size=10)), thickness=14),
        ),
    )
    try:
        fig2.update_traces(marker_cornerradius=4)
    except Exception:
        pass
    fig2.update_layout(**_base_layout("광고그룹별 비용 (색상=평균 품질평가점수)"))
    fig2.update_layout(showlegend=False)

    return {"ag_impr_clicks": _to_div(fig, "chart-ag-1"), "ag_cost_qs": _to_div(fig2, "chart-ag-2")}


def build_search_term_pie(search_terms: pd.DataFrame) -> str:
    grp = search_terms.groupby("무관 검색어", as_index=False)["비용"].sum()
    grp["label"] = grp["무관 검색어"].map({True: "무관 (낭비 지출)", False: "관련"})
    colors = grp["무관 검색어"].map({True: STATUS["critical"], False: CAT["blue"]})
    fig = go.Figure(
        go.Pie(
            labels=grp["label"], values=grp["비용"], hole=0.55,
            marker=dict(colors=colors, line=dict(color="#fcfcfb", width=2)),
            textinfo="label+percent", textfont=dict(size=12, color=INK["primary"]),
        )
    )
    waste = grp.loc[grp["무관 검색어"], "비용"].sum()
    total = grp["비용"].sum()
    fig.update_layout(**_base_layout(f"검색어 관련도별 비용 배분 (무관 {dl.won(waste)} / 전체 {dl.won(total)})"))
    return _to_div(fig, "chart-search-term-pie")


def build_device_pie(device_df: pd.DataFrame) -> str:
    colors = [CAT["blue"], CAT["orange"], CAT["aqua"]][: len(device_df)]
    fig = go.Figure(
        go.Pie(
            labels=device_df["기기"], values=device_df["비용"], hole=0.55,
            marker=dict(colors=colors, line=dict(color="#fcfcfb", width=2)),
            textinfo="label+percent", textfont=dict(size=12, color=INK["primary"]),
        )
    )
    fig.update_layout(**_base_layout("기기별 비용 배분"))
    return _to_div(fig, "chart-device-pie")


def build_hour_charts(hour_df: pd.DataFrame) -> dict[str, str]:
    clicks_fig = go.Figure()
    clicks_fig.add_bar(x=hour_df["시간대"], y=hour_df["클릭수"], marker=dict(color=CAT["blue"]))
    try:
        clicks_fig.update_traces(marker_cornerradius=4)
    except Exception:
        pass
    clicks_fig.update_layout(**_base_layout("시간대별 클릭수"))
    clicks_fig.update_layout(showlegend=False)

    ctr_fig = go.Figure()
    ctr_fig.add_scatter(
        x=hour_df["시간대"], y=hour_df["CTR"], mode="lines+markers",
        line=dict(color=CAT["orange"], width=2), marker=dict(size=6, line=dict(width=2, color="#fcfcfb")),
    )
    ctr_fig.update_layout(**_base_layout("시간대별 CTR(%)"))
    ctr_fig.update_layout(showlegend=False)

    return {"hour_clicks": _to_div(clicks_fig, "chart-hour-clicks"), "hour_ctr": _to_div(ctr_fig, "chart-hour-ctr")}


def keywords_table_html(kw: pd.DataFrame) -> str:
    rows = []
    for _, r in kw.iterrows():
        flag = (
            f'<span class="badge badge-critical">🚫 고객 아님</span>' if r["고객 아님"] else '<span class="muted">-</span>'
        )
        row_cls = "row-flag" if r["고객 아님"] else ""
        rows.append(
            f"<tr class='{row_cls}'>"
            f"<td>{r['키워드']}</td><td>{r['광고그룹']}</td><td>{r['검색유형']}</td>"
            f"<td class='num'>{r['품질평가점수']}</td><td class='num'>{r['노출수']:,}</td>"
            f"<td class='num'>{r['클릭수']:,}</td><td class='num'>{dl.pct(r['CTR'])}</td>"
            f"<td class='num'>{dl.won(r['평균 CPC'])}</td><td class='num'>{dl.won(r['비용'])}</td><td>{flag}</td>"
            f"</tr>"
        )
    not_customer_cost = int(kw.loc[kw["고객 아님"], "비용"].sum())
    pct_of_total = not_customer_cost / kw["비용"].sum() * 100
    table = (
        "<table class='data-table'><thead><tr>"
        "<th>키워드</th><th>광고그룹</th><th>검색유형</th><th class='num'>품질평가점수</th>"
        "<th class='num'>노출수</th><th class='num'>클릭수</th><th class='num'>CTR</th>"
        "<th class='num'>평균 CPC</th><th class='num'>비용</th><th>플래그</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )
    banner = (
        f"<div class='callout callout-critical'>"
        f"<span class='callout-icon'>🚫</span>"
        f"<span>'고객 아님'으로 표시된 키워드에 지출된 비용: <strong>{dl.won(not_customer_cost)}</strong>"
        f" (키워드 전체 비용의 {pct_of_total:.1f}%)</span></div>"
    )
    return banner + table


def top_waste_table_html(search_terms: pd.DataFrame) -> str:
    top = search_terms[search_terms["무관 검색어"]].sort_values("비용", ascending=False).head(10)
    rows = "".join(
        f"<tr><td>{r['검색어']}</td><td>{r['일치 키워드']}</td><td>{r['광고그룹']}</td>"
        f"<td class='num'>{r['노출수']:,}</td><td class='num'>{r['클릭수']:,}</td>"
        f"<td class='num'>{dl.won(r['비용'])}</td></tr>"
        for _, r in top.iterrows()
    )
    return (
        "<table class='data-table'><thead><tr><th>검색어</th><th>일치 키워드</th><th>광고그룹</th>"
        "<th class='num'>노출수</th><th class='num'>클릭수</th><th class='num'>비용</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def diagnosis_html(meta: dict, issues: pd.DataFrame) -> str:
    meta_html = "".join(f"<div class='meta-item'><span class='meta-k'>{k}</span><span class='meta-v'>{v}</span></div>" for k, v in meta.items())
    sev_status = {"높음": ("critical", "🔴"), "보통": ("warning", "🟡"), "낮음": ("good", "🟢")}
    cards = []
    for _, row in issues.iterrows():
        status, icon = sev_status.get(row["심각도"], ("warning", "⚪"))
        cards.append(
            f"<details class='issue-card issue-{status}' {'open' if status == 'critical' else ''}>"
            f"<summary><span class='issue-icon'>{icon}</span><span class='badge badge-{status}'>{row['심각도']}</span>"
            f"<span class='issue-title'>{row['문제']}</span></summary>"
            f"<div class='issue-body'>"
            f"<p><strong>설명</strong><br>{row['설명']}</p>"
            f"<p><strong>근거</strong><br>{row['근거']}</p>"
            f"<p><strong>조치</strong><br>{row['조치']}</p>"
            f"</div></details>"
        )
    return f"<div class='meta-grid'>{meta_html}</div><div class='issue-list'>{''.join(cards)}</div>"


def main() -> None:
    daily, daily_total = dl.load_campaign_daily()
    ag = dl.load_ad_groups()
    kw = dl.load_keywords()
    search_terms = dl.load_search_terms()
    device_df, hour_df = dl.load_device_hour()
    placements = dl.load_placements()
    meta, issues = dl.load_diagnosis()

    imps, clicks, cost = int(daily["노출수"].sum()), int(daily["클릭수"].sum()), int(daily["비용"].sum())
    conv = float(daily["구독 신청"].sum())
    ctr = clicks / imps * 100 if imps else 0.0
    cpc = cost / clicks if clicks else 0.0

    daily_charts = build_daily_charts(daily)
    ag_charts = build_ad_group_charts(ag)
    search_pie = build_search_term_pie(search_terms)
    device_pie = build_device_pie(device_df)
    hour_charts = build_hour_charts(hour_df)
    kw_table = keywords_table_html(kw)
    waste_table = top_waste_table_html(search_terms)
    diagnosis_section = diagnosis_html(meta, issues)

    placements_note = ""
    if placements.empty:
        placements_note = (
            "<p class='note'>게재위치(디스플레이) 리포트 데이터가 없습니다. "
            "검색 캠페인만 운영 중이라 해당 리포트가 비어 있는 것이 정상입니다.</p>"
        )

    conv_banner = ""
    if conv == 0:
        conv_banner = (
            "<div class='callout callout-critical'><span class='callout-icon'>⚠️</span>"
            f"<span>선택 기간 동안 <strong>구독 신청 전환이 0건</strong>입니다. 총 {dl.won(cost)}을 지출했지만 "
            "전환당비용(CPA)을 계산할 수 없습니다. 아래 '진단 리포트' 섹션에서 원인과 조치를 확인하세요.</span></div>"
        )

    html = TEMPLATE.format(
        period=meta.get("기간", "-"),
        company=meta.get("업체", "-"),
        industry=meta.get("업종", "-"),
        campaign=meta.get("캠페인", "-"),
        goal=meta.get("목표", "-"),
        strategy=meta.get("입찰 전략", "-"),
        imps=f"{imps:,}", clicks=f"{clicks:,}", ctr=dl.pct(ctr), cpc=dl.won(cpc), cost=dl.won(cost), conv=f"{conv:,.0f}",
        conv_banner=conv_banner,
        daily_clicks=daily_charts["daily_clicks"], daily_cost=daily_charts["daily_cost"],
        daily_ctr=daily_charts["daily_ctr"], dow_cost=daily_charts["dow_cost"],
        ag_impr_clicks=ag_charts["ag_impr_clicks"], ag_cost_qs=ag_charts["ag_cost_qs"],
        kw_table=kw_table, search_pie=search_pie, waste_table=waste_table,
        placements_note=placements_note,
        device_pie=device_pie, hour_clicks=hour_charts["hour_clicks"], hour_ctr=hour_charts["hour_ctr"],
        diagnosis_section=diagnosis_section,
    )

    out_dir = Path(__file__).resolve().parent / "docs"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    print(f"Wrote {out_dir / 'index.html'} ({len(html):,} chars)")


TEMPLATE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>☕ 원두 검색광고 대시보드</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  :root {{
    color-scheme: light;
    --page: #f9f9f7; --surface: #fcfcfb; --primary: #0b0b0b; --secondary: #52514e;
    --muted: #898781; --grid: #e1e0d9; --border: rgba(11,11,11,0.10);
    --good: #0ca30c; --warning: #fab219; --serious: #ec835a; --critical: #d03b3b;
    --blue: #2a78d6;
  }}
  @media (prefers-color-scheme: dark) {{
    :root:where(:not([data-theme="light"])) {{
      color-scheme: dark;
      --page: #0d0d0d; --surface: #1a1a19; --primary: #ffffff; --secondary: #c3c2b7;
      --muted: #898781; --grid: #2c2c2a; --border: rgba(255,255,255,0.10);
      --good: #0ca30c; --warning: #fab219; --serious: #ec835a; --critical: #e66767;
      --blue: #3987e5;
    }}
  }}
  :root[data-theme="dark"] {{
    color-scheme: dark;
    --page: #0d0d0d; --surface: #1a1a19; --primary: #ffffff; --secondary: #c3c2b7;
    --muted: #898781; --grid: #2c2c2a; --border: rgba(255,255,255,0.10);
    --good: #0ca30c; --warning: #fab219; --serious: #ec835a; --critical: #e66767;
    --blue: #3987e5;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--page); color: var(--primary);
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; padding: 24px 20px 64px; }}
  header.hero {{ padding: 8px 0 20px; border-bottom: 1px solid var(--border); margin-bottom: 20px; }}
  header.hero h1 {{ margin: 0 0 6px; font-size: 26px; }}
  header.hero p {{ margin: 0; color: var(--secondary); font-size: 14px; }}

  .kpi-row {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 16px; }}
  @media (max-width: 900px) {{ .kpi-row {{ grid-template-columns: repeat(3, 1fr); }} }}
  @media (max-width: 520px) {{ .kpi-row {{ grid-template-columns: repeat(2, 1fr); }} }}
  .kpi-tile {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    padding: 14px 14px 12px;
  }}
  .kpi-tile .label {{ font-size: 12px; color: var(--secondary); margin-bottom: 6px; }}
  .kpi-tile .value {{ font-size: 22px; font-weight: 600; }}

  .callout {{
    display: flex; gap: 10px; align-items: flex-start; padding: 12px 14px; border-radius: 8px;
    font-size: 13.5px; margin: 10px 0 16px; border: 1px solid var(--border);
  }}
  .callout-critical {{ background: color-mix(in srgb, var(--critical) 12%, var(--surface)); }}
  .callout-icon {{ font-size: 16px; line-height: 1.2; }}

  section {{ margin-top: 36px; }}
  section > h2 {{ font-size: 18px; margin: 0 0 12px; padding-top: 8px; }}
  h3.sub {{ font-size: 14px; color: var(--secondary); margin: 20px 0 10px; font-weight: 600; }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; }}
  @media (max-width: 900px) {{ .grid-2, .grid-3 {{ grid-template-columns: 1fr; }} }}
  .chart-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 6px; }}

  table.data-table {{ width: 100%; border-collapse: collapse; font-size: 13px; background: var(--surface);
    border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }}
  table.data-table th, table.data-table td {{ padding: 8px 10px; border-bottom: 1px solid var(--grid); text-align: left; }}
  table.data-table th {{ color: var(--secondary); font-weight: 600; font-size: 12px; }}
  table.data-table td.num, table.data-table th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  table.data-table tr.row-flag {{ background: color-mix(in srgb, var(--critical) 8%, var(--surface)); }}
  .table-wrap {{ overflow-x: auto; }}

  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; color: #fff; }}
  .badge-critical {{ background: var(--critical); }}
  .badge-warning {{ background: var(--warning); color: #3a2a00; }}
  .badge-good {{ background: var(--good); }}
  .muted {{ color: var(--muted); }}

  .meta-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 18px; }}
  @media (max-width: 900px) {{ .meta-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
  .meta-item {{ background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }}
  .meta-k {{ display: block; font-size: 11px; color: var(--secondary); margin-bottom: 2px; }}
  .meta-v {{ display: block; font-size: 14px; font-weight: 600; }}

  .issue-list {{ display: flex; flex-direction: column; gap: 10px; }}
  details.issue-card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 4px 4px; }}
  details.issue-card summary {{ cursor: pointer; padding: 10px 12px; display: flex; gap: 10px; align-items: center; list-style: none; }}
  details.issue-card summary::-webkit-details-marker {{ display: none; }}
  .issue-title {{ font-weight: 600; font-size: 14px; }}
  .issue-body {{ padding: 4px 16px 14px 40px; font-size: 13.5px; color: var(--secondary); line-height: 1.55; }}
  .issue-body p {{ margin: 0 0 10px; }}
  .issue-critical {{ border-left: 3px solid var(--critical); }}
  .issue-warning {{ border-left: 3px solid var(--warning); }}
  .issue-good {{ border-left: 3px solid var(--good); }}

  .note {{ color: var(--secondary); font-size: 13px; background: var(--surface); border: 1px solid var(--border);
    border-radius: 8px; padding: 10px 12px; }}
  footer {{ margin-top: 48px; color: var(--muted); font-size: 12px; text-align: center; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <h1>☕ 원두 검색광고 대시보드</h1>
    <p>{company} · {industry} · {campaign} · 목표: {goal} · 입찰 전략: {strategy} · 기간: {period}</p>
  </header>

  <div class="kpi-row">
    <div class="kpi-tile"><div class="label">노출수</div><div class="value">{imps}</div></div>
    <div class="kpi-tile"><div class="label">클릭수</div><div class="value">{clicks}</div></div>
    <div class="kpi-tile"><div class="label">CTR</div><div class="value">{ctr}</div></div>
    <div class="kpi-tile"><div class="label">평균 CPC</div><div class="value">{cpc}</div></div>
    <div class="kpi-tile"><div class="label">비용</div><div class="value">{cost}</div></div>
    <div class="kpi-tile"><div class="label">구독 신청(전환)</div><div class="value">{conv}</div></div>
  </div>
  {conv_banner}

  <section id="trend">
    <h2>📈 일별 추이</h2>
    <div class="grid-2">
      <div class="chart-card">{daily_clicks}</div>
      <div class="chart-card">{daily_cost}</div>
    </div>
    <div class="grid-2" style="margin-top:16px;">
      <div class="chart-card">{daily_ctr}</div>
      <div class="chart-card">{dow_cost}</div>
    </div>
  </section>

  <section id="targeting">
    <h2>🎯 타겟팅 성과 (광고그룹 · 키워드 · 검색어)</h2>
    <h3 class="sub">광고그룹별 성과</h3>
    <div class="grid-2">
      <div class="chart-card">{ag_impr_clicks}</div>
      <div class="chart-card">{ag_cost_qs}</div>
    </div>

    <h3 class="sub">키워드별 성과</h3>
    <div class="table-wrap">{kw_table}</div>

    <h3 class="sub">검색어 리포트 — 무관 검색어로 새는 비용</h3>
    <div class="grid-2">
      <div class="chart-card">{search_pie}</div>
      <div class="table-wrap">{waste_table}</div>
    </div>
    {placements_note}
  </section>

  <section id="context">
    <h2>📱 기기 · 시간대</h2>
    <div class="grid-3">
      <div class="chart-card">{device_pie}</div>
      <div class="chart-card">{hour_clicks}</div>
      <div class="chart-card">{hour_ctr}</div>
    </div>
  </section>

  <section id="diagnosis">
    <h2>🩺 진단 리포트</h2>
    {diagnosis_section}
  </section>

  <footer>원두 검색광고 대시보드 · 정적 스냅샷 · Streamlit 원본 소스는 저장소의 app.py 참고</footer>
</div>
<script>
  (function () {{
    function applyTheme(dark) {{
      var bg = dark ? '#1a1a19' : '#fcfcfb';
      var font = dark ? '#c3c2b7' : '#52514e';
      var titleFont = dark ? '#ffffff' : '#0b0b0b';
      var grid = dark ? '#2c2c2a' : '#e1e0d9';
      document.querySelectorAll('.js-plotly-plot').forEach(function (gd) {{
        try {{
          Plotly.relayout(gd, {{
            paper_bgcolor: bg, plot_bgcolor: bg,
            'font.color': font, 'title.font.color': titleFont,
            'xaxis.gridcolor': grid, 'yaxis.gridcolor': grid,
            'xaxis.linecolor': grid, 'yaxis.linecolor': grid,
          }});
        }} catch (e) {{}}
      }});
    }}
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    window.addEventListener('load', function () {{ applyTheme(mq.matches); }});
    mq.addEventListener('change', function (e) {{ applyTheme(e.matches); }});
  }})();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
