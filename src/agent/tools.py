"""Tools that Nerón can call. Every number Nerón gives comes from here.

All queries run on a read-only connection, only against approved dash_* views,
with a row limit.

Status: skeleton, implemented in week 10.
"""

def run_sql(query, max_rows=200):
    """Run a read-only SELECT on approved views; reject anything else."""
    raise NotImplementedError

def get_brand_summary(brand):
    """Pre-computed summary of one brand."""
    raise NotImplementedError

def get_top_ads(brand, angle=None, n=5):
    """Example ads with snapshot links."""
    raise NotImplementedError

def get_audience(brand):
    """Targeting and real reach by age and gender."""
    raise NotImplementedError

def predict_ad(text):
    """Score a new ad with the winner model."""
    raise NotImplementedError
