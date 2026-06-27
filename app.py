# ─────────────────────────────────────────────
# BizPulse — Main Home Page
# Entry point for the entire application
# ─────────────────────────────────────────────

import streamlit as st
import pandas as pd
from utils.db import query
from utils.etl import run_etl
from utils.quality import calculate_quality_score

# ── Page Configuration ───────────────────────
# This must be the FIRST streamlit command
# Sets up the browser tab and layout

st.set_page_config(
    page_title="BizPulse Analytics",
    page_icon="📊",
    layout="wide",                    # use full screen width
    initial_sidebar_state="expanded", # show sidebar by default
)

# ── Custom Styling ───────────────────────────
st.markdown("""
<style>
    /* Dark background */
    [data-testid="stAppViewContainer"] {
        background-color: #0d1117;
    }
    /* Darker sidebar */
    [data-testid="stSidebar"] {
        background-color: #161b22;
    }
    /* KPI card styling */
    .kpi-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
    }
    .kpi-card h2 {
        color: #58a6ff;
        font-size: 2rem;
        margin: 0;
    }
    .kpi-card p {
        color: #8b949e;
        margin: 4px 0 0;
        font-size: 0.85rem;
    }
    /* Quality score colors */
    .score-green  { color: #3fb950; font-size: 2.5rem; font-weight: bold; }
    .score-orange { color: #f0883e; font-size: 2.5rem; font-weight: bold; }
    .score-red    { color: #f85149; font-size: 2.5rem; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────
with st.sidebar:
    st.markdown("# 📊 BizPulse")
    st.markdown("**Business Analytics Platform**")
    st.markdown("---")
    st.markdown("### Navigation")
    st.markdown("Use the pages below to explore:")
    st.markdown("""
    - 🏠 **Home** — Overview & ETL
    - 📈 **Sales Dashboard** — Revenue KPIs
    - 🔍 **Data Quality** — Validation Report
    - 📦 **Products** — Category Analysis
    - 🌍 **Regional** — Geographic Breakdown
    - 📥 **Export** — Download Reports
    - 📖 **Data Dictionary** — Documentation
    """)
    st.markdown("---")
    st.caption("BizPulse v1.0 · Global Superstore")

# ── Main Header ───────────────────────────────
st.markdown("# 📊 BizPulse")
st.markdown("### Business Analytics Platform")
st.markdown("---")

# ── Check if data exists ──────────────────────
# Before showing anything we check if the
# orders table has data in it
# If not we prompt the user to run ETL first

try:
    rows, _ = query("SELECT COUNT(*) FROM orders")
    total_orders = rows[0][0] if rows else 0
except:
    total_orders = 0


# ── ETL Section ───────────────────────────────
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 🔄 Data Pipeline")
    st.markdown("""
    This platform runs on the **Global Superstore dataset**.
    Click the button below to run the ETL pipeline:
    - **Extract** raw CSV data
    - **Transform** and clean it automatically
    - **Load** into MySQL database
    """)

with col2:
    st.markdown("### Pipeline Status")
    if total_orders > 0:
        st.success(f"✅ {total_orders:,} orders loaded")
    else:
        st.warning("⚠️ No data loaded yet")

# ETL Button
if st.button("▶️ Run ETL Pipeline", type="primary", use_container_width=True):
    with st.spinner("Running ETL Pipeline..."):
        result = run_etl()
    if result:
        st.success("✅ ETL Complete! Refreshing...")
        st.rerun()
    else:
        st.error("❌ ETL Failed — check errors above")

st.markdown("---")

# ── KPI Overview ─────────────────────────────
# Only show KPIs if data exists
if total_orders > 0:
    st.markdown("### 📈 Business Overview")

    # Fetch key metrics from database
    kpi_rows, _ = query("""
        SELECT
            COUNT(DISTINCT order_id)    AS total_orders,
            COUNT(DISTINCT customer_id) AS total_customers,
            ROUND(SUM(sales), 2)        AS total_revenue,
            ROUND(SUM(profit), 2)       AS total_profit,
            ROUND(AVG(discount) * 100, 1) AS avg_discount,
            COUNT(DISTINCT country)     AS countries
        FROM orders
    """)

    if kpi_rows:
        k = kpi_rows[0]

        # Display KPIs in 3 columns
        c1, c2, c3 = st.columns(3)
        c4, c5, c6 = st.columns(3)

        with c1:
            st.markdown(f"""
            <div class="kpi-card">
                <h2>{k[0]:,}</h2>
                <p>Total Orders</p>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown(f"""
            <div class="kpi-card">
                <h2>{k[1]:,}</h2>
                <p>Unique Customers</p>
            </div>
            """, unsafe_allow_html=True)

        with c3:
            st.markdown(f"""
            <div class="kpi-card">
                <h2>${k[2]:,.0f}</h2>
                <p>Total Revenue</p>
            </div>
            """, unsafe_allow_html=True)

        with c4:
            st.markdown(f"""
            <div class="kpi-card">
                <h2>${k[3]:,.0f}</h2>
                <p>Total Profit</p>
            </div>
            """, unsafe_allow_html=True)

        with c5:
            st.markdown(f"""
            <div class="kpi-card">
                <h2>{k[4]}%</h2>
                <p>Avg Discount</p>
            </div>
            """, unsafe_allow_html=True)

        with c6:
            st.markdown(f"""
            <div class="kpi-card">
                <h2>{k[5]}</h2>
                <p>Countries Served</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    # ── Data Quality Score ────────────────────
    st.markdown("### 🔍 Data Quality Score")

    score, issues = calculate_quality_score()

    # Color code based on score
    if score >= 90:
        css_class = "score-green"
        label = "Excellent"
        emoji = "🟢"
    elif score >= 75:
        css_class = "score-orange"
        label = "Good"
        emoji = "🟡"
    else:
        css_class = "score-red"
        label = "Needs Attention"
        emoji = "🔴"

    sc1, sc2 = st.columns([1, 2])

    with sc1:
        st.markdown(f"""
        <div class="kpi-card">
            <span class="{css_class}">{score}/100</span>
            <p>{emoji} {label}</p>
        </div>
        """, unsafe_allow_html=True)

    with sc2:
        if issues:
            st.warning("**Issues detected:**")
            for issue in issues:
                st.write(f"• {issue}")
        else:
            st.success("✅ All quality checks passed!")
        st.caption("Go to Data Quality page for full report")

    st.markdown("---")

    # ── Recent Orders ─────────────────────────
    st.markdown("### 📋 Recent Orders")

    recent_rows, recent_cols = query("""
        SELECT
            order_id,
            order_date,
            customer_name,
            category,
            region,
            ROUND(sales, 2)  AS sales,
            ROUND(profit, 2) AS profit
        FROM orders
        ORDER BY order_date DESC
        LIMIT 10
    """)

    if recent_rows:
        df_recent = pd.DataFrame(recent_rows, columns=recent_cols)
        st.dataframe(df_recent, use_container_width=True, hide_index=True)

else:
    # Show message if no data loaded yet
    st.info("""
    👆 **No data loaded yet!**
    
    Click the **Run ETL Pipeline** button above to:
    1. Extract data from the Superstore CSV
    2. Clean and transform it automatically  
    3. Load it into the database
    
    The process takes about 2-3 minutes for 51,290 rows.
    """)