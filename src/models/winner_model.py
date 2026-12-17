"""Predict whether an ad will stay active more than winner_days (config.yaml).

Logistic regression (interpretable baseline) vs a tree model, temporal split
(train on older months, test on recent ones), ROC-AUC vs a naive baseline,
feature importance. Saves the model and writes scores to ad_prediction.

Status: skeleton, implemented in week 8.
"""

def temporal_split(df, cutoff):
    """Split by launch date without mixing periods."""
    raise NotImplementedError

def train(X_train, y_train, model_type):
    """Fit one model type."""
    raise NotImplementedError

def evaluate(model, X_test, y_test, baseline):
    """ROC-AUC, precision and recall vs the naive baseline."""
    raise NotImplementedError

def score_text(text, model, client):
    """Tag a new ad text and return p_winner (used by the Ad scorer and Nerón)."""
    raise NotImplementedError

def main():
    """CLI entry point: python -m src.models.winner_model"""
    raise NotImplementedError
