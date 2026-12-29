"""Write Render dashboard env JSON from backend/.env (local operator tool)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

ROOT = Path(__file__).resolve().parents[1]


RENDER_CA = "/opt/render/project/src/backend/certs/prod-ca-2021.crt"


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports" / "render-env.json"
    cors = sys.argv[2] if len(sys.argv) > 2 else "https://PLACEHOLDER.vercel.app"
    cert = RENDER_CA if len(sys.argv) > 3 and sys.argv[3] == "--render" else "certs/prod-ca-2021.crt"
    vals: dict[str, str] = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            vals[key] = value
    parsed = urlparse(vals["BEYONDCODE_DATABASE_URL"])
    query = parse_qs(parsed.query)
    query["sslrootcert"] = [cert]
    database_url = urlunparse(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            "",
            urlencode({name: parts[0] for name, parts in query.items()}),
            "",
        )
    )
    payload = {
        "BEYONDCODE_SUPABASE_URL": vals["BEYONDCODE_SUPABASE_URL"],
        "BEYONDCODE_DATABASE_URL": database_url,
        "BEYONDCODE_GROQ_API_KEY": vals.get("BEYONDCODE_GROQ_API_KEY", ""),
        "BEYONDCODE_GROQ_MODEL": vals.get("BEYONDCODE_GROQ_MODEL", ""),
        "BEYONDCODE_ALLOWED_ORIGINS": json.dumps([cors]),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload), encoding="utf-8")
    print(out_path)


if __name__ == "__main__":
    main()