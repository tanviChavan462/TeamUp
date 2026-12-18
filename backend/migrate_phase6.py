"""Idempotent Phase 6 database migration (adds Ikigai columns and profile_answers table)."""

from sqlalchemy import text

from db import engine

MIGRATION_STATEMENTS: tuple[str, ...] = (
    """
    ALTER TABLE profiles
    ADD COLUMN IF NOT EXISTS love_keywords TEXT[] NOT NULL DEFAULT '{}'::text[];
    """,
    """
    ALTER TABLE profiles
    ADD COLUMN IF NOT EXISTS good_at_keywords TEXT[] NOT NULL DEFAULT '{}'::text[];
    """,
    """
    CREATE TABLE IF NOT EXISTS profile_answers (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        question_no INTEGER NOT NULL CHECK (question_no >= 1 AND question_no <= 4),
        answer TEXT NOT NULL CHECK (char_length(answer) <= 500),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        CONSTRAINT uq_profile_answers_user_question UNIQUE (user_id, question_no)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS ix_profile_answers_user_id ON profile_answers (user_id);
    """,
)


def migrate() -> None:
    """Apply Phase 6 schema additions safely without dropping or altering existing data."""
    with engine.begin() as conn:
        for statement in MIGRATION_STATEMENTS:
            conn.execute(text(statement))
    print("Phase 6 migration applied successfully.")


if __name__ == "__main__":
    migrate()
