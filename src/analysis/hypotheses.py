"""Formal hypothesis tests H1-H4 (alpha from config.yaml).

Each function checks normality first (Shapiro-Wilk / D'Agostino) and falls back
to the non-parametric test when needed. Returns a dict with statistic, p-value,
effect size and a plain-language conclusion. Called from notebooks/03_hypotheses.ipynb.

Status: skeleton, implemented in week 7.
"""

def check_normality(values):
    """Normality test; returns statistic, p-value and is_normal."""
    raise NotImplementedError

def test_h1_offer_lifespan(df):
    """H1: ads with a price/financing offer stay active longer (Kaplan-Meier + log-rank, Mann-Whitney)."""
    raise NotImplementedError

def test_h2_price_angle_origin(df):
    """H2: Chinese brands use the price angle more (chi-square + Cramer's V)."""
    raise NotImplementedError

def test_h3_activity_leads_search(df, max_lag):
    """H3: ad launches precede search interest (lagged Spearman, Granger extra)."""
    raise NotImplementedError

def test_h4_reach_age_origin(df):
    """H4: Chinese brands reach younger audiences than premium (chi-square, Mann-Whitney)."""
    raise NotImplementedError
