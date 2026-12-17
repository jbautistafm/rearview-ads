"""Tag every ad with an LLM: angle, has_price_offer, has_financing, cta_type, tone, mentions_ev.

Batch job using the versioned prompt prompts/tagging_v1.md and structured output.
Results go to ad_tag; ads already tagged with the same model_version are skipped.

Status: skeleton, implemented in week 5.
"""

def load_prompt(version):
    """Read prompts/tagging_<version>.md."""
    raise NotImplementedError

def tag_ad(client, prompt, text):
    """Return the tag dict for one ad text."""
    raise NotImplementedError

def tag_pending_ads(con, cfg, limit=None):
    """Tag all untagged ads in batches and write them to ad_tag."""
    raise NotImplementedError

def main():
    """CLI entry point: python -m src.enrich.tagging"""
    raise NotImplementedError
