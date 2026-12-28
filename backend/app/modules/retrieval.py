"""Rank eligible pgvector chunks and hydrate only current sources under owner RLS."""

import json
import math
from typing import Literal
from uuid import UUID

from sqlalchemy import text

from app.core.errors import ApplicationError
from app.db.session import Database
from app.modules.owned import profile

Corpus = Literal["note", "memory", "resource"]

SEARCH = text("""
WITH eligible AS MATERIALIZED (
 SELECT c.source_id, c.source_version, c.chunk_index, c.embedding,
        c.content as excerpt, n.local_date, r.title, r.description, r.url
 FROM beyondcode.retrieval_chunks c
 LEFT JOIN beyondcode.work_notes n ON n.id=c.note_id AND n.user_id=:owner
    AND n.version=c.source_version
 LEFT JOIN beyondcode.ai_memories m ON m.id=c.memory_id AND m.user_id=:owner
    AND m.active AND m.version=c.source_version
 LEFT JOIN beyondcode.resources r ON r.id=c.resource_id AND r.active AND r.is_free
    AND r.verified_at IS NOT NULL AND r.version=c.source_version
 WHERE c.source_type=:corpus AND c.model_revision=:revision AND (
    (c.scope='private' AND c.user_id=:owner AND (n.id IS NOT NULL OR m.id IS NOT NULL))
    OR (c.scope='public' AND c.user_id IS NULL AND r.id IS NOT NULL))
), best AS (
 SELECT DISTINCT ON (source_id) source_id, source_version, excerpt, local_date,
    title, description, url,
    1 - (embedding OPERATOR(extensions.<=>) CAST(:query AS extensions.vector)) AS similarity
 FROM eligible
 ORDER BY source_id, similarity DESC, chunk_index
)
SELECT * FROM best WHERE similarity >= 0.35 ORDER BY similarity DESC, source_id LIMIT :limit
""")


def rank(
    db: Database, owner: UUID, corpus: Corpus, vector: list[float], revision: str, limit: int = 5
) -> list[dict[str, object]]:
    if (
        len(vector) != 384
        or not all(map(math.isfinite, vector))
        or not math.isclose(math.hypot(*vector), 1, abs_tol=1e-4)
        or not 1 <= limit <= 10
    ):
        raise ValueError("Expected a normalized 384-dimensional vector and a bounded limit.")
    with db.transaction(owner) as session:
        account = profile(session, owner)
        if (corpus == "memory" and not account["memory_retrieval_enabled"]) or (
            corpus == "note" and not account["journal_indexing_enabled"]
        ):
            raise ApplicationError(403)
        rows = session.execute(
            SEARCH,
            dict(
                owner=owner, corpus=corpus, revision=revision, query=json.dumps(vector), limit=limit
            ),
        )
        return [dict(row) for row in rows.mappings()]
