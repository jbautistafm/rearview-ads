"""Cleaning rules for ads, documented one by one in docs/data_quality.md.

Pure functions (input -> output) so each rule has its own test in tests/test_clean.py.

Status: skeleton, implemented in week 4.
"""

def pick_main_body(bodies):
    """Return the first creative body and the number of versions."""
    raise NotImplementedError

def is_empty_body(text):
    """True if the text is empty or only emojis/links."""
    raise NotImplementedError

def normalise_text(text):
    """Lowercase, strip URLs and whitespace; used for creative_group_id."""
    raise NotImplementedError

def compute_duration(start_date, stop_date, extracted_at):
    """Duration in days and censoring flag for active ads."""
    raise NotImplementedError

def flag_left_truncated(start_date, window_start):
    """True if the ad started before the one-year API window."""
    raise NotImplementedError

def flag_broad_targeting(age_min, age_max):
    """True for 'all ages' targeting (e.g. 18-65+)."""
    raise NotImplementedError

def parse_reach_breakdown(breakdown, country):
    """Flatten age_country_gender_reach_breakdown for one country (ES)."""
    raise NotImplementedError
