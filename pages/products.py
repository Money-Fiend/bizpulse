import streamlit as st
import pandas as pd
import plotly.express as px
from utils.db import query

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="BizPulse | Products",
    page_icon="📦",
    layout="wide"
)

# ── Custom Styling ─────────────────────────────────────────
st.markdown("""
    <style>
        .section-header {
            font-size: 1.2rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #e0e0e0;
        }
    </style>
""", unsafe_allow_html=True)

# ── Page Header ────────────────────────────────────────────
st.title("📦 Products")
st.caption("Category breakdown, sub-category analysis, and profit margin by product")
st.markdown("---")

# ── Sidebar Filters ────────────────────────────────────────
st.sidebar.header("🔧 Filters")

# Year filter
year_rows, _ = query("SELECT DISTINCT YEAR(order_date) AS year FROM orders ORDER BY year")
years = [r[0] for r in year_rows] if year_rows else []
all_years = ["All Years"] + [str(y) for y in years]
selected_year = st.sidebar.selectbox("Year", all_years)

# Category filter
cat_rows, _ = query("SELECT DISTINCT category FROM orders ORDER BY category")
categories = [r[0] for r in cat_rows] if cat_rows else []
all_cats = ["All Categories"] + categories
selected_cat = st.sidebar.selectbox("Category", all_cats)

# Build WHERE clause
conditions = []
if selected_year != "All Years":
    conditions.append(f"YEAR(order_date) = {selected_year}")
if selected_cat != "All Categories":
    conditions.append(f"category = '{selected_cat}'")

where = "WHERE " + " AND ".join(conditions) if conditions else ""

# ── KPI Row ────────────────────────────────────────────────
kpi_rows, _ = query(f"""
    SELECT
        COUNT(DISTINCT product_id)            AS unique_products,
        COUNT(DISTINCT category)              AS categories,
        COUNT(DISTINCT sub_category)          AS sub_categories,
        ROUND(AVG((profit / sales) * 100), 1) AS avg_margin
    FROM orders
    {where}
    HAVING AVG(profit / sales) IS NOT NULL
""")

if kpi_rows and kpi_rows[0][0] is not None:
    products, cats, sub_cats, avg_margin = kpi_rows[0]
    avg_margin = avg_margin if avg_margin is not None else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🛒 Unique Products", f"{products:,}")
    col2.metric("📂 Categories",      f"{cats}")
    col3.metric("🗂️ Sub-Categories",  f"{sub_cats}")
    col4.metric("📊 Avg Profit Margin", f"{avg_margin}%")
else:
    st.warning("No data found for the selected filters.")
    st.stop()

st.markdown("---")

# ── Row 1: Category Revenue vs Profit ─────────────────────
st.markdown('<p class="section-header">📂 Revenue vs Profit by Category</p>', unsafe_allow_html=True)

cat_perf_rows, _ = query(f"""
    SELECT
        category,
        ROUND(SUM(sales), 2)  AS revenue,
        ROUND(SUM(profit), 2) AS profit
    FROM orders
    {where}
    GROUP BY category
    ORDER BY revenue DESC
""")

if cat_perf_rows:
    df_cat = pd.DataFrame(cat_perf_rows, columns=["Category", "Revenue", "Profit"])
    df_melted = df_cat.melt(id_vars="Category", value_vars=["Revenue", "Profit"],
                            var_name="Metric", value_name="Amount")

    fig_cat = px.bar(
        df_melted,
        x="Category",
        y="Amount",
        color="Metric",
        barmode="group",
        template="plotly_dark",
        color_discrete_map={"Revenue": "#2ecc71", "Profit": "#f1c40f"},
        text="Amount"
    )
    fig_cat.update_traces(texttemplate="$%{text:,.0f}", textposition="outside", cliponaxis=False)
    fig_cat.update_layout(
        margin=dict(t=80, b=20, l=10, r=10),
        xaxis_title=None,
        yaxis_title="Amount ($)",
        yaxis=dict(tickformat="$,.0f"),
        legend_title=None
    )
    st.plotly_chart(fig_cat, use_container_width=True)
else:
    st.info("No category data available.")

st.markdown("---")

# ── Row 2: Sub-Category Analysis ──────────────────────────
col_left, col_right = st.columns([3, 2])

with col_left:
    st.markdown('<p class="section-header">🗂️ Sub-Category Revenue & Profit</p>', unsafe_allow_html=True)

    sub_rows, _ = query(f"""
        SELECT
            sub_category,
            category,
            ROUND(SUM(sales), 2)  AS revenue,
            ROUND(SUM(profit), 2) AS profit,
            ROUND(AVG((profit / sales) * 100), 1) AS margin
        FROM orders
        {where}
        GROUP BY sub_category, category
        ORDER BY revenue DESC
    """)

    if sub_rows:
        df_sub = pd.DataFrame(sub_rows, columns=["Sub-Category", "Category", "Revenue", "Profit", "Margin %"])
        df_sub["Revenue"] = pd.to_numeric(df_sub["Revenue"], errors="coerce")
        df_sub["Profit"]  = pd.to_numeric(df_sub["Profit"], errors="coerce")
        fig_sub = px.bar(
            df_sub,
            x="Revenue",
            y="Sub-Category",
            orientation="h",
            template="plotly_dark",
            hover_data={"Margin %": True, "Category": True}
        )
        fig_sub.update_traces(
            marker=dict(
                color=df_sub["Profit"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=True,
                colorbar=dict(title="Profit ($)", tickformat="$,.0f")
            )
        )
        fig_sub.update_layout(
            margin=dict(t=20, b=20, l=10, r=20),
            xaxis_title="Revenue ($)",
            xaxis=dict(tickformat="$,.0f"),
            yaxis_title=None,
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_sub, use_container_width=True)
    else:
        st.info("No sub-category data available.")

with col_right:
    st.markdown('<p class="section-header">📊 Profit Margin by Sub-Category</p>', unsafe_allow_html=True)

    if sub_rows:
        df_margin = df_sub.sort_values("Margin %", ascending=True).copy()

        fig_margin = px.bar(
            df_margin,
            x="Margin %",
            y="Sub-Category",
            orientation="h",
            template="plotly_dark"
        )
        fig_margin.update_traces(
            marker=dict(
                color=df_margin["Margin %"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=False
            )
        )
        fig_margin.update_layout(
            margin=dict(t=20, b=20, l=10, r=20),
            xaxis_title="Profit Margin (%)",
            yaxis_title=None,
        )
        fig_margin.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)
        st.plotly_chart(fig_margin, use_container_width=True)
    else:
        st.info("No margin data available.")

st.markdown("---")

# ── Row 3: Top 10 vs Bottom 10 Products ───────────────────
col_top, col_bot = st.columns(2)

with col_top:
    st.markdown('<p class="section-header">🏆 Top 10 Products by Revenue</p>', unsafe_allow_html=True)

    top_rows, _ = query(f"""
        SELECT
            product_name,
            ROUND(SUM(sales), 2)  AS revenue,
            ROUND(SUM(profit), 2) AS profit
        FROM orders
        {where}
        GROUP BY product_name
        ORDER BY revenue DESC
        LIMIT 10
    """)

    if top_rows:
        df_top = pd.DataFrame(top_rows, columns=["Product", "Revenue", "Profit"])
        df_top["Label"] = df_top["Product"].str[:40] + "..."

        fig_top = px.bar(
            df_top,
            x="Revenue",
            y="Label",
            orientation="h",
            template="plotly_dark",
            hover_data={"Product": True, "Revenue": True, "Profit": True, "Label": False}
        )
        fig_top.update_traces(
            marker=dict(
                color=df_top["Profit"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=True,
                colorbar=dict(title="Profit ($)", tickformat="$,.0f")
            )
        )
        fig_top.update_layout(
            margin=dict(t=20, b=20, l=10, r=20),
            xaxis_title="Revenue ($)",
            xaxis=dict(tickformat="$,.0f"),
            yaxis_title=None,
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_top, use_container_width=True)
    else:
        st.info("No product data available.")

with col_bot:
    st.markdown('<p class="section-header">⚠️ Bottom 10 Products by Profit</p>', unsafe_allow_html=True)

    bot_rows, _ = query(f"""
        SELECT
            product_name,
            ROUND(SUM(sales), 2)  AS revenue,
            ROUND(SUM(profit), 2) AS profit
        FROM orders
        {where}
        GROUP BY product_name
        ORDER BY profit ASC
        LIMIT 10
    """)

    if bot_rows:
        df_bot = pd.DataFrame(bot_rows, columns=["Product", "Revenue", "Profit"])
        df_bot["Label"] = df_bot["Product"].str[:40] + "..."

        fig_bot = px.bar(
            df_bot,
            x="Profit",
            y="Label",
            orientation="h",
            template="plotly_dark",
            hover_data={"Product": True, "Revenue": True, "Profit": True, "Label": False}
        )
        fig_bot.update_traces(
            marker=dict(
                color=df_bot["Profit"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=False
            )
        )
        fig_bot.update_layout(
            margin=dict(t=20, b=20, l=10, r=20),
            xaxis_title="Profit ($)",
            xaxis=dict(tickformat="$,.0f"),
            yaxis_title=None,
            yaxis=dict(autorange="reversed"),
        )
        fig_bot.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)
        st.plotly_chart(fig_bot, use_container_width=True)
    else:
        st.info("No product data available.")

st.markdown("---")

# ── Product Table ──────────────────────────────────────────
with st.expander("🔍 View All Products"):
    prod_rows, _ = query(f"""
        SELECT
            product_name,
            category,
            sub_category,
            ROUND(SUM(sales), 2)                   AS revenue,
            ROUND(SUM(profit), 2)                  AS profit,
            SUM(quantity)                          AS units_sold,
            ROUND(AVG((profit / sales) * 100), 1)  AS margin_pct
        FROM orders
        {where}
        GROUP BY product_name, category, sub_category
        ORDER BY revenue DESC
    """)

    if prod_rows:
        df_all = pd.DataFrame(prod_rows, columns=[
            "Product", "Category", "Sub-Category",
            "Revenue", "Profit", "Units Sold", "Margin %"
        ])
        st.caption(f"Showing {len(df_all):,} products for selected filters")
        st.dataframe(df_all, use_container_width=True, hide_index=True)
    else:
        st.info("No products to display.")