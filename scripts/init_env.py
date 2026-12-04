#!/usr/bin/env python3
"""Bootstrap a .env file from .env.example with generated random secrets.

Usage:
    python3 scripts/init_env.py            # creates .env if missing
    python3 scripts/init_env.py --force    # overwrites existing .env
"""
import argparse
import os
import secrets
import sys
from pathlib import Path


def _format_env_value(value: str) -> str:
    """Single-quote values containing '$' or whitespace so Docker Compose won't expand them."""
    if any(ch in value for ch in ("$", " ", "\t", "#", '"')):
        escaped = value.replace("'", "'\"'\"'")
        return f"'{escaped}'"
    return value


def generate_env(example_text: str) -> str:
    pg_password = secrets.token_hex(24)
    replacements = {
        "POSTGRES_PASSWORD": pg_password,
        "DATABASE_URL": (
            f"postgresql://tracker_user:{pg_password}@db:5432/telegram_tracker"
        ),
        "SECRET_KEY": secrets.token_hex(32),
        "BOT_INTERNAL_SECRET": secrets.token_hex(32),
    }

    out_lines: list[str] = []
    for raw_line in example_text.splitlines():
        stripped = raw_line.strip()
        if stripped and not stripped.startswith("#") and "=" in raw_line:
            key, _ = raw_line.split("=", 1)
            key = key.strip()
            if key in replacements:
                out_lines.append(f"{key}={_format_env_value(replacements[key])}")
                continue
        out_lines.append(raw_line)
    return "\n".join(out_lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize .env with random secrets")
    parser.add_argument("--force", action="store_true", help="Overwrite existing .env")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Project root directory",
    )
    args = parser.parse_args()

    example_path = args.root / ".env.example"
    env_path = args.root / ".env"

    if not example_path.is_file():
        print(f"Error: {example_path} not found", file=sys.stderr)
        return 1
    if env_path.exists() and not args.force:
        print(f"{env_path} already exists (use --force to overwrite).")
        return 0

    rendered = generate_env(example_path.read_text(encoding="utf-8"))
    env_path.write_text(rendered, encoding="utf-8")
    os.chmod(env_path, 0o600)
    print(f"Created {env_path} (mode 600) with generated secrets.")
    print(
        "Next: fill TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_BOT_TOKEN, "
        "BOT_USERNAME, and SEED_* in .env (wrap values containing '$' in single quotes)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
