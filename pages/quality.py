import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import query, write
from utils.quality import (
    check_missing_values,
    check_duplicates,
    check_negative_sales,
    check_date_logic,
    check_outliers,
    check_discounts,
)

# ── Page Config ───────────────────────────────────────────
st.set_page_config(
    page_title="BizPulse | Data Quality",
    page_icon="🛡️",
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

# ── Persist run-history table ──────────────────────────────
write("""
    CREATE TABLE IF NOT EXISTS quality_runs (
        id               INT AUTO_INCREMENT PRIMARY KEY,
        run_at           DATETIME NOT NULL,
        quality_score    TINYINT  NOT NULL,
        total_rows       INT      NOT NULL,
        missing_count    INT      DEFAULT 0,
        dup_count        INT      DEFAULT 0,
        neg_sales_count  INT      DEFAULT 0,
        date_err_count   INT      DEFAULT 0,
        outlier_count    INT      DEFAULT 0,
        discount_count   INT      DEFAULT 0
    )
""")

# ── Page Header ────────────────────────────────────────────
st.title("🛡️ Data Quality Dashboard")
st.caption("Automated validation across 6 quality dimensions — refreshed on every page load")
st.markdown("---")

# ── Run All Checks ─────────────────────────────────────────
report_time = datetime.now()

with st.spinner("Running quality checks against the database…"):
    df_missing, missing_count = check_missing_values()
    df_dups,    dup_count     = check_duplicates()
    df_neg,     neg_count     = check_negative_sales()
    df_dates,   date_count    = check_date_logic()
    df_out,     out_count     = check_outliers()
    df_disc,    disc_count    = check_discounts()

# Data range
meta_rows, _ = query("SELECT COUNT(*), MIN(order_date), MAX(order_date) FROM orders")
total_rows = meta_rows[0][0] if meta_rows else 0
data_min   = meta_rows[0][1] if meta_rows else "N/A"
data_max   = meta_rows[0][2] if meta_rows else "N/A"

# ── Score Calculation ──────────────────────────────────────
score = 100
ded_missing  = min(20, missing_count)          if missing_count > 0 else 0
ded_dup      = min(20, dup_count * 2)          if dup_count     > 0 else 0
ded_neg      = min(20, neg_count * 2)          if neg_count     > 0 else 0
ded_date     = min(20, date_count * 2)         if date_count    > 0 else 0
ded_disc     = min(20, disc_count * 2)         if disc_count    > 0 else 0

score = max(0, 100 - ded_missing - ded_dup - ded_neg - ded_date - ded_disc)

if score >= 90:
    score_color = "#2ecc71"
    score_label = "Excellent"
    score_icon  = "✅"
elif score >= 75:
    score_color = "#f1c40f"
    score_label = "Good"
    score_icon  = "⚠️"
else:
    score_color = "#e74c3c"
    score_label = "Needs Attention"
    score_icon  = "❌"

total_issues  = missing_count + dup_count + neg_count + date_count + disc_count
checks_passed = sum(1 for c in [missing_count, dup_count, neg_count, date_count, disc_count] if c == 0)

# ── Score Card + KPIs ──────────────────────────────────────
col_score, col_issues, col_passed, col_rows, col_time = st.columns(5)

with col_score:
    st.markdown(f"""
        <div style="background:rgba(255,255,255,0.04); border-radius:12px; padding:22px 12px;
                    text-align:center; border:2px solid {score_color};">
            <div style="font-size:0.8rem; color:#aaa; margin-bottom:4px; letter-spacing:0.05em;">
                QUALITY SCORE
            </div>
            <div style="font-size:3rem; font-weight:700; color:{score_color}; line-height:1.1;">
                {score}
            </div>
            <div style="font-size:0.75rem; color:#888;">/ 100</div>
            <div style="font-size:0.9rem; color:{score_color}; margin-top:6px;">
                {score_icon} {score_label}
            </div>
        </div>
    """, unsafe_allow_html=True)

col_issues.metric("🚨 Total Issues",    f"{total_issues:,}")
col_passed.metric("✅ Checks Passed",   f"{checks_passed} / 5")
col_rows.metric("📋 Total Rows",        f"{total_rows:,}")
col_time.metric("🕐 Report Generated",  report_time.strftime("%Y-%m-%d %H:%M"))

st.markdown("---")

# ── Data Coverage ──────────────────────────────────────────
st.markdown('<p class="section-header">📅 Data Coverage</p>', unsafe_allow_html=True)
c1, c2, c3 = st.columns(3)
c1.metric("Earliest Order", str(data_min))
c2.metric("Latest Order",   str(data_max))
c3.metric("Date Span",
    f"{(data_max - data_min).days:,} days" if hasattr(data_max, "year") and hasattr(data_min, "year") else "—"
)

st.markdown("---")

# ── Check Summary Table ────────────────────────────────────
st.markdown('<p class="section-header">📋 Check Summary</p>', unsafe_allow_html=True)

CHECKS = [
    ("1️⃣ Missing Values",    missing_count, ded_missing, "Critical — missing fields skew every downstream metric"),
    ("2️⃣ Duplicate Orders",  dup_count,     ded_dup,     "Critical — duplicate order IDs inflate revenue totals"),
    ("3️⃣ Negative Sales",    neg_count,     ded_neg,     "Critical — sales values must always be positive"),
    ("4️⃣ Date Logic Errors", date_count,    ded_date,    "Critical — ship_date before order_date is impossible"),
    ("5️⃣ Sales Outliers",    out_count,     0,           "Informational — sales > 3× average; no score penalty"),
    ("6️⃣ Invalid Discounts", disc_count,    ded_disc,    "Critical — discount must fall between 0.00 and 1.00"),
]

summary_data = []
for name, count, ded, note in CHECKS:
    if name == "5️⃣ Sales Outliers":
        status = "ℹ️ Info" if count > 0 else "✅ Pass"
    elif count == 0:
        status = "✅ Pass"
    else:
        status = "❌ Fail"

    summary_data.append({
        "Check":        name,
        "Status":       status,
        "Issues Found": count,
        "Score Impact": f"−{ded} pts" if ded > 0 else "—",
        "Note":         note,
    })
st.dataframe(pd.DataFrame(summary_data), use_container_width=True, hide_index=True)

st.caption("ℹ️ **Note:** The 20 Duplicate Orders and 20 Sales Outliers are two separate, unrelated findings that happen to share the same count. Duplicate Orders failed the check and impacted the quality score. Sales Outliers are flagged for manual review only and carry no score penalty.")

st.markdown("---")

# ── Detailed Error Reports ─────────────────────────────────
st.markdown('<p class="section-header">🔍 Detailed Error Reports</p>', unsafe_allow_html=True)

def _check_label(name, count, info=False):
    if info:
        return f"{name} — {'ℹ️ ' + str(count) + ' detected' if count > 0 else '✅ None detected'}"
    return f"{name} — {'✅ No issues' if count == 0 else '❌ ' + str(count) + ' found'}"

with st.expander(_check_label("1️⃣ Missing Values", missing_count), expanded=missing_count > 0):
    if missing_count == 0:
        st.success("All key columns are fully populated. No missing values detected.")
    else:
        st.warning(f"**{missing_count} missing value(s)** detected across key columns.")
        st.caption("Missing value counts per column:")
        if df_missing is not None:
            st.dataframe(df_missing, use_container_width=True, hide_index=True)

with st.expander(_check_label("2️⃣ Duplicate Orders", dup_count), expanded=dup_count > 0):
    if dup_count == 0:
        st.success("No duplicate order IDs found. Each order_id is unique.")
    else:
        st.warning(f"**{dup_count} order ID(s)** appear more than once in the database.")
        st.caption("Showing up to 20 most-duplicated orders:")
        st.dataframe(df_dups, use_container_width=True, hide_index=True)

with st.expander(_check_label("3️⃣ Negative Sales", neg_count), expanded=neg_count > 0):
    if neg_count == 0:
        st.success("All sales values are positive. No data entry errors detected.")
    else:
        st.warning(f"**{neg_count} order(s)** have a negative sales amount.")
        st.caption("Showing up to 20 records:")
        st.dataframe(df_neg, use_container_width=True, hide_index=True)

with st.expander(_check_label("4️⃣ Date Logic Errors", date_count), expanded=date_count > 0):
    if date_count == 0:
        st.success("All ship dates fall on or after their order dates.")
    else:
        st.warning(f"**{date_count} order(s)** have a ship_date earlier than the order_date.")
        st.caption("Showing up to 20 records:")
        st.dataframe(df_dates, use_container_width=True, hide_index=True)

with st.expander(_check_label("5️⃣ Sales Outliers", out_count, info=True), expanded=False):
    if out_count == 0:
        st.success("No statistical outliers detected (threshold: 3× average sales).")
    else:
        st.info(
            f"**{out_count} order(s)** have sales more than 3× the dataset average. "
            "These may be legitimate large orders — review manually. No score penalty applied."
        )
        st.caption("Showing up to 20 records:")
        st.dataframe(df_out, use_container_width=True, hide_index=True)

with st.expander(_check_label("6️⃣ Invalid Discounts", disc_count), expanded=disc_count > 0):
    if disc_count == 0:
        st.success("All discount values are within the valid range (0.00 – 1.00).")
    else:
        st.warning(f"**{disc_count} order(s)** have a discount value outside 0.00 – 1.00.")
        st.caption("Showing up to 20 records:")
        st.dataframe(df_disc, use_container_width=True, hide_index=True)

st.markdown("---")

# ── Save + Report History ──────────────────────────────────
st.markdown('<p class="section-header">💾 Report History</p>', unsafe_allow_html=True)

if st.button("💾 Save This Report to History", type="primary"):
    write("""
        INSERT INTO quality_runs
            (run_at, quality_score, total_rows, missing_count, dup_count,
             neg_sales_count, date_err_count, outlier_count, discount_count)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        report_time, score, total_rows,
        missing_count, dup_count, neg_count,
        date_count, out_count, disc_count,
    ))
    st.success(
        f"Report saved — Score **{score}/100** ({score_label}) "
        f"at {report_time.strftime('%Y-%m-%d %H:%M')}"
    )

# Show history
hist_rows, _ = query("""
    SELECT
        run_at,
        quality_score,
        total_rows,
        missing_count,
        dup_count,
        neg_sales_count,
        date_err_count,
        outlier_count,
        discount_count
    FROM quality_runs
    ORDER BY run_at DESC
    LIMIT 25
""")

if hist_rows:
    df_hist = pd.DataFrame(hist_rows, columns=[
        "Run At", "Score", "Total Rows",
        "Missing", "Duplicates", "Neg. Sales",
        "Date Errors", "Outliers", "Bad Discounts",
    ])
    st.caption(f"Showing the last {len(df_hist)} saved report(s)")
    st.dataframe(df_hist, use_container_width=True, hide_index=True)
else:
    st.info("No saved reports yet — click **Save This Report to History** above to start tracking runs.")
