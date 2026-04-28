"""
pages/login.py — Google OAuth login page
"""
import streamlit as st
from utils.supabase_client import get_supabase


def render():
    supabase = get_supabase()

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div style="text-align:center;padding:3rem 1rem 1rem;">
            <div style="font-size:4rem;">📦</div>
            <h1 style="color:#1e293b;font-size:2.2rem;margin:0.5rem 0 0.2rem;">BarcExp 3.12</h1>
            <p style="color:#64748b;font-size:1rem;margin:0 0 2rem;">
                Barcode & Expiry Capture System
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div style="background:white;border-radius:16px;padding:2rem;
                    border:1px solid #e2e8f0;box-shadow:0 4px 20px rgba(0,0,0,0.08);">
        """, unsafe_allow_html=True)

        st.markdown("#### Sign In to Continue")

        # ── Google OAuth button ────────────────────────────────────────────
        if st.button("🔵  Continue with Google", use_container_width=True, type="primary"):
            try:
                redirect_url = st.secrets.get("supabase", {}).get(
                    "redirect_url",
                    "http://localhost:8501"
                )
                result = supabase.auth.sign_in_with_oauth({
                    "provider": "google",
                    "options": {"redirect_to": redirect_url}
                })
                if result and result.url:
                    st.markdown(
                        f'<meta http-equiv="refresh" content="0; url={result.url}">',
                        unsafe_allow_html=True
                    )
                    st.info("Redirecting to Google login...")
            except Exception as e:
                st.error(f"OAuth error: {e}")

        st.divider()
        st.markdown("**Or sign in with Email / Password**")

        # ── Email / Password fallback ──────────────────────────────────────
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="you@example.com")
            password = st.text_input("Password", type="password")
            col_a, col_b = st.columns(2)
            with col_a:
                submitted = st.form_submit_button("Sign In", use_container_width=True, type="primary")
            with col_b:
                signup = st.form_submit_button("Sign Up", use_container_width=True)

        if submitted:
            _do_login(supabase, email, password)
        if signup:
            _do_signup(supabase, email, password)

        st.markdown("</div>", unsafe_allow_html=True)

        # Handle OAuth callback token in URL
        _handle_oauth_callback(supabase)

        st.markdown("""
        <div style="text-align:center;margin-top:1.5rem;color:#94a3b8;font-size:0.8rem;">
            Created by Sweetson Joseph · BarcExp 3.12
        </div>
        """, unsafe_allow_html=True)


def _do_login(supabase, email, password):
    if not email or not password:
        st.error("Please enter email and password.")
        return
    try:
        res = supabase.auth.sign_in_with_password({"email": email, "password": password})
        if res.user:
            _set_user_session(supabase, res.user)
            st.rerun()
        else:
            st.error("Invalid credentials.")
    except Exception as e:
        st.error(f"Login error: {e}")


def _do_signup(supabase, email, password):
    if not email or not password:
        st.error("Please enter email and password.")
        return
    if len(password) < 6:
        st.error("Password must be at least 6 characters.")
        return
    try:
        res = supabase.auth.sign_up({"email": email, "password": password})
        if res.user:
            st.success("Account created! Please check your email to confirm, then sign in.")
        else:
            st.error("Signup failed.")
    except Exception as e:
        st.error(f"Signup error: {e}")


def _handle_oauth_callback(supabase):
    """Check if we've been redirected back from Google OAuth."""
    params = st.query_params
    if "access_token" in params or "code" in params:
        try:
            session = supabase.auth.get_session()
            if session and session.user:
                _set_user_session(supabase, session.user)
                st.query_params.clear()
                st.rerun()
        except Exception:
            pass

    # Also try restoring existing session on page load
    try:
        session = supabase.auth.get_session()
        if session and session.user and not st.session_state.user_profile:
            _set_user_session(supabase, session.user)
            st.rerun()
    except Exception:
        pass


def _set_user_session(supabase, auth_user):
    """Fetch/create user profile and store in session state."""
    uid = auth_user.id
    # Upsert user record
    profile_data = {
        "id": uid,
        "email": auth_user.email,
        "full_name": (
            auth_user.user_metadata.get("full_name")
            or auth_user.user_metadata.get("name")
            or auth_user.email
        ),
    }
    try:
        supabase.table("users").upsert(profile_data).execute()
        res = supabase.table("users").select("*").eq("id", uid).single().execute()
        st.session_state.user_profile = res.data
    except Exception:
        st.session_state.user_profile = profile_data
