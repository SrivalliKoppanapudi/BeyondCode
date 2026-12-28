"""Build missing private chunks in bounded batches and rank current sources."""

import json
from hashlib import sha256
from typing import Annotated
from uuid import UUID

from pydantic import Field, StrictInt
from sqlalchemy import select, text, true

from app.core.errors import ApplicationError
from app.db.schema import ai_memories, retrieval_chunks, work_notes
from app.db.session import Database
from app.modules.embeddings import REVISION, embed
from app.modules.owned import profile
from app.modules.profiles.schemas import Input
from app.modules.retrieval import Corpus, rank


class Query(Input):
    query: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    top_k: Annotated[StrictInt, Field(ge=1, le=10)] = 5


PUBLISH = text("""INSERT INTO beyondcode.retrieval_chunks
(scope,source_type,user_id,note_id,memory_id,source_version,chunk_index,content,
content_hash,model_revision,embedding)
VALUES('private',:kind,:owner,:note,:memory,:version,:idx,:content,:digest,:revision,
CAST(:vector AS extensions.vector)) ON CONFLICT DO NOTHING""")


def search(db: Database, owner: UUID, corpus: Corpus, body: Query) -> list[dict[str, object]]:
    note = corpus == "note"
    if corpus != "resource":
        source = work_notes if note else ai_memories
        enabled = "journal_indexing_enabled" if note else "memory_retrieval_enabled"
        chunks = retrieval_chunks.c
        indexed = (
            select(chunks.id)
            .where(
                chunks.user_id == owner,
                chunks.source_type == corpus,
                chunks.source_id == source.c.id,
                chunks.source_version == source.c.version,
                chunks.model_revision == REVISION,
            )
            .exists()
        )
        with db.transaction(owner) as session:
            account = profile(session, owner)
            if not account[enabled]:
                raise ApplicationError(403)
            pending = session.execute(
                select(source.c.id, source.c.version, source.c.body if note else source.c.content)
                .where(source.c.user_id == owner, ~indexed, true() if note else source.c.active)
                .order_by(source.c.updated_at.desc())
                .limit(9)
            ).all()
        for identifier, version, value in pending[:8]:
            parts = embed(value)
            with db.transaction(owner) as session:
                current = profile(session, owner, lock=True)
                if (
                    not current[enabled]
                    or current["preferences_version"] != account["preferences_version"]
                ):
                    raise ApplicationError(409)
                if (
                    session.scalar(
                        select(source.c.version).where(
                            source.c.id == identifier, source.c.user_id == owner
                        )
                    )
                    != version
                ):
                    continue
                for index, (excerpt, vector) in enumerate(parts):
                    session.execute(
                        PUBLISH,
                        dict(
                            kind=corpus,
                            owner=owner,
                            note=identifier if note else None,
                            memory=None if note else identifier,
                            version=version,
                            idx=index,
                            content=excerpt,
                            digest=sha256(excerpt.encode()).hexdigest(),
                            revision=REVISION,
                            vector=json.dumps(vector),
                        ),
                    )
        if len(pending) > 8:
            raise ApplicationError(
                409, "index_pending", "Indexing older entries. Search again to continue."
            )
    return rank(db, owner, corpus, embed(body.query)[0][1], REVISION, body.top_k)
