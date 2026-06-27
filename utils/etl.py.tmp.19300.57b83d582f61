import pandas as pd
import streamlit as st
from utils.db import get_connection, write

RAW_DATA_PATH = r"C:\Scripts\bizpulse\data\superstore.csv"


def extract():
    try:
        df = pd.read_csv(RAW_DATA_PATH, encoding='latin1', on_bad_lines='skip')
        st.success(f"Extracted {len(df):,} rows from superstore.csv")
        return df
    except Exception as e:
        st.error(f"Extract failed: {e}")
        return None


def transform(df):
    df = df.rename(columns={df.columns[0]: 'record_count'} if df.columns[0] != 'record_count' else {})

    df.columns = (
        df.columns
        .str.replace('.', '_', regex=False)
        .str.replace(' ', '_', regex=False)
        .str.replace('-', '_', regex=False)
        .str.lower()
    )
    st.success("Fixed column names")

    for col in ['order_date', 'ship_date']:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce')
    st.success("Converted date columns")

    for col in ['sales', 'profit', 'discount']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').astype(float)
    st.success("Converted numeric columns")

    if 'market2' in df.columns:
        df = df.drop(columns=['market2'])
        st.success("Dropped market2 column")

    df = df.drop_duplicates()
    st.success(f"Dropped duplicates — {len(df):,} rows remaining")

    df = df.fillna({
        col: 0 if df[col].dtype in ['float64', 'int64'] else ''
        for col in df.columns
    })
    st.success("Filled missing values")

    return df


def load(df):
    conn = get_connection()
    if conn is None:
        st.error("No database connection — load aborted")
        return False

    try:
        if not conn.open:
            conn.ping(reconnect=True)

        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                row_id         INT,
                order_id       VARCHAR(50),
                order_date     DATE,
                ship_date      DATE,
                ship_mode      VARCHAR(50),
                customer_id    VARCHAR(50),
                customer_name  VARCHAR(100),
                segment        VARCHAR(50),
                city           VARCHAR(100),
                state          VARCHAR(100),
                country        VARCHAR(100),
                postal_code    VARCHAR(20),
                region         VARCHAR(50),
                market         VARCHAR(50),
                product_id     VARCHAR(50),
                product_name   VARCHAR(255),
                category       VARCHAR(50),
                sub_category   VARCHAR(50),
                sales          DECIMAL(10,2),
                quantity       INT,
                discount       DECIMAL(5,2),
                profit         DECIMAL(10,2),
                shipping_cost  DECIMAL(10,2),
                order_priority VARCHAR(50),
                year           INT,
                weeknum        INT,
                record_count   INT
            )
        """)

        cur.execute("DELETE FROM orders")

        cols = ', '.join(f'`{c}`' for c in df.columns)
        placeholders = ', '.join(['%s'] * len(df.columns))
        sql = f"INSERT INTO orders ({cols}) VALUES ({placeholders})"

        rows = [tuple(row) for row in df.itertuples(index=False, name=None)]
        cur.executemany(sql, rows)
        conn.commit()
        cur.close()

        st.success(f"Loaded {len(rows):,} rows into orders table")
        return True

    except Exception as e:
        conn.rollback()
        st.error(f"Load failed: {e}")
        return False


def run_etl():
    st.markdown("## Running ETL Pipeline")
    st.markdown("---")

    st.markdown("### Step 1 — Extract")
    df = extract()
    if df is None:
        return False

    st.markdown("### Step 2 — Transform")
    df = transform(df)
    if df is None:
        return False

    st.markdown("### Step 3 — Load")
    success = load(df)
    if success:
        st.balloons()
        st.success("ETL Pipeline complete!")
    return success
