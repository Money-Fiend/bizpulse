import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.db import query

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="BizPulse | Sales Dashboard",
    page_icon="📈",
    layout="wide"
)

# ── Custom Styling ─────────────────────────────────────────
st.markdown("""
    <style>
        .metric-card {
            background-color: #1e1e2e;
            border-radius: 10px;
            padding: 16px;
            text-align: center;
        }
        .section-header {
            font-size: 1.2rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #e0e0e0;
        }
    </style>
""", unsafe_allow_html=True)

# ── Page Header ────────────────────────────────────────────
st.title("📈 Sales Dashboard")
st.caption("Revenue trends, category performance, and growth analysis")
st.markdown("---")

# ── Sidebar Filters ────────────────────────────────────────
st.sidebar.header("🔧 Filters")
# Year filter
year_rows, year_cols = query("SELECT DISTINCT YEAR(order_date) AS year FROM orders ORDER BY year")
years = [r[0] for r in year_rows] if year_rows else []
all_years = ["All Years"] + [str(y) for y in years]
selected_year = st.sidebar.selectbox("Year", all_years)

# Month filter — only shows months available for selected year
month_names = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December"
}
if selected_year != "All Years":
    month_rows, _ = query(f"""
        SELECT DISTINCT MONTH(order_date) AS m
        FROM orders
        WHERE YEAR(order_date) = {selected_year}
        ORDER BY m
    """)
else:
    month_rows, _ = query("SELECT DISTINCT MONTH(order_date) AS m FROM orders ORDER BY m")

available_months = [r[0] for r in month_rows] if month_rows else []
all_months = ["All Months"] + [month_names[m] for m in available_months]
selected_month = st.sidebar.selectbox("Month", all_months)

# Category filter
cat_rows, cat_cols = query("SELECT DISTINCT category FROM orders ORDER BY category")
categories = [r[0] for r in cat_rows] if cat_rows else []
all_cats = ["All Categories"] + categories
selected_cat = st.sidebar.selectbox("Category", all_cats)

# Build WHERE clause based on filters
month_num = {v: k for k, v in month_names.items()}
conditions = []
if selected_year != "All Years":
    conditions.append(f"YEAR(order_date) = {selected_year}")
if selected_month != "All Months":
    conditions.append(f"MONTH(order_date) = {month_num[selected_month]}")
if selected_cat != "All Categories":
    conditions.append(f"category = '{selected_cat}'")

where = "WHERE " + " AND ".join(conditions) if conditions else ""



# ── KPI Row ────────────────────────────────────────────────
kpi_rows, _ = query(f"""
    SELECT
        ROUND(SUM(sales), 2)          AS total_revenue,
        ROUND(SUM(profit), 2)         AS total_profit,
        COUNT(DISTINCT order_id)      AS total_orders,
        ROUND(AVG(discount) * 100, 1) AS avg_discount
    FROM orders
    {where}
""")

if kpi_rows and kpi_rows[0][0] is not None:
    rev, profit, orders, discount = kpi_rows[0]
    margin = round((profit / rev) * 100, 1) if rev else 0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("💰 Revenue",    f"${rev:,.0f}")
    col2.metric("📦 Orders",     f"{orders:,}")
    col3.metric("✅ Profit",     f"${profit:,.0f}")
    col4.metric("📊 Margin",     f"{margin}%")
    col5.metric("🏷️ Avg Discount", f"{discount}%")
else:
    st.warning("No data found for the selected filters.")
    st.stop()

st.markdown("---")

# ── Row 1: Revenue Over Time + Sales by Category ───────────
col_left, col_right = st.columns([2, 1])

# Revenue Over Time (line chart)
with col_left:
    st.markdown('<p class="section-header">📅 Revenue Over Time</p>', unsafe_allow_html=True)

    time_rows, time_cols = query(f"""
        SELECT
           DATE_FORMAT(order_date, '%y-%m') AS month,
            ROUND(SUM(sales), 2)             AS revenue
        FROM orders
        {where}
        GROUP BY month
        ORDER BY month
    """)

    if time_rows:
        df_time = pd.DataFrame(time_rows, columns=["Month", "Revenue"])
        fig_time = px.line(
            df_time,
            x="Month",
            y="Revenue",
            markers=True,
            template="plotly_dark",
            color_discrete_sequence=["#00B2A9"]
        )
        fig_time.update_layout(
            margin=dict(t=20, b=20, l=10, r=10),
            xaxis_title=None,
            yaxis_title="Revenue ($)",
            hovermode="x unified"
        )
        fig_time.update_traces(line=dict(width=2.5))
        st.plotly_chart(fig_time, use_container_width=True)
    else:
        st.info("No time series data available.")

# Sales by Category (bar chart)
with col_right:
    st.markdown('<p class="section-header">📂 Sales by Category</p>', unsafe_allow_html=True)

    cat_rows2, _ = query(f"""
        SELECT
            category,
            ROUND(SUM(sales), 2) AS revenue
        FROM orders
        {where}
        GROUP BY category
        ORDER BY revenue DESC
    """)

    if cat_rows2:
        df_cat = pd.DataFrame(cat_rows2, columns=["Category", "Revenue"])
        fig_cat = px.bar(
            df_cat,
            x="Revenue",
            y="Category",
            orientation="h",
            template="plotly_dark",
            text="Revenue"
        )
        fig_cat.update_traces(
            marker=dict(
                color=df_cat["Revenue"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                showscale=False
            ),
            texttemplate="$%{text:,.0f}", textposition="outside", cliponaxis=False
        )
        fig_cat.update_layout(
            margin=dict(t=20, b=20, l=10, r=130),
            xaxis_title=None,
            yaxis_title=None,
        )
        st.plotly_chart(fig_cat, use_container_width=True)
    else:
        st.info("No category data available.")

st.markdown("---")

# ── Row 2: Top 10 Products + Sales by Region ───────────────
col_left2, col_right2 = st.columns([2, 1])

# Top 10 Products by Revenue
with col_left2:
    st.markdown('<p class="section-header">🏆 Top 10 Products by Revenue</p>', unsafe_allow_html=True)

    prod_rows, _ = query(f"""
        SELECT
            product_name,
            ROUND(SUM(sales), 2)   AS revenue,
            ROUND(SUM(profit), 2)  AS profit
        FROM orders
        {where}
        GROUP BY product_name
        ORDER BY revenue DESC
        LIMIT 10
    """)

    if prod_rows:
        df_prod = pd.DataFrame(prod_rows, columns=["Product", "Revenue", "Profit"])

        # Truncate long product names for display
        df_prod["Product Short"] = df_prod["Product"].str[:45] + "..."

        fig_prod = px.bar(
            df_prod,
            x="Revenue",
            y="Product Short",
            orientation="h",
            template="plotly_dark",
            hover_data={"Product": True, "Revenue": True, "Profit": True, "Product Short": False}
        )
        fig_prod.update_traces(
            marker=dict(
                color=df_prod["Profit"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=True,
                colorbar=dict(title="Profit ($)", tickformat="$,.0f")
            )
        )
        fig_prod.update_layout(
            margin=dict(t=20, b=20, l=10, r=20),
            xaxis_title="Revenue ($)",
            yaxis_title=None,
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_prod, use_container_width=True)
        st.caption("🎨 Color scale = Profit. 🟢 Green = high profit margin · 🟡 Yellow = moderate · 🔴 Red = low or negative profit. Bar length = Revenue.")
    else:
        st.info("No product data available.")

# Sales by Region (pie chart)
with col_right2:
    st.markdown('<p class="section-header">🗺️ Sales by Region</p>', unsafe_allow_html=True)

    region_rows, _ = query(f"""
        SELECT
            region,
            ROUND(SUM(sales), 2) AS revenue
        FROM orders
        {where}
        GROUP BY region
        ORDER BY revenue DESC
    """)

    if region_rows:
        df_region = pd.DataFrame(region_rows, columns=["Region", "Revenue"])
        fig_region = px.pie(
            df_region,
            names="Region",
            values="Revenue",
            template="plotly_dark",
            color_discrete_sequence=px.colors.sequential.Teal
        )
        fig_region.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hole=0.35
        )
        fig_region.update_layout(
            margin=dict(t=20, b=20, l=10, r=10),
            showlegend=False
        )
        st.plotly_chart(fig_region, use_container_width=True)
    else:
        st.info("No region data available.")

st.markdown("---")

# ── Row 3: Month-over-Month Growth ────────────────────────
st.markdown('<p class="section-header">📊 Month-over-Month Revenue Growth (%)</p>', unsafe_allow_html=True)

mom_rows, _ = query(f"""
    SELECT
        DATE_FORMAT(order_date, '%y-%m') AS month,
        ROUND(SUM(sales), 2)             AS revenue
    FROM orders
    {where}
    GROUP BY month
    ORDER BY month
""")

if mom_rows and len(mom_rows) > 1:
    df_mom = pd.DataFrame(mom_rows, columns=["Month", "Revenue"])
    df_mom["MoM Growth (%)"] = (df_mom["Revenue"].pct_change() * 100).round(1)
    df_mom = df_mom.dropna()
    df_mom = df_mom.iloc[1:]

    fig_mom = px.bar(
        df_mom,
        x="Month",
        y="MoM Growth (%)",
        template="plotly_dark",
    )
    fig_mom.update_traces(
        marker=dict(
            color=df_mom["MoM Growth (%)"],
            colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
            cmid=0,
            showscale=False
        )
    )
    fig_mom.update_layout(
        margin=dict(t=20, b=20, l=10, r=10),
        xaxis_title=None,
        hovermode="x unified"
    )
    fig_mom.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    st.plotly_chart(fig_mom, use_container_width=True)
else:
    st.info("Not enough data to calculate month-over-month growth.")

st.markdown("---")

# ── Raw Data Table (Expandable) ────────────────────────────
with st.expander("🔍 View Raw Sales Data"):
    raw_rows, raw_cols = query(f"""
        SELECT
            order_id,
            order_date,
            customer_name,
            category,
            sub_category,
            region,
            ROUND(sales, 2)   AS sales,
            quantity,
            ROUND(discount, 2) AS discount,
            ROUND(profit, 2)  AS profit
        FROM orders
        {where}
        ORDER BY order_date DESC
        LIMIT 500
    """)

    if raw_rows:
        df_raw = pd.DataFrame(raw_rows, columns=[
            "Order ID", "Date", "Customer", "Category",
            "Sub-Category", "Region", "Sales", "Qty", "Discount", "Profit"
        ])
        st.caption(f"Showing top 500 rows for selected filters")
        st.dataframe(df_raw, use_container_width=True, hide_index=True)
    else:
        st.info("No data to display.")