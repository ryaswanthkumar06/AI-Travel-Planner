"""
Centralized configuration helper supporting both local .env / OS environment
variables and Streamlit Community Cloud st.secrets.
"""

import os
from typing import Any


def _iter_streamlit_secrets() -> dict[str, str]:
    """Safely extracts stringifiable keys from st.secrets (top-level and 1-level sections)."""
    collected: dict[str, str] = {}
    try:
        import streamlit as st

        secrets_obj: Any = st.secrets
        if secrets_obj is None:
            return collected
        for key in secrets_obj:
            val = secrets_obj[key]
            if isinstance(val, dict):
                for sub_key, sub_val in val.items():
                    if sub_val is not None and not isinstance(sub_val, (dict, list)):
                        collected.setdefault(str(sub_key), str(sub_val))
            elif val is not None and not isinstance(val, list):
                collected[str(key)] = str(val)
    except Exception:
        # st.secrets raises if no secrets.toml exists or outside Streamlit runtime
        pass
    return collected


def sync_streamlit_secrets_to_env() -> None:
    """
    Populates os.environ from st.secrets using setdefault so local .env,
    shell environment variables, and unit-test monkeypatching always take precedence.
    """
    for k, v in _iter_streamlit_secrets().items():
        if k and v != "":
            os.environ.setdefault(k, v)


def get_secret(key: str, default: str = "") -> str:
    """
    Reads a configuration value from os.environ first, then falls back to st.secrets.
    """
    env_val = os.environ.get(key)
    if env_val is not None and str(env_val).strip() != "":
        return str(env_val)

    try:
        import streamlit as st

        secrets_obj: Any = st.secrets
        if secrets_obj is not None:
            if key in secrets_obj:
                val = secrets_obj[key]
                if val is not None and not isinstance(val, (dict, list)):
                    return str(val)
            for section_key in secrets_obj:
                section_val = secrets_obj[section_key]
                if isinstance(section_val, dict) and key in section_val:
                    sub_val = section_val[key]
                    if sub_val is not None and not isinstance(sub_val, (dict, list)):
                        return str(sub_val)
    except Exception:
        pass

    return default
