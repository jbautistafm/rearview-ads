"""Load project configuration and secrets."""
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_config(path: str | Path = PROJECT_ROOT / "config.yaml") -> dict:
    """Read the YAML configuration file.

    Args:
        path: Path to the configuration file. Defaults to config.yaml at the project root.

    Returns:
        The configuration as a nested dictionary.
    """
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_secret(name: str) -> str:
    """Return a secret from the environment, loading .env first.

    Args:
        name: Environment variable name, e.g. "META_ACCESS_TOKEN".

    Returns:
        The secret value.

    Raises:
        RuntimeError: If the variable is missing or empty.
    """
    load_dotenv(PROJECT_ROOT / ".env")
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} not set. Copy .env.example to .env and fill it in.")
    return value
