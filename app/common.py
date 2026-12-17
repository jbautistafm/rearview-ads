"""Shared helpers for the Streamlit pages: read-only DB connection (cached),
login check, brand selector, KPI cards and chart helpers.

Status: skeleton, implemented in week 9.
"""

def get_db():
    """Cached read-only DuckDB connection."""
    raise NotImplementedError

def require_login():
    """Stop the page if the user is not logged in (st.login)."""
    raise NotImplementedError

def brand_selector(label='Marca'):
    """Sidebar selector fed by dim_brand."""
    raise NotImplementedError
