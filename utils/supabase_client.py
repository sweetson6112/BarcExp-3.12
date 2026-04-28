"""
utils/supabase_client.py
Singleton Supabase client with session-aware auth
"""
import streamlit as st
from supabase import create_client, Client


@st.cache_resource
def get_supabase() -> Client:
    url = st.secrets["supabase"]["url"]
    key = st.secrets["supabase"]["anon_key"]
    return create_client(url, key)


def get_current_user():
    """Return the currently logged-in user profile from session."""
    return st.session_state.get("user_profile")


def require_auth():
    """Redirect to login if user is not authenticated."""
    if "user_profile" not in st.session_state or not st.session_state.user_profile:
        st.warning("🔒 Please log in to access this page.")
        st.stop()
    return st.session_state.user_profile
