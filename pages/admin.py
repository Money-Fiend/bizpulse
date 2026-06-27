# ─────────────────────────────────────────────
# BizPulse — Admin Page
# Runs ETL pipeline and manages data
# ─────────────────────────────────────────────
#Password: bizpulse_admin
import streamlit as st
from utils.etl import run_etl
from utils.quality import run_quality_report

st.set_page_config(
    page_title="BizPulse Admin",
    page_icon="🔧",
    layout="wide"
)

# ── Admin Password Gate ───────────────────────
if not st.session_state.get("admin_auth"):
    st.title("🔧 Admin Panel")
    st.markdown("---")
    pw = st.text_input("Enter Admin Password", type="password")
    if st.button("Unlock", type="primary"):
        if pw == "bizpulse_admin":
            st.session_state["admin_auth"] = True
            st.rerun()
        else:
            st.error("❌ Wrong password")
    st.stop()

# ── Admin Content ─────────────────────────────
st.title("🔧 Admin Panel")
st.markdown("---")

if st.button("🔒 Lock Admin"):
    st.session_state.pop("admin_auth", None)
    st.rerun()

# ── ETL Section ───────────────────────────────
st.markdown("### 🔄 ETL Pipeline")
st.markdown("Click below to extract, transform and load the Superstore data into MySQL")

if st.button("▶️ Run ETL Pipeline", type="primary", use_container_width=True):
    run_etl()

st.markdown("---")

# ── Data Quality Section ──────────────────────
st.markdown("### 🔍 Data Quality Report")
if st.button("Run Quality Report", use_container_width=True):
    run_quality_report()