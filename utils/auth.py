
import streamlit as st
from supabase_client import supabase


def signup(email, password):
    if supabase is None:
        st.error("Supabase is not configured.")
        return None

    try:
        response = supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        return response

    except Exception as e:
        st.error(f"Signup failed: {e}")
        return None


def login(email, password):
    if supabase is None:
        st.error("Supabase is not configured.")
        return None

    try:
        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        return response

    except Exception as e:
        st.error(f"Login failed: {e}")
        return None


def logout():
    if supabase is None:
        st.error("Supabase is not configured.")
        return

    try:
        supabase.auth.sign_out()
        return True

    except Exception as e:
        st.error(f"Logout failed: {e}")
        return False
