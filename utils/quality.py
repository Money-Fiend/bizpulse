# ─────────────────────────────────────────────
# BizPulse — Data Quality Checks
# Automated validation rules for our data
#
# This file:
# 1. Checks for missing values
# 2. Checks for duplicates
# 3. Checks for outliers
# 4. Checks date logic
# 5. Checks for negative values
# 6. Generates a quality score
# ─────────────────────────────────────────────

import pandas as pd              # data manipulation
import streamlit as st           # UI display
from utils.db import query       # database queries


# ═══════════════════════════════════════════
# CHECK 1 — MISSING VALUES
# Are there any empty fields in the database?
# ═══════════════════════════════════════════

def check_missing_values():
    """
    Counts NULL/empty values in each column.
    
    Why this matters:
    → Missing data leads to wrong analysis
    → Interviewers love seeing you catch this
    → All 7 target jobs mention data quality
    """
    rows, cols = query("""
        SELECT 
            SUM(CASE WHEN order_id       IS NULL THEN 1 ELSE 0 END) AS missing_order_id,
            SUM(CASE WHEN customer_name  IS NULL THEN 1 ELSE 0 END) AS missing_customer,
            SUM(CASE WHEN order_date     IS NULL THEN 1 ELSE 0 END) AS missing_order_date,
            SUM(CASE WHEN sales          IS NULL THEN 1 ELSE 0 END) AS missing_sales,
            SUM(CASE WHEN profit         IS NULL THEN 1 ELSE 0 END) AS missing_profit,
            SUM(CASE WHEN category       IS NULL THEN 1 ELSE 0 END) AS missing_category,
            SUM(CASE WHEN region         IS NULL THEN 1 ELSE 0 END) AS missing_region
        FROM orders
    """)

    if rows:
        df = pd.DataFrame(rows, columns=cols)
        total_missing = df.values.sum()
        return df, int(total_missing)
    return None, 0


# ═══════════════════════════════════════════
# CHECK 2 — DUPLICATE ORDERS
# Are any order IDs repeated?
# ═══════════════════════════════════════════

def check_duplicates():
    """
    Finds duplicate order IDs in the database.
    
    Why this matters:
    → Duplicate orders inflate revenue numbers
    → Could cause double billing
    → Critical for financial reporting accuracy
    """
    rows, cols = query("""
        SELECT 
            order_id,
            COUNT(*) AS count
        FROM orders
        GROUP BY order_id
        HAVING COUNT(*) > 1
        ORDER BY count DESC
        LIMIT 20
    """)

    if rows:
        df = pd.DataFrame(rows, columns=cols)
        return df, len(df)
    return pd.DataFrame(), 0


# ═══════════════════════════════════════════
# CHECK 3 — NEGATIVE SALES
# Are there any sales with negative values?
# ═══════════════════════════════════════════

def check_negative_sales():
    """
    Finds orders where sales amount is negative.
    
    Why this matters:
    → Sales should never be negative
    → Could indicate data entry errors
    → Affects revenue calculations
    """
    rows, cols = query("""
        SELECT 
            order_id,
            customer_name,
            product_name,
            sales,
            profit
        FROM orders
        WHERE sales < 0
        ORDER BY sales ASC
        LIMIT 20
    """)

    if rows:
        df = pd.DataFrame(rows, columns=cols)
        return df, len(df)
    return pd.DataFrame(), 0


# ═══════════════════════════════════════════
# CHECK 4 — DATE LOGIC
# Does ship date always come after order date?
# ═══════════════════════════════════════════

def check_date_logic():
    """
    Finds orders where ship date is before order date.
    
    Why this matters:
    → Logically impossible to ship before ordering
    → Indicates data entry errors
    → Could affect shipping time calculations
    """
    rows, cols = query("""
        SELECT 
            order_id,
            customer_name,
            order_date,
            ship_date,
            DATEDIFF(ship_date, order_date) AS days_to_ship
        FROM orders
        WHERE ship_date < order_date
        LIMIT 20
    """)

    if rows:
        df = pd.DataFrame(rows, columns=cols)
        return df, len(df)
    return pd.DataFrame(), 0


# ═══════════════════════════════════════════
# CHECK 5 — OUTLIERS
# Are there unusually high or low values?
# ═══════════════════════════════════════════

def check_outliers():
    """
    Finds statistical outliers in sales and profit.
    
    How we define outliers:
    → Values more than 3x the average
    → These could be data errors
    → Or genuinely large orders worth investigating
    
    Why this matters:
    → Outliers skew averages and charts
    → Important for accurate reporting
    """
    rows, cols = query("""
        SELECT 
            order_id,
            customer_name,
            product_name,
            sales,
            profit,
            ROUND(sales / (SELECT AVG(sales) FROM orders), 1) AS times_above_avg
        FROM orders
        WHERE sales > (SELECT AVG(sales) * 3 FROM orders)
        ORDER BY sales DESC
        LIMIT 20
    """)

    if rows:
        df = pd.DataFrame(rows, columns=cols)
        return df, len(df)
    return pd.DataFrame(), 0


# ═══════════════════════════════════════════
# CHECK 6 — DISCOUNT VALIDATION
# Are discounts between 0 and 1?
# ═══════════════════════════════════════════

def check_discounts():
    """
    Finds discounts outside valid range (0 to 1).
    
    Why this matters:
    → Discount should be 0.0 to 1.0 (0% to 100%)
    → Values outside this range are errors
    → Could affect profit calculations
    """
    rows, cols = query("""
        SELECT 
            order_id,
            customer_name,
            product_name,
            discount,
            sales
        FROM orders
        WHERE discount < 0 OR discount > 1
        LIMIT 20
    """)

    if rows:
        df = pd.DataFrame(rows, columns=cols)
        return df, len(df)
    return pd.DataFrame(), 0


# ═══════════════════════════════════════════
# QUALITY SCORE
# Calculate overall data quality percentage
# ═══════════════════════════════════════════

def calculate_quality_score():
    """
    Calculates an overall data quality score 0-100.
    
    How it works:
    → Each check has a maximum score
    → Issues reduce the score
    → 100 = perfect data quality
    → Below 80 = needs attention
    
    This is the kind of metric that
    impresses employers because it shows
    you think about data quality holistically
    """
    score = 100
    issues = []

    # Get total row count
    rows, _ = query("SELECT COUNT(*) FROM orders")
    total = rows[0][0] if rows else 1

    # Check missing values
    _, missing_count = check_missing_values()
    if missing_count > 0:
        deduction = min(20, missing_count)
        score -= deduction
        issues.append(f"Missing values: -{deduction} points")

    # Check duplicates
    _, dup_count = check_duplicates()
    if dup_count > 0:
        deduction = min(20, dup_count * 2)
        score -= deduction
        issues.append(f"Duplicate orders: -{deduction} points")

    # Check negative sales
    _, neg_count = check_negative_sales()
    if neg_count > 0:
        deduction = min(20, neg_count * 2)
        score -= deduction
        issues.append(f"Negative sales: -{deduction} points")

    # Check date logic
    _, date_count = check_date_logic()
    if date_count > 0:
        deduction = min(20, date_count * 2)
        score -= deduction
        issues.append(f"Date logic errors: -{deduction} points")

    # Check discounts
    _, disc_count = check_discounts()
    if disc_count > 0:
        deduction = min(20, disc_count * 2)
        score -= deduction
        issues.append(f"Invalid discounts: -{deduction} points")

    return max(0, score), issues


# ═══════════════════════════════════════════
# MAIN QUALITY REPORT
# Runs all checks and displays results
# ═══════════════════════════════════════════

def run_quality_report():
    """
    Runs all quality checks and displays
    a full report in the Streamlit app.
    """
    st.markdown("## 🔍 Data Quality Report")
    st.markdown("---")

    # Calculate and display quality score
    score, issues = calculate_quality_score()

    # Color code the score
    if score >= 90:
        color = "green"
        label = "Excellent"
    elif score >= 75:
        color = "orange"
        label = "Good"
    else:
        color = "red"
        label = "Needs Attention"

    st.markdown(f"""
        ### Overall Quality Score
        <h1 style='color:{color}'>{score}/100 — {label}</h1>
    """, unsafe_allow_html=True)

    if issues:
        st.warning("**Issues Found:**")
        for issue in issues:
            st.write(f"• {issue}")
    else:
        st.success("✅ No issues found!")

    st.markdown("---")

    # Check 1 — Missing Values
    st.markdown("### 1️⃣ Missing Values")
    df_missing, missing_count = check_missing_values()
    if missing_count == 0:
        st.success("✅ No missing values found")
    else:
        st.warning(f"⚠️ {missing_count} missing values found")
        st.dataframe(df_missing, use_container_width=True)

    # Check 2 — Duplicates
    st.markdown("### 2️⃣ Duplicate Orders")
    df_dups, dup_count = check_duplicates()
    if dup_count == 0:
        st.success("✅ No duplicate orders found")
    else:
        st.warning(f"⚠️ {dup_count} duplicate order IDs found")
        st.dataframe(df_dups, use_container_width=True)

    # Check 3 — Negative Sales
    st.markdown("### 3️⃣ Negative Sales")
    df_neg, neg_count = check_negative_sales()
    if neg_count == 0:
        st.success("✅ No negative sales found")
    else:
        st.warning(f"⚠️ {neg_count} orders with negative sales")
        st.dataframe(df_neg, use_container_width=True)

    # Check 4 — Date Logic
    st.markdown("### 4️⃣ Date Logic")
    df_dates, date_count = check_date_logic()
    if date_count == 0:
        st.success("✅ All ship dates are after order dates")
    else:
        st.warning(f"⚠️ {date_count} orders with invalid dates")
        st.dataframe(df_dates, use_container_width=True)

    # Check 5 — Outliers
    st.markdown("### 5️⃣ Sales Outliers")
    df_out, out_count = check_outliers()
    if out_count == 0:
        st.success("✅ No outliers found")
    else:
        st.info(f"ℹ️ {out_count} orders with unusually high sales")
        st.dataframe(df_out, use_container_width=True)

    # Check 6 — Discounts
    st.markdown("### 6️⃣ Discount Validation")
    df_disc, disc_count = check_discounts()
    if disc_count == 0:
        st.success("✅ All discounts are valid")
    else:
        st.warning(f"⚠️ {disc_count} orders with invalid discounts")
        st.dataframe(df_disc, use_container_width=True)