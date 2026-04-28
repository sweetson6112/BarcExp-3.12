"""
app.py  — BarcExp 3.12 main entry point
Run with: streamlit run app.py
"""
import streamlit as st
from utils.supabase_client import get_supabase

# ── Page config (must be first Streamlit call) ──────────────────────────────
st.set_page_config(
    page_title="BarcExp 3.12",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Sidebar branding */
[data-testid="stSidebar"] > div:first-child {
    background: linear-gradient(180deg, #0f172a 0%, #1e3a5f 100%);
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stRadio label { color: #94a3b8 !important; }
.sidebar-logo {
    text-align: center; padding: 1rem 0.5rem 0.5rem;
    border-bottom: 1px solid #334155; margin-bottom: 1rem;
}
.sidebar-logo h2 { color: #38bdf8 !important; font-size: 1.6rem; margin:0; }
.sidebar-logo p  { color: #94a3b8 !important; font-size: 0.75rem; margin:0; }

/* Cards */
.metric-card {
    background: white; border-radius: 12px;
    padding: 1.2rem 1.5rem; border: 1px solid #e2e8f0;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.metric-card h3 { font-size: 0.85rem; color: #64748b; margin:0 0 0.3rem; }
.metric-card .value { font-size: 2rem; font-weight: 700; color: #1e293b; }

/* Status badges */
.badge-open   { background:#dbeafe;color:#1d4ed8;padding:3px 10px;border-radius:20px;font-size:0.78rem;font-weight:600;}
.badge-closed { background:#dcfce7;color:#166534;padding:3px 10px;border-radius:20px;font-size:0.78rem;font-weight:600;}

/* Scan result box */
.scan-result {
    background: #f0fdf4; border: 2px solid #16a34a;
    border-radius: 8px; padding: 1rem; margin: 0.5rem 0;
}
.scan-result-new {
    background: #fff7ed; border: 2px solid #ea580c;
    border-radius: 8px; padding: 1rem; margin: 0.5rem 0;
}
</style>
""", unsafe_allow_html=True)

# ── Session init ─────────────────────────────────────────────────────────────
if "user_profile" not in st.session_state:
    st.session_state.user_profile = None
if "current_doc" not in st.session_state:
    st.session_state.current_doc = None

# ── Auth check ───────────────────────────────────────────────────────────────
supabase = get_supabase()

# Sidebar
with st.sidebar:
    st.markdown("""
    <div class="sidebar-logo">
        <h2>📦 BarcExp</h2>
        <p>v3.12 · Barcode & Expiry Capture</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.user_profile:
        u = st.session_state.user_profile
        st.markdown(f"👤 **{u.get('full_name', u.get('email','User'))}**")
        st.caption(f"Role: {u.get('role','operator').title()}")
        st.divider()

        nav = st.radio("Navigation", [
            "🏠 Dashboard",
            "📋 New Transaction",
            "🔍 Scan Items",
            "📊 Reports",
            "⚙️ Master Data",
            "👤 Profile",
        ], label_visibility="collapsed")

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            supabase.auth.sign_out()
            st.session_state.user_profile = None
            st.session_state.current_doc = None
            st.rerun()
    else:
        nav = "🔐 Login"

# ── Page routing ─────────────────────────────────────────────────────────────
if nav == "🔐 Login" or not st.session_state.user_profile:
    from pages.login import render
    render()

elif nav == "🏠 Dashboard":
    from pages.dashboard import render
    render()

elif nav == "📋 New Transaction":
    from pages.new_transaction import render
    render()

elif nav == "🔍 Scan Items":
    from pages.scan_items import render
    render()

elif nav == "📊 Reports":
    from pages.reports import render
    render()

elif nav == "⚙️ Master Data":
    from pages.master_data import render
    render()

elif nav == "👤 Profile":
    from pages.profile import render
    render()
