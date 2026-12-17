"""Export the dashboard views (sql/08_views_dashboard.sql) to CSV for Tableau Public.

Tableau Public cannot connect to DuckDB, so it reads dashboards/exports/*.csv.

Status: skeleton, implemented in week 7.
"""

def export_views(con, out_dir):
    """Write every dash_* view to a CSV file."""
    raise NotImplementedError
