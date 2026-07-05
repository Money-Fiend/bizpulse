import json
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from utils.db import query

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="BizPulse | Data Dictionary",
    page_icon="📖",
    layout="wide"
)

st.markdown("""
    <style>
        .section-header {
            font-size: 1.2rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #e0e0e0;
        }
        .dict-badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 12px;
            font-size: 0.75rem;
            font-weight: 600;
            margin-right: 4px;
        }
    </style>
""", unsafe_allow_html=True)

# ── Page Header ────────────────────────────────────────────
st.title("📖 Data Dictionary")
st.caption("Column definitions, data types, business rules, and source information for the BizPulse orders table")
st.markdown("---")

# ── Data Dictionary Definition ─────────────────────────────
# Each entry: (column, display_name, data_type, category, description, business_rules, example)
DICTIONARY = [
    ("row_id",         "Row ID",         "INT",          "Identifier",  "Unique identifier for each row in the dataset.",                                          "Each row has a unique integer ID.",                             "1, 2, 3..."),
    ("order_id",       "Order ID",        "VARCHAR(50)",  "Identifier",  "Unique identifier for each customer order. Multiple rows can share an order ID when an order contains multiple products.", "One order can have many line items. Use order_id + product_id for true uniqueness.", "CA-2014-152156"),
    ("order_date",     "Order Date",      "DATE",         "Date",        "The date the customer placed the order.",                                                 "Must be before or equal to ship_date.",                         "2014-11-08"),
    ("ship_date",      "Ship Date",       "DATE",         "Date",        "The date the order was shipped to the customer.",                                         "Must be on or after order_date.",                               "2014-11-11"),
    ("ship_mode",      "Ship Mode",       "VARCHAR(50)",  "Logistics",   "The shipping method selected for the order.",                                             "One of: First Class, Second Class, Standard Class, Same Day.",  "Standard Class"),
    ("customer_id",    "Customer ID",     "VARCHAR(50)",  "Customer",    "Unique identifier for each customer.",                                                    "Consistent across all orders by the same customer.",            "CG-12520"),
    ("customer_name",  "Customer Name",   "VARCHAR(100)", "Customer",    "Full name of the customer who placed the order.",                                         "May contain duplicates if two customers share a name.",          "Claire Gute"),
    ("segment",        "Segment",         "VARCHAR(50)",  "Customer",    "The market segment the customer belongs to.",                                             "One of: Consumer, Corporate, Home Office.",                     "Consumer"),
    ("city",           "City",            "VARCHAR(100)", "Geography",   "The city where the order was shipped.",                                                   "Based on shipping address, not billing address.",               "Henderson"),
    ("state",          "State",           "VARCHAR(100)", "Geography",   "The US state where the order was shipped. Stored as full state name.",                   "Full name format (e.g. California, not CA).",                   "Kentucky"),
    ("country",        "Country",         "VARCHAR(100)", "Geography",   "The country where the order was shipped.",                                                "This dataset contains United States orders only.",              "United States"),
    ("postal_code",    "Postal Code",     "VARCHAR(20)",  "Geography",   "The postal/ZIP code of the shipping address.",                                           "May be missing for some records.",                              "42420"),
    ("region",         "Region",          "VARCHAR(50)",  "Geography",   "The US sales region the order belongs to.",                                              "One of: East, West, Central, South.",                           "South"),
    ("market",         "Market",          "VARCHAR(50)",  "Geography",   "The broader market classification for the order.",                                        "Used for higher-level geographic grouping.",                    "US"),
    ("product_id",     "Product ID",      "VARCHAR(50)",  "Product",     "Unique identifier for each product.",                                                    "Consistent across all orders containing the same product.",     "FUR-BO-10001798"),
    ("product_name",   "Product Name",    "VARCHAR(255)", "Product",     "Full name of the product ordered.",                                                      "May be lengthy. Truncate to 40-45 chars for chart display.",    "Bush Somerset Collection Bookcase"),
    ("category",       "Category",        "VARCHAR(50)",  "Product",     "Top-level product category.",                                                            "One of: Furniture, Office Supplies, Technology.",               "Furniture"),
    ("sub_category",   "Sub-Category",    "VARCHAR(50)",  "Product",     "Second-level product classification within a category.",                                 "17 distinct sub-categories across 3 categories.",               "Bookcases"),
    ("sales",          "Sales",           "DECIMAL(10,2)","Financial",   "The total sale amount for the line item in USD.",                                        "Always positive. Does not account for discounts applied.",      "261.96"),
    ("quantity",       "Quantity",        "INT",          "Financial",   "The number of units ordered for the line item.",                                         "Always a positive integer.",                                    "2"),
    ("discount",       "Discount",        "DECIMAL(5,2)", "Financial",   "The discount rate applied to the line item, expressed as a decimal.",                   "Range: 0.00 to 1.00. Multiply by 100 for percentage display.",  "0.00"),
    ("profit",         "Profit",          "DECIMAL(10,2)","Financial",   "The profit earned on the line item in USD after costs and discounts.",                   "Can be negative. Negative profit = money-losing transaction.",   "41.91"),
    ("shipping_cost",  "Shipping Cost",   "DECIMAL(10,2)","Financial",   "The cost of shipping the line item in USD.",                                             "Always positive.",                                              "13.69"),
    ("order_priority", "Order Priority",  "VARCHAR(50)",  "Logistics",   "The fulfillment priority assigned to the order.",                                        "One of: Critical, High, Medium, Low.",                          "Medium"),
    ("year",           "Year",            "INT",          "Derived",     "The year extracted from order_date. NOTE: This column is NULL in the Railway database.", "Always use YEAR(order_date) in queries instead of this column.","NULL — use YEAR(order_date)"),
    ("weeknum",        "Week Number",     "INT",          "Derived",     "The ISO week number extracted from order_date.",                                         "Range: 1-53.",                                                  "45"),
    ("record_count",   "Record Count",    "INT",          "Derived",     "Originally a corrupted Chinese-character column in the raw CSV. Renamed during ETL.",   "Artifact of data cleaning. Not used in analysis.",              "1"),
]

# ── Category color map ─────────────────────────────────────
CAT_COLORS = {
    "Identifier": "#3498db",
    "Date":       "#9b59b6",
    "Customer":   "#2ecc71",
    "Geography":  "#e67e22",
    "Product":    "#1abc9c",
    "Financial":  "#e74c3c",
    "Logistics":  "#f39c12",
    "Derived":    "#95a5a6",
}

# ── Summary Stats ──────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("📋 Total Columns",    len(DICTIONARY))
col2.metric("📂 Categories",       len(CAT_COLORS))
col3.metric("💰 Financial Fields", sum(1 for d in DICTIONARY if d[3] == "Financial"))
col4.metric("🔑 Identifier Fields",sum(1 for d in DICTIONARY if d[3] == "Identifier"))

st.markdown("---")

# ── Filter Controls ────────────────────────────────────────
if "cat_filter" not in st.session_state:
    st.session_state["cat_filter"] = "All"

search = st.text_input("🔍 Search columns", placeholder="e.g. profit, date, region...")

# ── Category Legend (clickable colored tabs) ───────────────
st.markdown("**Category Legend — click to filter:**")

all_legend = [("All", "#7f8c8d")] + list(CAT_COLORS.items())  # 9 items
active_cat = st.session_state["cat_filter"]

legend_cols = st.columns(len(all_legend))
for i, (cat, _) in enumerate(all_legend):
    if legend_cols[i].button(cat, key=f"btn_{cat}", use_container_width=True):
        st.session_state["cat_filter"] = cat

# JS finds each button by label and applies its color; MutationObserver
# re-applies after every React re-render so styles survive Streamlit reruns.
color_map = {cat: color for cat, color in all_legend}
components.html(f"""
<script>
(function() {{
    var colorMap = {json.dumps(color_map)};
    var active   = {json.dumps(active_cat)};

    function applyStyles() {{
        try {{
            window.parent.document.querySelectorAll("button").forEach(function(btn) {{
                var p     = btn.querySelector("p");
                var label = (p ? p.innerText : btn.innerText).trim();
                if (!(label in colorMap)) return;
                var c  = colorMap[label];
                var on = (label === active);
                btn.style.setProperty("background-color", on ? c : c + "22", "important");
                btn.style.setProperty("color",            on ? "#fff" : c,   "important");
                btn.style.setProperty("border",  (on ? "2px" : "1px") + " solid " + c, "important");
                btn.style.setProperty("border-radius", "20px",    "important");
                btn.style.setProperty("font-size",     "0.78rem", "important");
                btn.style.setProperty("font-weight",   "600",     "important");
                btn.style.setProperty("padding",       "4px 10px","important");
            }});
        }} catch(e) {{}}
    }}

    applyStyles();
    setTimeout(applyStyles, 80);
    setTimeout(applyStyles, 300);

    var obs = new MutationObserver(applyStyles);
    obs.observe(window.parent.document.body, {{childList: true, subtree: true}});
    setTimeout(function() {{ obs.disconnect(); }}, 4000);
}})();
</script>
""", height=0)

st.markdown("---")

# ── Dictionary Table ───────────────────────────────────────
st.markdown('<p class="section-header">📋 Column Definitions</p>', unsafe_allow_html=True)

# Apply filters
cat_filter = st.session_state["cat_filter"]
filtered = DICTIONARY
if search:
    search_lower = search.lower()
    filtered = [d for d in filtered if
                search_lower in d[0].lower() or
                search_lower in d[1].lower() or
                search_lower in d[4].lower()]
if cat_filter != "All":
    filtered = [d for d in filtered if d[3] == cat_filter]

if not filtered:
    st.info("No columns match your search.")
else:
    # Build display dataframe
    df_dict = pd.DataFrame(filtered, columns=[
        "Column", "Display Name", "Data Type", "Category",
        "Description", "Business Rules", "Example Value"
    ])

    # Render each row as a styled card
    for _, row in df_dict.iterrows():
        color = CAT_COLORS.get(row["Category"], "#888888")
        with st.container():
            st.markdown(
                f"""
                <div style="border-left: 4px solid {color}; padding: 12px 16px;
                            margin-bottom: 8px; border-radius: 4px;
                            background-color: rgba(255,255,255,0.03);">
                    <div style="display:flex; align-items:center; gap:10px; margin-bottom:4px;">
                        <code style="font-size:1rem; color:{color};">{row['Column']}</code>
                        <span style="color:#aaa; font-size:0.85rem;">{row['Display Name']}</span>
                        <span class="dict-badge" style="background-color:{color}22; color:{color};
                              border:1px solid {color}; font-size:0.7rem; padding:1px 8px;
                              border-radius:10px;">{row['Category']}</span>
                        <code style="font-size:0.75rem; color:#888;">{row['Data Type']}</code>
                    </div>
                    <div style="color:#ddd; margin-bottom:4px;">{row['Description']}</div>
                    <div style="color:#aaa; font-size:0.85rem;">
                        <b>Business Rule:</b> {row['Business Rules']}
                    </div>
                    <div style="color:#888; font-size:0.8rem; margin-top:2px;">
                        <b>Example:</b> {row['Example Value']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

st.markdown("---")

# ── Live Data Stats ────────────────────────────────────────
st.markdown('<p class="section-header">📊 Live Data Stats</p>', unsafe_allow_html=True)
st.caption("Current values pulled directly from the Railway database")

stats_rows, _ = query("""
    SELECT
        COUNT(*)                              AS total_rows,
        COUNT(DISTINCT order_id)              AS unique_orders,
        COUNT(DISTINCT customer_id)           AS unique_customers,
        COUNT(DISTINCT product_id)            AS unique_products,
        COUNT(DISTINCT state)                 AS unique_states,
        COUNT(DISTINCT category)              AS categories,
        COUNT(DISTINCT sub_category)          AS sub_categories,
        MIN(order_date)                       AS earliest_order,
        MAX(order_date)                       AS latest_order,
        ROUND(SUM(sales), 2)                  AS total_revenue,
        ROUND(SUM(profit), 2)                 AS total_profit,
        ROUND(AVG(discount) * 100, 1)         AS avg_discount_pct,
        SUM(CASE WHEN profit < 0 THEN 1 END)  AS negative_profit_rows
    FROM orders
""")

if stats_rows:
    s = stats_rows[0]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Rows",        f"{s[0]:,}")
    col2.metric("Unique Orders",     f"{s[1]:,}")
    col3.metric("Unique Customers",  f"{s[2]:,}")
    col4.metric("Unique Products",   f"{s[3]:,}")

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("States",            f"{s[4]}")
    col6.metric("Categories",        f"{s[5]}")
    col7.metric("Sub-Categories",    f"{s[6]}")
    col8.metric("Negative Profit Rows", f"{s[12]:,}")

    col9, col10, col11, col12 = st.columns(4)
    col9.metric("Earliest Order",    str(s[7]))
    col10.metric("Latest Order",     str(s[8]))
    col11.metric("Total Revenue",    f"${s[9]:,.0f}")
    col12.metric("Avg Discount",     f"{s[11]}%")

st.markdown("---")

# ── Source Info ────────────────────────────────────────────
st.markdown('<p class="section-header">📦 Data Source</p>', unsafe_allow_html=True)

st.markdown("""
| Field | Value |
|---|---|
| **Dataset** | Global Superstore (Sample - Superstore.csv) |
| **Source** | Kaggle |
| **Raw File** | `C:\\Scripts\\bizpulse\\data\\superstore.csv` |
| **File Size** | 2.28 MB |
| **Raw Rows** | 9,994 |
| **Raw Columns** | 27 (after ETL cleaning) |
| **Database** | Railway MySQL — `zephyr.proxy.rlwy.net:14548` |
| **Table** | `orders` |
| **ETL Script** | `utils/etl.py` |
| **Last Loaded** | Via ETL pipeline (Admin page) |
""")