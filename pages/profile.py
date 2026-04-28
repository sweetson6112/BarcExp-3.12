"""
pages/profile.py — User profile management
"""
import streamlit as st
from utils.supabase_client import get_supabase, require_auth


def render():
    user = require_auth()
    supabase = get_supabase()

    st.markdown("## 👤 My Profile")
    st.divider()

    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#1a56db,#7c3aed);
                    border-radius:50%;width:100px;height:100px;
                    display:flex;align-items:center;justify-content:center;
                    font-size:3rem;margin:auto;text-align:center;">
            👤
        </div>
        <p style="text-align:center;margin-top:1rem;font-weight:600;">
            {user.get('full_name','—')}
        </p>
        <p style="text-align:center;color:#64748b;font-size:0.85rem;">
            {user.get('role','operator').title()}
        </p>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("### Update Profile")
        with st.form("profile_form"):
            full_name = st.text_input("Full Name", value=user.get("full_name", ""))
            email     = st.text_input("Email", value=user.get("email", ""), disabled=True)
            role      = st.selectbox(
                "Role",
                ["operator", "supervisor", "admin"],
                index=["operator", "supervisor", "admin"].index(user.get("role", "operator"))
            )
            submitted = st.form_submit_button("💾 Save Changes", type="primary")

        if submitted:
            try:
                supabase.table("users").update({
                    "full_name": full_name.strip(),
                    "role": role,
                }).eq("id", user["id"]).execute()

                # Update session
                st.session_state.user_profile["full_name"] = full_name.strip()
                st.session_state.user_profile["role"] = role
                st.success("✅ Profile updated successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Update failed: {e}")

    st.divider()
    st.markdown("### Account Info")
    c1, c2, c3 = st.columns(3)
    c1.metric("User ID", user.get("id", "—")[:8] + "...")
    c2.metric("Role", user.get("role", "operator").title())
    c3.metric("Email", user.get("email", "—"))
