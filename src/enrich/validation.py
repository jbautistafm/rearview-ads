"""Quality check of the AI tags against ~150 hand-labelled ads.

Reads data/labels/tag_validation.csv, computes accuracy and Cohen's kappa
per field (target kappa >= 0.7 on angle) and writes the result to docs/.

Status: skeleton, implemented in week 5.
"""

def sample_for_labelling(con, n, seed):
    """Stratified sample of ads to label by hand."""
    raise NotImplementedError

def agreement_report(con, labels_path):
    """Accuracy and Cohen's kappa per tag field."""
    raise NotImplementedError
