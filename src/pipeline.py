"""Run the whole data pipeline end to end, in order.

extract (Meta, Trends) -> load -> clean -> SQL views -> (tagging) -> exports.
Each step can be skipped with flags; all settings from config.yaml.

Status: skeleton, implemented in week 4.
"""

def main():
    """CLI entry point: python -m src.pipeline [--skip-extract] [--skip-tagging]"""
    raise NotImplementedError
