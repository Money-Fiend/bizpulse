import streamlit as st
import pandas as pd
import plotly.express as px
from utils.db import query

# ── State Name → Abbreviation Map ─────────────────────────
STATE_ABBREV = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY", "District of Columbia": "DC"
}

# ── State center coordinates for zoom ─────────────────────
STATE_CENTERS = {
    "AL":(32.8,-86.8),"AK":(64.2,-153.4),"AZ":(34.3,-111.1),"AR":(34.8,-92.2),
    "CA":(36.8,-119.4),"CO":(39.0,-105.5),"CT":(41.6,-72.7),"DE":(39.0,-75.5),
    "FL":(27.8,-81.7),"GA":(32.2,-83.4),"HI":(20.9,-157.0),"ID":(44.1,-114.5),
    "IL":(40.0,-89.2),"IN":(39.8,-86.1),"IA":(42.0,-93.2),"KS":(38.5,-98.4),
    "KY":(37.7,-84.9),"LA":(31.2,-91.8),"ME":(44.7,-69.4),"MD":(39.1,-76.8),
    "MA":(42.2,-71.5),"MI":(44.3,-85.4),"MN":(46.4,-93.1),"MS":(32.7,-89.7),
    "MO":(38.5,-92.5),"MT":(47.0,-110.4),"NE":(41.5,-99.9),"NV":(39.3,-116.6),
    "NH":(44.0,-71.6),"NJ":(40.1,-74.5),"NM":(34.5,-106.0),"NY":(42.9,-75.5),
    "NC":(35.6,-79.8),"ND":(47.5,-100.5),"OH":(40.4,-82.8),"OK":(35.6,-96.9),
    "OR":(44.6,-122.1),"PA":(40.6,-77.2),"RI":(41.7,-71.5),"SC":(33.8,-80.9),
    "SD":(44.4,-100.2),"TN":(35.7,-86.7),"TX":(31.1,-97.6),"UT":(39.3,-111.1),
    "VT":(44.0,-72.7),"VA":(37.8,-78.2),"WA":(47.4,-120.5),"WV":(38.6,-80.6),
    "WI":(44.3,-89.6),"WY":(43.0,-107.6),"DC":(38.9,-77.0)
}

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="BizPulse | Regional",
    page_icon="🗺️",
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
st.title("🗺️ Regional Performance")
st.caption("Sales and profit breakdown by region and state")
st.markdown("---")

# ── Sidebar Filters ────────────────────────────────────────
st.sidebar.header("🔧 Filters")

# Year filter
year_rows, _ = query("SELECT DISTINCT YEAR(order_date) AS year FROM orders ORDER BY year")
years = [r[0] for r in year_rows] if year_rows else []
all_years = ["All Years"] + [str(y) for y in years]
selected_year = st.sidebar.selectbox("Year", all_years)

# Region filter
region_rows, _ = query("SELECT DISTINCT region FROM orders ORDER BY region")
regions = [r[0] for r in region_rows] if region_rows else []
all_regions = ["All Regions"] + regions
selected_region = st.sidebar.selectbox("Region", all_regions)

# State filter
state_rows_sidebar, _ = query("SELECT DISTINCT state FROM orders ORDER BY state")
states_list = [r[0] for r in state_rows_sidebar] if state_rows_sidebar else []
all_states = ["All States"] + states_list
selected_state = st.sidebar.selectbox("State", all_states)

# Category filter
cat_rows, _ = query("SELECT DISTINCT category FROM orders ORDER BY category")
categories = [r[0] for r in cat_rows] if cat_rows else []
all_cats = ["All Categories"] + categories
selected_cat = st.sidebar.selectbox("Category", all_cats)

# Build WHERE clause
conditions = []
if selected_year != "All Years":
    conditions.append(f"YEAR(order_date) = {selected_year}")
if selected_region != "All Regions":
    conditions.append(f"region = '{selected_region}'")
if selected_state != "All States":
    conditions.append(f"state = '{selected_state}'")
if selected_cat != "All Categories":
    conditions.append(f"category = '{selected_cat}'")

where = "WHERE " + " AND ".join(conditions) if conditions else ""

# ── KPI Row ────────────────────────────────────────────────
kpi_rows, _ = query(f"""
    SELECT
        COUNT(DISTINCT region)        AS total_regions,
        COUNT(DISTINCT state)         AS total_states,
        ROUND(SUM(sales), 2)          AS total_revenue,
        ROUND(SUM(profit), 2)         AS total_profit,
        ROUND(AVG(discount) * 100, 1) AS avg_discount
    FROM orders
    {where}
""")

if kpi_rows and kpi_rows[0][0] is not None:
    total_regions, total_states, revenue, profit, avg_discount = kpi_rows[0]
    revenue      = revenue or 0
    profit       = profit or 0
    avg_discount = avg_discount or 0
    margin       = round((profit / revenue) * 100, 1) if revenue else 0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("🗺️ Regions",      f"{total_regions or 0}")
    col2.metric("📍 States",        f"{total_states or 0}")
    col3.metric("💰 Revenue",       f"${revenue:,.0f}")
    col4.metric("✅ Profit",        f"${profit:,.0f}")
    col5.metric("📊 Profit Margin", f"{margin}%")
else:
    st.warning("No data found for the selected filters.")
    st.stop()

st.markdown("---")

# ── Row 1: Revenue by Region + Profit by Region ───────────
col_left, col_right = st.columns(2)

with col_left:
    st.markdown('<p class="section-header">📊 Revenue by Region</p>', unsafe_allow_html=True)

    rev_rows, _ = query(f"""
        SELECT
            region,
            ROUND(SUM(sales), 2)  AS revenue,
            ROUND(SUM(profit), 2) AS profit
        FROM orders
        {where}
        GROUP BY region
        ORDER BY revenue DESC
    """)

    if rev_rows:
        df_rev = pd.DataFrame(rev_rows, columns=["Region", "Revenue", "Profit"])
        fig_rev = px.bar(
            df_rev, x="Region", y="Revenue",
            template="plotly_dark", text="Revenue"
        )
        fig_rev.update_traces(
            marker=dict(
                color=df_rev["Revenue"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                showscale=False
            ),
            texttemplate="$%{text:,.0f}", textposition="outside", cliponaxis=False
        )
        fig_rev.update_layout(
            margin=dict(t=80, b=20, l=10, r=10),
            xaxis_title=None,
            yaxis_title="Revenue ($)",
            yaxis=dict(tickformat="$,.0f"),
        )
        st.plotly_chart(fig_rev, use_container_width=True)
    else:
        st.info("No regional data available.")

with col_right:
    st.markdown('<p class="section-header">✅ Profit by Region</p>', unsafe_allow_html=True)

    if rev_rows:
        fig_profit = px.bar(
            df_rev, x="Region", y="Profit",
            template="plotly_dark", text="Profit"
        )
        fig_profit.update_traces(
            marker=dict(
                color=df_rev["Profit"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=False
            ),
            texttemplate="$%{text:,.0f}", textposition="outside", cliponaxis=False
        )
        fig_profit.update_layout(
            margin=dict(t=80, b=20, l=10, r=10),
            xaxis_title=None,
            yaxis_title="Profit ($)",
            yaxis=dict(tickformat="$,.0f"),
        )
        st.plotly_chart(fig_profit, use_container_width=True)
    else:
        st.info("No profit data available.")

st.markdown("---")

# ── Row 2: Regional KPI Comparison Table ──────────────────
st.markdown('<p class="section-header">📋 Regional KPI Comparison</p>', unsafe_allow_html=True)

kpi_comp_rows, _ = query(f"""
    SELECT
        region,
        COUNT(DISTINCT order_id)              AS orders,
        COUNT(DISTINCT customer_id)           AS customers,
        ROUND(SUM(sales), 2)                  AS revenue,
        ROUND(SUM(profit), 2)                 AS profit,
        ROUND(AVG((profit / sales) * 100), 1) AS margin_pct,
        ROUND(AVG(discount) * 100, 1)         AS avg_discount
    FROM orders
    {where}
    GROUP BY region
    ORDER BY revenue DESC
""")

if kpi_comp_rows:
    df_kpi = pd.DataFrame(kpi_comp_rows, columns=[
        "Region", "Orders", "Customers", "Revenue", "Profit", "Margin %", "Avg Discount %"
    ])
    df_kpi["Revenue"] = df_kpi["Revenue"].apply(lambda x: f"${x:,.0f}")
    df_kpi["Profit"]  = df_kpi["Profit"].apply(lambda x: f"${x:,.0f}")
    st.dataframe(df_kpi, use_container_width=True, hide_index=True)
else:
    st.info("No KPI data available.")

st.markdown("---")

# ── Row 3: Revenue by State Map ────────────────────────────
st.markdown('<p class="section-header">🗺️ Revenue by State</p>', unsafe_allow_html=True)

state_rows, _ = query(f"""
    SELECT
        state,
        ROUND(SUM(sales), 2)  AS revenue,
        ROUND(SUM(profit), 2) AS profit
    FROM orders
    {where}
    GROUP BY state
    ORDER BY revenue DESC
""")

if state_rows:
    df_state = pd.DataFrame(state_rows, columns=["State", "Revenue", "Profit"])
    df_state["Revenue"] = pd.to_numeric(df_state["Revenue"], errors="coerce")
    df_state["Profit"]  = pd.to_numeric(df_state["Profit"], errors="coerce")
    df_state["State Code"] = df_state["State"].map(STATE_ABBREV)
    df_state = df_state.dropna(subset=["State Code"])

    # Build the base map dataframe — always all states so unselected ones show dark
    non_state_conditions = [c for c in conditions if "state" not in c]
    base_where = "WHERE " + " AND ".join(non_state_conditions) if non_state_conditions else ""

    all_state_rows, _ = query(f"""
        SELECT state, ROUND(SUM(sales), 2) AS revenue, ROUND(SUM(profit), 2) AS profit
        FROM orders
        {base_where}
        GROUP BY state
    """)
    df_all = pd.DataFrame(all_state_rows, columns=["State", "Revenue", "Profit"])
    df_all["Revenue"] = pd.to_numeric(df_all["Revenue"], errors="coerce")
    df_all["Profit"]  = pd.to_numeric(df_all["Profit"], errors="coerce")
    df_all["State Code"] = df_all["State"].map(STATE_ABBREV)
    df_all = df_all.dropna(subset=["State Code"])

    # For region filter: grey out states not in the selected region
    if selected_region != "All Regions":
        region_codes = df_state["State Code"].tolist()
        df_all["Revenue Display"] = df_all.apply(
            lambda r: r["Revenue"] if r["State Code"] in region_codes else None, axis=1
        )
    else:
        df_all["Revenue Display"] = df_all["Revenue"]

    # For state filter: only the selected state gets its revenue shown
    if selected_state != "All States":
        selected_code = STATE_ABBREV.get(selected_state, "")
        df_all["Revenue Display"] = df_all.apply(
            lambda r: r["Revenue"] if r["State Code"] == selected_code else None, axis=1
        )

    # Compute color scale bounds from visible states only
    valid_vals = df_all["Revenue Display"].dropna()
    rev_min = float(valid_vals.min()) if len(valid_vals) else 0
    rev_mid = float(valid_vals.median()) if len(valid_vals) else 0
    rev_max = float(valid_vals.max()) if len(valid_vals) else 1

    fig_map = px.choropleth(
        df_all,
        locations="State Code",
        locationmode="USA-states",
        color="Revenue Display",
        color_continuous_scale=["#e74c3c", "#f1c40f", "#2ecc71"],
        range_color=[rev_min, rev_max],
        scope="usa",
        template="plotly_dark",
        hover_name="State",
        hover_data={"State Code": False, "Revenue Display": False, "Revenue": True, "Profit": True}
    )
    fig_map.update_traces(
        hovertemplate="<b>%{hovertext}</b><br>Revenue: $%{customdata[0]:,.0f}<br>Profit: $%{customdata[1]:,.0f}<extra></extra>"
    )

    # Geo settings — zoom into state if one is selected
    geo_settings = dict(
        bgcolor="rgba(0,0,0,0)",
        lakecolor="rgba(0,0,0,0)",
        landcolor="#2a2a3e",
        showlakes=True
    )

    if selected_state != "All States":
        state_code = STATE_ABBREV.get(selected_state, "")
        center = STATE_CENTERS.get(state_code, (39.5, -98.4))
        geo_settings.update(dict(
            projection_scale=6,
            center=dict(lat=center[0], lon=center[1])
        ))

    fig_map.update_layout(
        margin=dict(t=10, b=10, l=0, r=0),
        coloraxis_colorbar=dict(
            title="Revenue",
            thickness=15,
            len=0.5,
            tickvals=[rev_min, rev_min + (rev_max - rev_min) * 0.5, rev_max],
            ticktext=[f"Low<br>${rev_min:,.0f}", f"Mid<br>${rev_mid:,.0f}", f"High<br>${rev_max:,.0f}"]
        ),
        geo=geo_settings
    )
    st.plotly_chart(fig_map, use_container_width=True)

    # Contextual note below map
    if selected_state != "All States":
        st.caption(f"📍 Viewing **{selected_state}** only — color scale reflects that state's revenue. Select 'All States' to compare across all states.")
    elif selected_region != "All Regions":
        st.caption(f"🗺️ Viewing **{selected_region}** region only — non-region states are greyed out. Color scale reflects revenue within this region.")
    else:
        st.caption("🌎 Color scale: 🔴 Low revenue → 🟡 Mid → 🟢 High revenue. Hover any state for exact figures.")
else:
    st.info("No state data available.")

# ── Row 4: Top 10 States by Revenue + Bottom 10 by Profit ─
col_l, col_r = st.columns(2)

with col_l:
    st.markdown('<p class="section-header">🏆 Top 10 States by Revenue</p>', unsafe_allow_html=True)

    if state_rows:
        df_top_states = df_state.head(10).copy()
        fig_top_states = px.bar(
            df_top_states, x="Revenue", y="State", orientation="h",
            template="plotly_dark", text="Revenue"
        )
        fig_top_states.update_traces(
            marker=dict(
                color=df_top_states["Revenue"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                showscale=False
            ),
            texttemplate="$%{text:,.0f}", textposition="outside", cliponaxis=False
        )
        fig_top_states.update_layout(
            margin=dict(t=20, b=20, l=10, r=130),
            xaxis_title="Revenue ($)",
            xaxis=dict(tickformat="$,.0f"),
            yaxis_title=None,
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_top_states, use_container_width=True)
    else:
        st.info("No state data available.")

with col_r:
    st.markdown('<p class="section-header">⚠️ Bottom 10 States by Profit</p>', unsafe_allow_html=True)

    if state_rows:
        df_bot_states = df_state.nsmallest(10, "Profit").copy()
        fig_bot_states = px.bar(
            df_bot_states, x="Profit", y="State", orientation="h",
            template="plotly_dark", text="Profit"
        )
        fig_bot_states.update_traces(
            marker=dict(
                color=df_bot_states["Profit"],
                colorscale=[[0, "#e74c3c"], [0.5, "#f1c40f"], [1, "#2ecc71"]],
                cmid=0,
                showscale=False
            ),
            texttemplate="$%{text:,.0f}", textposition="outside", cliponaxis=False
        )
        fig_bot_states.update_layout(
            margin=dict(t=20, b=20, l=100, r=130),
            xaxis_title="Profit ($)",
            xaxis=dict(tickformat="$,.0f"),
            yaxis_title=None,
            yaxis=dict(autorange="reversed"),
        )
        fig_bot_states.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)
        st.plotly_chart(fig_bot_states, use_container_width=True)
    else:
        st.info("No state data available.")

st.markdown("---")

# ── Raw State Data Table ───────────────────────────────────
with st.expander("🔍 View All States"):
    if state_rows:
        df_state_display = df_state[["State", "Revenue", "Profit"]].copy()
        df_state_display["Revenue"] = df_state_display["Revenue"].apply(lambda x: f"${x:,.0f}")
        df_state_display["Profit"]  = df_state_display["Profit"].apply(lambda x: f"${x:,.0f}")
        st.caption(f"Showing {len(df_state_display):,} states for selected filters")
        st.dataframe(df_state_display, use_container_width=True, hide_index=True)
    else:
        st.info("No state data to display.")