"""Executive Sales & Revenue Analytics Dashboard.

Інтерактивний Streamlit-дашборд для портфоліо: продажі вигаданої IT/SaaS-компанії
за 2026 рік (з 2025 роком як базою для порівняння YoY).
Усі дані синтетичні й генеруються всередині цього файлу з фіксованим seed.

Запуск:  streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Налаштування та палітра (синьо-зелена гама)
# ---------------------------------------------------------------------------
SEED = 42
CURRENT_YEAR = 2026
PRIOR_YEAR = 2025

REGIONS = ["North America", "Europe", "UK", "Asia-Pacific"]
PRODUCTS = [
    "SaaS Subscriptions",
    "Enterprise Licenses",
    "Consulting Services",
    "Cloud Add-ons",
]

NAVY = "#0B3C5D"
BLUE = "#1F6FB2"
TEAL = "#0E9F8E"
MUTED = "#9AA9B8"
INK = "#1E2A38"
INK_MUTED = "#5B6B7B"
GRID = "#E9EEF3"

# Колір закріплений за регіоном (не залежить від фільтрів)
REGION_COLORS = {
    "North America": "#0B3C5D",
    "Europe": "#2E86C1",
    "UK": "#0E9F8E",
    "Asia-Pacific": "#7FD3C4",
}

st.set_page_config(
    page_title="Executive Sales & Revenue Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Генерація даних
# ---------------------------------------------------------------------------
@st.cache_data
def generate_sales_data(seed: int = SEED) -> pd.DataFrame:
    """Згенерувати реалістичні місячні дані продажів SaaS-компанії.

    Один рядок = місяць × регіон × категорія продукту. Модель враховує:
    частку регіону, типовий розмір угоди й маржу продукту, сезонність
    (сильний кінець кварталу та Q4), зростання бізнесу рік до року.

    Returns:
        DataFrame з колонками Date, Year, Month, Quarter, Region,
        Product Category, Deals, Revenue, Costs, Net Profit.
    """
    rng = np.random.default_rng(seed)

    region_share = {"North America": 0.42, "Europe": 0.25, "UK": 0.12, "Asia-Pacific": 0.21}
    # Невелика регіональна поправка до маржі (у п.п.)
    region_margin_adj = {"North America": 0.02, "Europe": -0.01, "UK": 0.00, "Asia-Pacific": -0.03}
    # (угод на місяць по всій компанії, середній чек $, базова чиста маржа)
    product_profile = {
        "SaaS Subscriptions": (210, 16_500, 0.36),
        "Enterprise Licenses": (22, 92_000, 0.44),
        "Consulting Services": (48, 31_000, 0.17),
        "Cloud Add-ons": (340, 5_200, 0.29),
    }
    # Сезонність: кінець кварталу та грудень сильніші, серпень слабший
    seasonality = np.array([0.86, 0.90, 1.04, 0.93, 0.96, 1.07, 0.92, 0.88, 1.06, 0.99, 1.08, 1.24])
    yearly_growth = {PRIOR_YEAR: 1.00, CURRENT_YEAR: 1.19}

    rows = []
    for year, growth in yearly_growth.items():
        for m in range(1, 13):
            # Плавний тренд усередині року (+~0.8% на місяць)
            trend = growth * (1 + 0.008 * (m - 1))
            for region in REGIONS:
                for product in PRODUCTS:
                    base_deals, avg_deal, base_margin = product_profile[product]
                    lam = base_deals * region_share[region] * seasonality[m - 1] * trend
                    deals = max(1, int(rng.poisson(lam)))
                    # Середній чек трохи росте й коливається
                    deal_size = avg_deal * (1 + 0.04 * (year - PRIOR_YEAR)) * rng.lognormal(0, 0.10)
                    revenue = deals * deal_size
                    margin = base_margin + region_margin_adj[region] + 0.015 * (year - PRIOR_YEAR)
                    margin += rng.normal(0, 0.03)
                    margin = float(np.clip(margin, 0.05, 0.65))
                    net_profit = revenue * margin
                    rows.append(
                        {
                            "Date": pd.Timestamp(year=year, month=m, day=1),
                            "Year": year,
                            "Month": pd.Timestamp(year=year, month=m, day=1).strftime("%b"),
                            "Quarter": f"Q{(m - 1) // 3 + 1}",
                            "Region": region,
                            "Product Category": product,
                            "Deals": deals,
                            "Revenue": round(revenue, 2),
                            "Costs": round(revenue - net_profit, 2),
                            "Net Profit": round(net_profit, 2),
                        }
                    )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Розрахунки
# ---------------------------------------------------------------------------
def summarize(df: pd.DataFrame) -> dict[str, float]:
    """Порахувати ключові KPI для набору рядків."""
    revenue = df["Revenue"].sum()
    profit = df["Net Profit"].sum()
    deals = df["Deals"].sum()
    return {
        "revenue": revenue,
        "profit": profit,
        "margin": profit / revenue * 100 if revenue else 0.0,
        "avg_deal": revenue / deals if deals else 0.0,
        "deals": deals,
    }


def pct_change(current: float, previous: float) -> float | None:
    """Відсоткова зміна; None, якщо базове значення нульове."""
    return (current / previous - 1) * 100 if previous else None


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    """Агрегувати дані по місяцях і додати маржу."""
    out = (
        df.groupby(["Date", "Month"], as_index=False)[["Revenue", "Costs", "Net Profit", "Deals"]]
        .sum()
        .sort_values("Date")
    )
    out["Margin %"] = out["Net Profit"] / out["Revenue"] * 100
    return out


def money(value: float) -> str:
    """Компактний формат грошей: $1.2M, $850K."""
    if abs(value) >= 1e6:
        return f"${value / 1e6:,.2f}M"
    if abs(value) >= 1e3:
        return f"${value / 1e3:,.1f}K"
    return f"${value:,.0f}"


def base_layout(fig: go.Figure, height: int = 420) -> go.Figure:
    """Єдиний мінімалістичний стиль для всіх графіків."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        font=dict(family="Inter, Segoe UI, sans-serif", size=13, color=INK),
        hoverlabel=dict(bgcolor="white", font_size=13, bordercolor=GRID),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=INK_MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont=dict(color=INK_MUTED))
    return fig


# ---------------------------------------------------------------------------
# Графіки
# ---------------------------------------------------------------------------
def revenue_profit_chart(m: pd.DataFrame) -> go.Figure:
    """Комбінований графік: стовпчики виручки + лінія чистого прибутку (одна вісь, $)."""
    fig = go.Figure()
    fig.add_bar(
        x=m["Month"], y=m["Revenue"], name="Revenue",
        marker=dict(color=BLUE, cornerradius=4), opacity=0.9,
        customdata=m["Deals"],
        hovertemplate="<b>%{x} 2026</b><br>Revenue: $%{y:,.0f}<br>Deals: %{customdata:,}<extra></extra>",
    )
    fig.add_scatter(
        x=m["Month"], y=m["Net Profit"], name="Net Profit", mode="lines+markers",
        line=dict(color=TEAL, width=3), marker=dict(size=9, color=TEAL, line=dict(color="white", width=2)),
        customdata=m["Margin %"],
        hovertemplate="<b>%{x} 2026</b><br>Net Profit: $%{y:,.0f}<br>Margin: %{customdata:.1f}%<extra></extra>",
    )
    base_layout(fig)
    fig.update_layout(bargap=0.35, hovermode="x unified")
    fig.update_yaxes(tickprefix="$", tickformat="~s", title=dict(text="USD", font=dict(color=INK_MUTED)))
    return fig


def margin_vs_target_chart(m: pd.DataFrame, target: float) -> go.Figure:
    """Місячна маржа відносно цільової (пунктирна лінія)."""
    colors = [TEAL if v >= target else MUTED for v in m["Margin %"]]
    fig = go.Figure()
    fig.add_scatter(
        x=m["Month"], y=m["Margin %"], mode="lines+markers", name="Profit Margin",
        line=dict(color=NAVY, width=2), marker=dict(size=10, color=colors, line=dict(color="white", width=2)),
        hovertemplate="<b>%{x}</b><br>Margin: %{y:.1f}%<extra></extra>",
    )
    fig.add_hline(
        y=target, line=dict(color=TEAL, width=2, dash="dash"),
        annotation_text=f"Target {target:.0f}%", annotation_position="top left",
        annotation_font=dict(color=TEAL),
    )
    base_layout(fig, height=300)
    lo = min(m["Margin %"].min(), target) - 3
    hi = max(m["Margin %"].max(), target) + 3
    fig.update_yaxes(ticksuffix="%", range=[lo, hi])
    fig.update_layout(showlegend=False)
    return fig


def product_bar_chart(df: pd.DataFrame, target: float) -> go.Figure:
    """Горизонтальна гістограма виручки по продуктах; колір показує, чи досягнуто цільову маржу."""
    p = df.groupby("Product Category", as_index=False)[["Revenue", "Net Profit", "Deals"]].sum()
    p["Margin %"] = p["Net Profit"] / p["Revenue"] * 100
    p = p.sort_values("Revenue")
    meets = p["Margin %"] >= target
    fig = go.Figure()
    for flag, label, color in [(True, "Meets target margin", TEAL), (False, "Below target margin", MUTED)]:
        part = p[meets == flag]
        if part.empty:
            continue
        fig.add_bar(
            y=part["Product Category"], x=part["Revenue"], orientation="h", name=label,
            marker=dict(color=color, cornerradius=4),
            text=[f"<b>{money(r)}</b>  ·  {mg:.1f}%" for r, mg in zip(part["Revenue"], part["Margin %"])],
            cliponaxis=False,
            textposition="outside", textfont=dict(color=INK),
            customdata=np.stack([part["Net Profit"], part["Margin %"], part["Deals"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b><br>Revenue: $%{x:,.0f}<br>Net Profit: $%{customdata[0]:,.0f}"
                "<br>Margin: %{customdata[1]:.1f}%<br>Deals: %{customdata[2]:,.0f}<extra></extra>"
            ),
        )
    base_layout(fig, height=400)
    fig.update_layout(bargap=0.4, barmode="overlay")
    fig.update_yaxes(categoryorder="array", categoryarray=list(p["Product Category"]), gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(tickprefix="$", tickformat="~s", showgrid=True, gridcolor=GRID, range=[0, p["Revenue"].max() * 1.5])
    fig.update_layout(margin=dict(l=10, r=40, t=30, b=10))
    return fig


def region_donut_chart(df: pd.DataFrame) -> go.Figure:
    """Кільцева діаграма часток виручки по регіонах із загальною сумою в центрі."""
    r = df.groupby("Region", as_index=False)["Revenue"].sum()
    r["order"] = r["Region"].map({k: i for i, k in enumerate(REGIONS)})
    r = r.sort_values("order")
    fig = go.Figure(
        go.Pie(
            labels=r["Region"], values=r["Revenue"], hole=0.62, sort=False, direction="clockwise",
            marker=dict(colors=[REGION_COLORS[x] for x in r["Region"]], line=dict(color="white", width=3)),
            textinfo="label+percent", textposition="outside", textfont=dict(color=INK, size=13),
            hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.0f}<br>Share: %{percent}<extra></extra>",
        )
    )
    base_layout(fig, height=400)
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="center", x=0.5),
        margin=dict(l=40, r=40, t=50, b=30),
        annotations=[
            dict(text=f"<b>{money(r['Revenue'].sum())}</b><br><span style='font-size:12px;color:{INK_MUTED}'>Total Revenue</span>",
                 x=0.5, y=0.5, showarrow=False, font=dict(size=22, color=INK))
        ],
    )
    return fig


# ---------------------------------------------------------------------------
# Стилі сторінки
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    .block-container {{padding-top: 2rem; padding-bottom: 2rem; max-width: 1400px;}}
    h1 {{color: {NAVY}; font-weight: 700; letter-spacing: -0.5px;}}
    .subtitle {{color: {INK_MUTED}; font-size: 1.02rem; margin-top: -0.6rem; margin-bottom: 1.2rem;}}
    [data-testid="stMetric"] {{background: #FFFFFF; border-radius: 12px; padding: 14px 18px;
        box-shadow: 0 1px 3px rgba(11,60,93,0.06);}}
    [data-testid="stMetricLabel"] p {{color: {INK_MUTED}; font-weight: 600; text-transform: uppercase;
        letter-spacing: 0.4px; font-size: 0.78rem;}}
    [data-testid="stMetricValue"] {{color: {NAVY}; font-weight: 700;}}
    [data-testid="stSidebar"] {{background: #F4F8FB;}}
    .stTabs [data-baseweb="tab"] {{font-weight: 600;}}
    .insight {{background: #F1F8F7; border-left: 4px solid {TEAL}; padding: 10px 14px;
        border-radius: 6px; color: {INK}; margin: 4px 0 10px 0;}}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Бічна панель: фільтри
# ---------------------------------------------------------------------------
data = generate_sales_data()

with st.sidebar:
    st.markdown("## Filters")
    sel_regions = st.multiselect("Region", REGIONS, default=REGIONS, placeholder="Select regions")
    sel_products = st.multiselect("Product Category", PRODUCTS, default=PRODUCTS, placeholder="Select categories")
    target_margin = st.slider(
        "Target Profit Margin (%)", min_value=10, max_value=50, value=30, step=1,
        help="Benchmark used to highlight months and products that meet the profitability goal.",
    )
    st.divider()
    st.caption(
        f"Reporting period: Jan – Dec {CURRENT_YEAR}  \n"
        f"Growth rates compare against the same filters in {PRIOR_YEAR}.  \n"
        "Data: synthetic demo dataset."
    )

if not sel_regions or not sel_products:
    st.warning("Please select at least one region and one product category in the sidebar.")
    st.stop()

mask = data["Region"].isin(sel_regions) & data["Product Category"].isin(sel_products)
cur = data[mask & (data["Year"] == CURRENT_YEAR)]
prev = data[mask & (data["Year"] == PRIOR_YEAR)]
k_cur, k_prev = summarize(cur), summarize(prev)
m_cur = monthly(cur)

# ---------------------------------------------------------------------------
# Заголовок і KPI
# ---------------------------------------------------------------------------
st.title("Executive Sales & Revenue Analytics")
st.markdown(
    f"<div class='subtitle'>FY {CURRENT_YEAR} performance overview · "
    f"{len(sel_regions)} of {len(REGIONS)} regions · {len(sel_products)} of {len(PRODUCTS)} product categories</div>",
    unsafe_allow_html=True,
)


def fmt_delta(value: float | None, unit: str = "%") -> str | None:
    """Підпис дельти для KPI-картки."""
    if value is None:
        return None
    return f"{value:+.1f}{unit} YoY"


c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Total Revenue", money(k_cur["revenue"]), fmt_delta(pct_change(k_cur["revenue"], k_prev["revenue"])),
    border=True, chart_data=m_cur["Revenue"].round(0).tolist(), chart_type="area",
    help=f"Total booked revenue, FY {CURRENT_YEAR}.",
)
c2.metric(
    "Net Profit", money(k_cur["profit"]), fmt_delta(pct_change(k_cur["profit"], k_prev["profit"])),
    border=True, chart_data=m_cur["Net Profit"].round(0).tolist(), chart_type="area",
    help="Revenue minus all costs (COGS and allocated operating expenses).",
)
c3.metric(
    "Profit Margin", f"{k_cur['margin']:.1f}%", fmt_delta(k_cur["margin"] - k_prev["margin"], " pp"),
    border=True, chart_data=m_cur["Margin %"].round(2).tolist(), chart_type="line",
    help="Net Profit ÷ Revenue. Change is shown in percentage points.",
)
c4.metric(
    "Avg. Deal Size", money(k_cur["avg_deal"]), fmt_delta(pct_change(k_cur["avg_deal"], k_prev["avg_deal"])),
    border=True, chart_data=(m_cur["Revenue"] / m_cur["Deals"]).round(0).tolist(), chart_type="bar",
    help=f"Revenue ÷ number of closed deals ({k_cur['deals']:,} deals in FY {CURRENT_YEAR}).",
)

gap = k_cur["margin"] - target_margin
months_on_target = int((m_cur["Margin %"] >= target_margin).sum())
status = "above" if gap >= 0 else "below"
st.markdown(
    f"<div class='insight'><b>Margin vs. target:</b> {k_cur['margin']:.1f}% is "
    f"<b>{abs(gap):.1f} pp {status}</b> the {target_margin}% target · "
    f"{months_on_target} of 12 months on target.</div>",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Вкладки
# ---------------------------------------------------------------------------
tab1, tab2, tab3 = st.tabs(["📈  Revenue & Profit Trends", "🌍  Regional & Product Breakdown", "📋  Data & Export"])
PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

with tab1:
    st.subheader("Monthly Revenue and Net Profit")
    st.plotly_chart(revenue_profit_chart(m_cur), theme=None, config=PLOT_CONFIG)

    best = m_cur.loc[m_cur["Revenue"].idxmax()]
    q = cur.groupby("Quarter")[["Revenue"]].sum()["Revenue"]
    left, right = st.columns([2, 1])
    with left:
        st.subheader("Profit Margin vs. Target")
        st.plotly_chart(margin_vs_target_chart(m_cur, target_margin), theme=None, config=PLOT_CONFIG)
    with right:
        st.subheader("Highlights")
        st.markdown(
            f"- **Peak month:** {best['Month']} — {money(best['Revenue'])} revenue\n"
            f"- **Strongest quarter:** {q.idxmax()} — {money(q.max())}\n"
            f"- **H2 vs. H1 revenue:** {pct_change(q[['Q3', 'Q4']].sum(), q[['Q1', 'Q2']].sum()):+.1f}%\n"
            f"- **Deals closed:** {k_cur['deals']:,} "
            f"({fmt_delta(pct_change(k_cur['deals'], k_prev['deals']))})"
        )

with tab2:
    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Revenue by Product Category")
        st.plotly_chart(product_bar_chart(cur, target_margin), theme=None, config=PLOT_CONFIG)
    with right:
        st.subheader("Revenue Share by Region")
        st.plotly_chart(region_donut_chart(cur), theme=None, config=PLOT_CONFIG)

    st.subheader("Region × Product Summary")
    pivot = cur.pivot_table(index="Region", columns="Product Category", values="Revenue", aggfunc="sum")
    pivot = pivot.reindex(index=[r for r in REGIONS if r in pivot.index], columns=[p for p in PRODUCTS if p in pivot.columns])
    pivot["Total"] = pivot.sum(axis=1)
    # Явний формат $1,234,567 — незалежно від мовних налаштувань браузера
    st.dataframe(pivot.style.format("${:,.0f}"))

with tab3:
    table = cur.copy()
    table["Profit Margin %"] = (table["Net Profit"] / table["Revenue"] * 100).round(2)
    table["Avg. Deal Size"] = (table["Revenue"] / table["Deals"]).round(2)
    table["Meets Target"] = np.where(table["Profit Margin %"] >= target_margin, "Yes", "No")
    table["Date"] = table["Date"].dt.strftime("%Y-%m")
    table = table.rename(columns={"Date": "Period"})[
        ["Period", "Quarter", "Region", "Product Category", "Deals", "Revenue", "Costs",
         "Net Profit", "Profit Margin %", "Avg. Deal Size", "Meets Target"]
    ]

    top, btn = st.columns([3, 1], vertical_alignment="bottom")
    with top:
        st.subheader("Filtered Sales Data")
        st.caption(f"{len(table):,} rows · monthly figures by region and product category, FY {CURRENT_YEAR}")
    with btn:
        st.download_button(
            "⬇  Download CSV report", data=table.to_csv(index=False).encode("utf-8"),
            file_name=f"sales_report_FY{CURRENT_YEAR}.csv", mime="text/csv",
            type="primary", width="stretch",
        )

    money_cols = ["Revenue", "Costs", "Net Profit", "Avg. Deal Size"]
    st.dataframe(
        table.style.format("${:,.0f}", subset=money_cols).format("{:,}", subset=["Deals"]),
        hide_index=True,
        height=520,
        column_config={
            "Period": st.column_config.TextColumn(width="small"),
            "Quarter": st.column_config.TextColumn(width="small"),
            "Deals": st.column_config.NumberColumn(width="small"),
            "Profit Margin %": st.column_config.ProgressColumn(
                "Profit Margin", format="%.1f%%", min_value=0, max_value=60, color="green",
            ),
            "Meets Target": st.column_config.TextColumn(width="small"),
        },
    )

st.caption("Demo dashboard built with Streamlit & Plotly · All figures are synthetic and for illustration only.")
