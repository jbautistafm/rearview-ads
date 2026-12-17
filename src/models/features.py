"""Feature engineering for the 'winning ad' model.

AI tags, text length, emojis, numbers/prices, platforms, launch month,
brand origin and tier, brand active ads that day.

Status: skeleton, implemented in week 8.
"""

def build_features(con, cfg):
    """Return X (features) and y (winner = active > winner_days) for ads with a known outcome."""
    raise NotImplementedError

def text_features(text):
    """Length, emoji count, has_number, has_price for one text."""
    raise NotImplementedError
