"""Reproduce the two reviewed catalog vectors before packaging migration 0005."""

import json
from pathlib import Path

from app.modules.embeddings import REVISION, embed

CATALOG = [
    (
        "Python tutorial",
        "Learn Python programming fundamentals, functions, data structures and modules.",
        "https://docs.python.org/3/tutorial/",
    ),
    (
        "PostgreSQL tutorial",
        "Learn SQL queries, joins, databases and transactions in PostgreSQL.",
        "https://www.postgresql.org/docs/current/tutorial.html",
    ),
]
if __name__ == "__main__":
    path = Path("migrations/versions/catalog.json")
    data = [
        dict(title=t, description=d, url=u, revision=REVISION, embedding=embed(t + " " + d)[0][1])
        for t, d, u in CATALOG
    ]
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
