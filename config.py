"""
Central place for API keys and app-wide settings.

Keys are looked up in this order, and a missing key NEVER crashes the app:
    1. .streamlit/secrets.toml   (Streamlit's recommended way)
    2. Environment variables     (e.g. export GEOAPIFY_API_KEY=...)
    3. A local .env file         (loaded with python-dotenv if installed)

If no key is found, the app automatically switches to Demo / Fallback Mode
and uses the curated offline data in demo_data.py.
"""

import os

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv is optional
    pass


# Short timeouts keep the live demo snappy: if an API is slow we fall back
# to offline data instead of leaving the audience staring at a spinner.
HTTP_TIMEOUT = 8

USER_AGENT = "SmartTravelPlanner/2.0 (student project)"


def get_secret(name):
    """Return an API key, or None if it is not configured anywhere."""

    try:
        value = st.secrets.get(name)
        if value:
            return str(value).strip()
    except Exception:
        # No secrets.toml file at all -> Streamlit raises. That's fine.
        pass

    value = os.environ.get(name, "").strip()
    return value or None


def geoapify_key():
    return get_secret("GEOAPIFY_API_KEY")


def fuel_api_key():
    return get_secret("APIMITRA_API_KEY")
