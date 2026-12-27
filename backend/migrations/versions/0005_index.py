"""Owner-scoped indexing and immutable reviewed public seed."""

import json
from hashlib import sha256
from pathlib import Path

from alembic import op
from sqlalchemy import text

revision = "0005_index"
down_revision = "0004_memory"


def upgrade() -> None:
    op.execute("GRANT INSERT ON beyondcode.retrieval_chunks TO beyondcode_api")
    op.execute("""CREATE POLICY publish_owned ON beyondcode.retrieval_chunks FOR INSERT TO beyondcode_api
    WITH CHECK(scope='private' AND user_id=beyondcode.request_owner() AND EXISTS(
    SELECT 1 FROM beyondcode.profiles p WHERE p.id=beyondcode.request_owner() AND p.deleting_at IS NULL
    AND ((source_type='note' AND p.journal_indexing_enabled AND p.indexing_consent_at IS NOT NULL)
    OR (source_type='memory' AND p.memory_retrieval_enabled AND p.memory_consent_at IS NOT NULL))))""")
    op.execute("""CREATE FUNCTION beyondcode.invalidate_private() RETURNS trigger LANGUAGE plpgsql
    SECURITY DEFINER SET search_path=pg_catalog AS $$
    BEGIN
      DELETE FROM beyondcode.retrieval_chunks WHERE user_id=OLD.user_id AND source_id=OLD.id AND source_type=TG_ARGV[0];
      DELETE FROM beyondcode.embedding_jobs WHERE user_id=OLD.user_id AND source_id=OLD.id AND source_type=TG_ARGV[0];
      RETURN NEW;
    END $$""")
    op.execute("REVOKE ALL ON FUNCTION beyondcode.invalidate_private() FROM PUBLIC")
    op.execute("""CREATE TRIGGER invalidate_note AFTER UPDATE OF version ON beyondcode.work_notes
    FOR EACH ROW EXECUTE FUNCTION beyondcode.invalidate_private('note')""")
    op.execute("""CREATE TRIGGER invalidate_memory AFTER UPDATE OF version ON beyondcode.ai_memories
    FOR EACH ROW EXECUTE FUNCTION beyondcode.invalidate_private('memory')""")
    op.execute("""CREATE FUNCTION beyondcode.clear_memory_vectors() RETURNS trigger LANGUAGE plpgsql
    SECURITY DEFINER SET search_path=pg_catalog AS $$
    BEGIN
      DELETE FROM beyondcode.retrieval_chunks WHERE user_id=OLD.id AND source_type='memory';
      DELETE FROM beyondcode.embedding_jobs WHERE user_id=OLD.id AND source_type='memory';
      RETURN NEW;
    END $$""")
    op.execute("REVOKE ALL ON FUNCTION beyondcode.clear_memory_vectors() FROM PUBLIC")
    op.execute("""CREATE TRIGGER disable_recall AFTER UPDATE ON beyondcode.profiles
    FOR EACH ROW WHEN (OLD.memory_retrieval_enabled AND NOT NEW.memory_retrieval_enabled)
    EXECUTE FUNCTION beyondcode.clear_memory_vectors()""")
    for item in json.loads(Path(__file__).with_name("catalog.json").read_text()):
        db = op.get_bind()
        resource = db.scalar(
            text("""INSERT INTO beyondcode.resources(title,description,url,verified_at)
        VALUES (:title,:description,:url,now()) ON CONFLICT(url) DO NOTHING RETURNING id"""),
            item,
        )
        if resource:
            db.execute(
                text("""INSERT INTO beyondcode.retrieval_chunks(scope,source_type,resource_id,
            chunk_index,content,content_hash,model_revision,embedding)
            VALUES ('public','resource',:id,0,:description,:digest,:revision,CAST(:vector AS extensions.vector))"""),
                dict(
                    **item,
                    id=resource,
                    digest=sha256(item["description"].encode()).hexdigest(),
                    vector=json.dumps(item["embedding"]),
                ),
            )


def downgrade() -> None:
    op.execute("DROP TRIGGER disable_recall ON beyondcode.profiles")
    op.execute("DROP FUNCTION beyondcode.clear_memory_vectors()")
    op.execute("DROP TRIGGER invalidate_note ON beyondcode.work_notes")
    op.execute("DROP TRIGGER invalidate_memory ON beyondcode.ai_memories")
    op.execute("DROP FUNCTION beyondcode.invalidate_private()")
    op.execute("DROP POLICY publish_owned ON beyondcode.retrieval_chunks")
    op.execute("REVOKE INSERT ON beyondcode.retrieval_chunks FROM beyondcode_api")
    # Preserve public catalog data on rollback.
