"""
pages/dashboard.py — Home dashboard
"""
import streamlit as st
from utils.supabase_client import get_supabase, require_auth


def render():
    user = require_auth()
    supabase = get_supabase()

    st.markdown("## 🏠 Dashboard")
    st.markdown(f"Welcome back, **{user.get('full_name', user.get('email'))}** 👋")
    st.divider()

    # ── Metric cards ─────────────────────────────────────────────────────────
    try:
        docs_res   = supabase.table("documents").select("id,status").execute()
        items_res  = supabase.table("line_items").select("id").execute()
        expiry_res = supabase.table("expiry_details").select("id").execute()
        master_res = supabase.table("barcode_master").select("id").execute()

        total_docs    = len(docs_res.data) if docs_res.data else 0
        open_docs     = sum(1 for d in (docs_res.data or []) if d.get("status") == "open")
        total_items   = len(items_res.data) if items_res.data else 0
        total_expiry  = len(expiry_res.data) if expiry_res.data else 0
        master_count  = len(master_res.data) if master_res.data else 0
    except Exception:
        total_docs = open_docs = total_items = total_expiry = master_count = 0

    c1, c2, c3, c4, c5 = st.columns(5)
    def card(col, icon, title, value, color="#1e293b"):
        col.markdown(f"""
        <div class="metric-card">
            <h3>{icon} {title}</h3>
            <div class="value" style="color:{color};">{value}</div>
        </div>
        """, unsafe_allow_html=True)

    card(c1, "📄", "Total Documents", total_docs)
    card(c2, "🔓", "Open Documents", open_docs, "#d97706")
    card(c3, "📦", "Total Line Items", total_items, "#1d4ed8")
    card(c4, "📅", "Expiry Records", total_expiry, "#7c3aed")
    card(c5, "🗂️", "Barcode Master", master_count, "#059669")

    st.divider()

    # ── Recent documents ──────────────────────────────────────────────────────
    st.markdown("### 📋 Recent Documents")
    try:
        recent = supabase.table("documents") \
            .select("document_number,invoice_number,file_number,created_at,status,actual_line_count") \
            .order("created_at", desc=True).limit(10).execute()

        if recent.data:
            import pandas as pd
            df = pd.DataFrame(recent.data)
            df["created_at"] = pd.to_datetime(df["created_at"]).dt.strftime("%d-%b-%Y %H:%M")
            df.columns = ["Doc Number", "Invoice No", "File No", "Created At", "Status", "Lines"]

            # Color status
            def fmt_status(s):
                if s == "open":
                    return "🟡 Open"
                return "🟢 Completed"
            df["Status"] = df["Status"].apply(fmt_status)

            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No documents yet. Click **📋 New Transaction** to get started.")
    except Exception as e:
        st.warning(f"Could not load recent documents: {e}")

    # ── Quick actions ─────────────────────────────────────────────────────────
    st.divider()
    st.markdown("### ⚡ Quick Actions")
    qa1, qa2, qa3 = st.columns(3)
    with qa1:
        if st.button("➕ New Transaction", use_container_width=True, type="primary"):
            st.session_state["_nav_override"] = "📋 New Transaction"
            st.rerun()
    with qa2:
        if st.button("📤 Upload Barcode Master", use_container_width=True):
            st.session_state["_nav_override"] = "⚙️ Master Data"
            st.rerun()
    with qa3:
        if st.button("📊 View Reports", use_container_width=True):
            st.session_state["_nav_override"] = "📊 Reports"
            st.rerun()
