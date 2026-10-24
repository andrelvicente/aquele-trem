"""Streamlit database helpers."""

from __future__ import annotations

import streamlit as st
from sqlalchemy.engine import Engine

from db.base import get_engine
from db.config import get_app_database_url


@st.cache_resource(show_spinner=False)
def get_cached_engine() -> Engine:
    """Return a cached SQLAlchemy engine for the Streamlit process."""
    return get_engine(get_app_database_url())
