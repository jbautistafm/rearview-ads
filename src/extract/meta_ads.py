"""Extract ads from the Meta Ad Library API (ads_archive endpoint).

Usage:
    python -m src.extract.meta_ads --search BYD --max-pages 1
    python -m src.extract.meta_ads --brand BYD
    python -m src.extract.meta_ads --all
"""
import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path

import requests

from src.config import PROJECT_ROOT, get_secret, load_config

MAX_PAGE_IDS = 10
RATE_LIMIT_CODES = {4, 17, 613}
IDENTITY_CODE, IDENTITY_SUBCODE = 10, 2332002
TOKEN_PATTERN = re.compile(r"access_token=[^&\"\s]+")


class MetaApiError(Exception):
    """Error returned by the Meta Graph API."""

    def __init__(self, message, code=None, subcode=None):
        super().__init__(message)
        self.code = code
        self.subcode = subcode


def build_params(cfg, search_terms=None, page_ids=None):
    """Build the query parameters for ads_archive.

    Args:
        cfg: full config dict (uses the ``meta`` section).
        search_terms: keyword search, e.g. "BYD".
        page_ids: list of up to 10 Facebook page ids.

    Returns:
        dict of query parameters (without the access token).
    """
    if not search_terms and not page_ids:
        raise ValueError("Pass search_terms or page_ids.")
    if page_ids and len(page_ids) > MAX_PAGE_IDS:
        raise ValueError(f"Meta accepts at most {MAX_PAGE_IDS} page_ids per call.")

    meta = cfg["meta"]
    params = {
        "ad_reached_countries": f"['{meta['country']}']",
        "ad_type": meta["ad_type"],
        "ad_active_status": meta["ad_active_status"],
        "fields": ",".join(meta["fields"]),
        "limit": meta["page_size"],
    }
    if search_terms:
        params["search_terms"] = search_terms
    if page_ids:
        params["search_page_ids"] = "[" + ",".join(str(p) for p in page_ids) + "]"
    return params


def _raise_for_error(payload, status):
    """Raise MetaApiError if the response carries an error."""
    error = payload.get("error") if isinstance(payload, dict) else None
    if error is None and status < 400:
        return
    error = error or {}
    code, subcode = error.get("code"), error.get("error_subcode")
    message = error.get("message", f"HTTP {status}")
    if code == IDENTITY_CODE and subcode == IDENTITY_SUBCODE:
        message += " -> Confirm your identity at https://www.facebook.com/ID"
    raise MetaApiError(message, code=code, subcode=subcode)


def _get_with_retry(url, params, meta_cfg):
    """GET one page, retrying with exponential backoff on rate limits and dropped connections."""
    retries = meta_cfg["max_retries"]
    backoff = meta_cfg["backoff_seconds"]
    for attempt in range(retries + 1):
        try:
            response = requests.get(url, params=params, timeout=60)
        except (requests.ConnectionError, requests.Timeout):
            # Dropped connection or timeout: wait and try again.
            if attempt == retries:
                raise
            time.sleep(backoff * 2**attempt)
            continue
        payload = response.json()
        try:
            _raise_for_error(payload, response.status_code)
            return payload
        except MetaApiError as exc:
            is_limit = exc.code in RATE_LIMIT_CODES or response.status_code == 429
            if not is_limit or attempt == retries:
                raise
            time.sleep(backoff * 2**attempt)
    raise MetaApiError("Unreachable")  # pragma: no cover


def fetch_ads(params, token, meta_cfg, max_pages=None):
    """Download all ads for a query, following pagination.

    Args:
        params: output of build_params.
        token: Meta access token (never logged or saved).
        meta_cfg: the ``meta`` section of the config.
        max_pages: stop after this many pages (None = all).

    Returns:
        list of ad dicts.
    """
    url = f"{meta_cfg['base_url']}/{meta_cfg['api_version']}/ads_archive"
    query = {**params, "access_token": token}
    ads, pages = [], 0
    while url:
        payload = _get_with_retry(url, query, meta_cfg)
        ads.extend(payload.get("data", []))
        pages += 1
        if max_pages is not None and pages >= max_pages:
            break
        url = payload.get("paging", {}).get("next")
        query = None  # the "next" URL already carries every parameter
    return ads


def save_raw(ads, out_dir, label):
    """Save ads as JSON in out_dir, removing any access token. Returns the path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"{label}_{stamp}.json"
    text = json.dumps(ads, ensure_ascii=False, indent=2)
    text = TOKEN_PATTERN.sub("access_token=REDACTED", text)
    path.write_text(text, encoding="utf-8")
    return path


def slugify(text):
    """Turn a brand name into a safe file label, e.g. "Omoda & Jaecoo" -> "omoda_jaecoo"."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def summarize_ads(ads):
    """Count ads and find the first and last delivery start dates.

    Args:
        ads: list of ad dicts as returned by fetch_ads.

    Returns:
        dict with ``ads`` (total), ``active`` (no stop date yet),
        ``first_start`` and ``last_start`` (YYYY-MM-DD or None).
    """
    starts = sorted(a["ad_delivery_start_time"][:10] for a in ads if a.get("ad_delivery_start_time"))
    return {
        "ads": len(ads),
        "active": sum(1 for a in ads if not a.get("ad_delivery_stop_time")),
        "first_start": starts[0] if starts else None,
        "last_start": starts[-1] if starts else None,
    }


def download_all(cfg, token, out_dir, max_pages=None):
    """Download every brand in config.yaml, one JSON file per brand.

    A failing brand (API or network error) is recorded and skipped, so one
    error does not stop the other downloads. An auth or identity error (codes 10 and 190) stops the
    run, because every other brand would fail the same way.

    Args:
        cfg: full config dict.
        token: Meta access token.
        out_dir: folder for the raw JSON files.
        max_pages: page limit per brand (None = all).

    Returns:
        list of dicts, one per brand: name, file, error and the summarize_ads fields.
    """
    results = []
    for brand in cfg["brands"]:
        print(f"Downloading {brand['name']}...", flush=True)
        row = {"brand": brand["name"], "file": None, "error": None}
        try:
            params = build_params(cfg, page_ids=brand["page_ids"])
            ads = fetch_ads(params, token, cfg["meta"], max_pages)
        except (MetaApiError, requests.RequestException) as exc:
            if getattr(exc, "code", None) in (IDENTITY_CODE, 190):
                raise
            row.update(error=str(exc), **summarize_ads([]))
        else:
            path = save_raw(ads, out_dir, slugify(brand["name"]))
            row.update(file=path.name, **summarize_ads(ads))
        results.append(row)
    return results


def format_summary(results):
    """Return the per-brand results as a plain-text table."""
    header = f"{'Brand':<16}{'Ads':>7}{'Active':>8}  {'First start':<12}{'Last start':<12}"
    lines = [header, "-" * len(header)]
    for r in results:
        if r["error"]:
            lines.append(f"{r['brand']:<16}  ERROR: {r['error']}")
            continue
        lines.append(
            f"{r['brand']:<16}{r['ads']:>7}{r['active']:>8}  "
            f"{r['first_start'] or '-':<12}{r['last_start'] or '-':<12}"
        )
    total = sum(r["ads"] for r in results)
    lines += ["-" * len(header), f"{'TOTAL':<16}{total:>7}"]
    return "\n".join(lines)


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description="Download ads from the Meta Ad Library.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--search", help="Keyword search, e.g. BYD")
    group.add_argument("--brand", help="Brand name from config.yaml (uses its page_ids)")
    group.add_argument("--all", action="store_true", help="Every brand in config.yaml")
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()

    cfg = load_config()
    out_dir = PROJECT_ROOT / cfg["paths"]["raw"]
    token = get_secret("META_ACCESS_TOKEN")

    if args.all:
        results = download_all(cfg, token, out_dir, args.max_pages)
        print()
        print(format_summary(results))
        if any(r["error"] for r in results):
            raise SystemExit(1)
        return

    if args.brand:
        brand = next((b for b in cfg["brands"] if b["name"].lower() == args.brand.lower()), None)
        if brand is None:
            parser.error(f"Brand '{args.brand}' not in config.yaml")
        params = build_params(cfg, page_ids=brand["page_ids"])
        label = brand["name"]
    else:
        params = build_params(cfg, search_terms=args.search)
        label = args.search
    ads = fetch_ads(params, token, cfg["meta"], args.max_pages)
    path = save_raw(ads, out_dir, slugify(label))
    print(f"{len(ads)} ads saved to {path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
