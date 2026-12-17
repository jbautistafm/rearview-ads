"""Extract weekly Google Trends interest per brand in Spain (category Autos).

Trends compares at most 5 terms per request and returns relative 0-100 indices,
so every batch includes the anchor brand from config.yaml and is rescaled to it.
Output: CSV files in data/raw/.

Status: skeleton, implemented in week 3.
"""

def fetch_batch(terms, cfg):
    """Download weekly interest for up to 5 terms (anchor included)."""
    raise NotImplementedError

def rescale_to_anchor(batches, anchor):
    """Merge batches into one comparable index using the anchor brand."""
    raise NotImplementedError

def main():
    """CLI entry point: python -m src.extract.google_trends"""
    raise NotImplementedError
