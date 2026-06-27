import streamlit as st
import pandas as pd
import io
from utils.db import query

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="BizPulse | Export",
    page_icon="📤",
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
    </style>
""", unsafe_allow_html=True)

# ── Page Header ────────────────────────────────────────────
st.title("📤 Export Data")
st.caption("Filter, preview, and download orders as a formatted Excel file")
st.markdown("---")

# ── Sidebar Filters ────────────────────────────────────────
st.sidebar.header("🔧 Filters")

# Year filter
year_rows, _ = query("SELECT DISTINCT YEAR(order_date) AS year FROM orders ORDER BY year")
years = [r[0] for r in year_rows] if year_rows else []
all_years = ["All Years"] + [str(y) for y in years]
selected_year = st.sidebar.selectbox("Year", all_years)

# Month filter
month_names = {
    1: "January", 2: "February", 3: "March", 4: "April",
    5: "May", 6: "June", 7: "July", 8: "August",
    9: "September", 10: "October", 11: "November", 12: "December"
}
if selected_year != "All Years":
    month_rows, _ = query(f"""
        SELECT DISTINCT MONTH(order_date) AS m FROM orders
        WHERE YEAR(order_date) = {selected_year} ORDER BY m
    """)
else:
    month_rows, _ = query("SELECT DISTINCT MONTH(order_date) AS m FROM orders ORDER BY m")

available_months = [r[0] for r in month_rows] if month_rows else []
all_months = ["All Months"] + [month_names[m] for m in available_months]
selected_month = st.sidebar.selectbox("Month", all_months)

# Region filter
region_rows, _ = query("SELECT DISTINCT region FROM orders ORDER BY region")
regions = [r[0] for r in region_rows] if region_rows else []
all_regions = ["All Regions"] + regions
selected_region = st.sidebar.selectbox("Region", all_regions)

# Category filter
cat_rows, _ = query("SELECT DISTINCT category FROM orders ORDER BY category")
categories = [r[0] for r in cat_rows] if cat_rows else []
all_cats = ["All Categories"] + categories
selected_cat = st.sidebar.selectbox("Category", all_cats)

# Segment filter
seg_rows, _ = query("SELECT DISTINCT segment FROM orders ORDER BY segment")
segments = [r[0] for r in seg_rows] if seg_rows else []
all_segs = ["All Segments"] + segments
selected_seg = st.sidebar.selectbox("Segment", all_segs)

# Build WHERE clause
month_num = {v: k for k, v in month_names.items()}
conditions = []
if selected_year != "All Years":
    conditions.append(f"YEAR(order_date) = {selected_year}")
if selected_month != "All Months":
    conditions.append(f"MONTH(order_date) = {month_num[selected_month]}")
if selected_region != "All Regions":
    conditions.append(f"region = '{selected_region}'")
if selected_cat != "All Categories":
    conditions.append(f"category = '{selected_cat}'")
if selected_seg != "All Segments":
    conditions.append(f"segment = '{selected_seg}'")

where = "WHERE " + " AND ".join(conditions) if conditions else ""

# ── Column Selector ────────────────────────────────────────
st.markdown('<p class="section-header">📋 Choose Columns to Export</p>', unsafe_allow_html=True)

all_columns = {
    "Order ID":        "order_id",
    "Order Date":      "order_date",
    "Ship Date":       "ship_date",
    "Ship Mode":       "ship_mode",
    "Customer ID":     "customer_id",
    "Customer Name":   "customer_name",
    "Segment":         "segment",
    "City":            "city",
    "State":           "state",
    "Region":          "region",
    "Category":        "category",
    "Sub-Category":    "sub_category",
    "Product Name":    "product_name",
    "Sales":           "ROUND(sales, 2)",
    "Quantity":        "quantity",
    "Discount":        "ROUND(discount, 2)",
    "Profit":          "ROUND(profit, 2)",
    "Shipping Cost":   "ROUND(shipping_cost, 2)",
    "Order Priority":  "order_priority",
}

selected_cols = st.multiselect(
    "Select columns to include in export",
    options=list(all_columns.keys()),
    default=["Order ID", "Order Date", "Customer Name", "Category",
             "Sub-Category", "Region", "Sales", "Quantity", "Profit"]
)

if not selected_cols:
    st.warning("Please select at least one column.")
    st.stop()

# Build SQL SELECT clause
sql_cols = ", ".join([f"{all_columns[c]} AS `{c}`" for c in selected_cols])

st.markdown("---")

# ── Preview Table ──────────────────────────────────────────
st.markdown('<p class="section-header">🔍 Data Preview</p>', unsafe_allow_html=True)

preview_rows, _ = query(f"""
    SELECT {sql_cols}
    FROM orders
    {where}
    ORDER BY order_date DESC
    LIMIT 100
""")

# Full count
count_rows, _ = query(f"SELECT COUNT(*) FROM orders {where}")
total_count = count_rows[0][0] if count_rows else 0

if preview_rows:
    df_preview = pd.DataFrame(preview_rows, columns=selected_cols)
    st.caption(f"Previewing top 100 of **{total_count:,}** rows matching your filters")
    st.dataframe(df_preview, use_container_width=True, hide_index=True)
else:
    st.info("No data found for the selected filters.")
    st.stop()

st.markdown("---")

# ── Export Section ─────────────────────────────────────────
st.markdown('<p class="section-header">⬇️ Download</p>', unsafe_allow_html=True)

col1, col2 = st.columns([2, 1])

with col1:
    export_limit = st.radio(
        "How many rows to export?",
        options=["Top 500 rows", "Top 1,000 rows", "All rows"],
        horizontal=True
    )

with col2:
    filename = st.text_input("File name", value="bizpulse_export")

# Map limit choice to SQL
limit_map = {
    "Top 500 rows":   "LIMIT 500",
    "Top 1,000 rows": "LIMIT 1000",
    "All rows":       ""
}
limit_sql = limit_map[export_limit]

if st.button("🔄 Generate Excel File", use_container_width=True):
    with st.spinner("Pulling data and building Excel file..."):

        # Fetch full export data
        export_rows, _ = query(f"""
            SELECT {sql_cols}
            FROM orders
            {where}
            ORDER BY order_date DESC
            {limit_sql}
        """)

        if export_rows:
            df_export = pd.DataFrame(export_rows, columns=selected_cols)

            # Build Excel file in memory using openpyxl
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            wb = Workbook()
            ws = wb.active
            ws.title = "Orders"

            # Header style
            header_font    = Font(bold=True, color="FFFFFF", size=11)
            header_fill    = PatternFill("solid", start_color="1a6b5e")
            header_align   = Alignment(horizontal="center", vertical="center")
            thin_border    = Border(
                bottom=Side(style="thin", color="CCCCCC")
            )

            # Write headers
            for col_idx, col_name in enumerate(df_export.columns, start=1):
                cell = ws.cell(row=1, column=col_idx, value=col_name)
                cell.font    = header_font
                cell.fill    = header_fill
                cell.alignment = header_align

            # Write data rows
            money_cols = {"Sales", "Profit", "Shipping Cost", "Discount"}
            for row_idx, row in enumerate(df_export.itertuples(index=False), start=2):
                for col_idx, (col_name, value) in enumerate(zip(df_export.columns, row), start=1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = thin_border
                    # Format money columns
                    if col_name in money_cols:
                        cell.number_format = '#,##0.00'
                    # Alternate row shading
                    if row_idx % 2 == 0:
                        cell.fill = PatternFill("solid", start_color="F2F2F2")

            # Auto-fit column widths
            for col_idx, col_name in enumerate(df_export.columns, start=1):
                max_len = max(
                    len(str(col_name)),
                    df_export.iloc[:, col_idx - 1].astype(str).str.len().max()
                )
                ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 40)

            # Freeze top row
            ws.freeze_panes = "A2"

            # Add summary sheet
            ws_summary = wb.create_sheet("Summary")
            ws_summary["A1"] = "BizPulse Export Summary"
            ws_summary["A1"].font = Font(bold=True, size=14)

            summary_data = [
                ("Export Date",    pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")),
                ("Total Rows",     len(df_export)),
                ("Year Filter",    selected_year),
                ("Month Filter",   selected_month),
                ("Region Filter",  selected_region),
                ("Category Filter",selected_cat),
                ("Segment Filter", selected_seg),
            ]
            for i, (label, value) in enumerate(summary_data, start=3):
                ws_summary.cell(row=i, column=1, value=label).font = Font(bold=True)
                ws_summary.cell(row=i, column=2, value=str(value))

            ws_summary.column_dimensions["A"].width = 20
            ws_summary.column_dimensions["B"].width = 30

            # Save to buffer
            buffer = io.BytesIO()
            wb.save(buffer)
            buffer.seek(0)

            st.success(f"✅ {len(df_export):,} rows ready for download!")
            st.download_button(
                label="⬇️ Download Excel File",
                data=buffer,
                file_name=f"{filename}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        else:
            st.warning("No data to export for the selected filters.")