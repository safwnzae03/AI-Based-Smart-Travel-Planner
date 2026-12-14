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


def _clean(value):
    """Strip spaces and stray quotes people paste around keys."""
    if value is None:
        return None
    value = str(value).strip().strip('"').strip("'").strip()
    return value or None


def _from_streamlit_secrets(name):
    """Find a key in st.secrets: top level or inside any [section], any letter case."""
    try:
        secrets = st.secrets
        value = secrets.get(name)
        if value:
            return _clean(value)
        wanted = name.lower()
        for key in list(secrets.keys()):
            item = secrets[key]
            if str(key).lower() == wanted and not hasattr(item, "keys"):
                return _clean(item)
            if hasattr(item, "keys"):  # e.g. [api] or [general] section
                for sub in list(item.keys()):
                    if str(sub).lower() == wanted:
                        return _clean(item[sub])
    except Exception:
        # No secrets.toml file at all -> Streamlit raises. That's fine.
        pass
    return None


def get_secret(name):
    """Return an API key, or None if it is not configured anywhere."""

    value = _from_streamlit_secrets(name)
    if value:
        return value
    return _clean(os.environ.get(name, ""))


def geoapify_key():
    return get_secret("GEOAPIFY_API_KEY")


def fuel_api_key():
    return get_secret("APIMITRA_API_KEY")
