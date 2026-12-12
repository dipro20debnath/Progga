from pathlib import Path

from progga_api.db import MIGRATIONS, Database


def test_migrations_apply_and_are_idempotent(tmp_path: Path) -> None:
    db = Database(tmp_path / "t.db")
    assert db.migrate() == MIGRATIONS[-1][0]
    assert db.migrate() == MIGRATIONS[-1][0]  # second run is a no-op
    assert db.schema_version() == MIGRATIONS[-1][0]


def test_settings_roundtrip_unicode(tmp_path: Path) -> None:
    db = Database(tmp_path / "t.db")
    db.migrate()
    db.set_setting("profile", {"user_name": "প্রজ্ঞা"})
    assert db.get_setting("profile") == {"user_name": "প্রজ্ঞা"}
    assert db.get_setting("missing", 5) == 5


def test_conversation_cascade_delete(tmp_path: Path) -> None:
    db = Database(tmp_path / "t.db")
    db.migrate()
    cid = db.create_conversation("hi")
    db.add_message(cid, "user", "a")
    db.add_message(cid, "assistant", "b")
    assert [m["content"] for m in db.get_messages(cid)] == ["a", "b"]
    assert [m["content"] for m in db.get_messages(cid, limit=1)] == ["b"]
    assert db.delete_conversation(cid)
    with db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0


def test_backup_creates_readable_copy(tmp_path: Path) -> None:
    db = Database(tmp_path / "t.db")
    db.migrate()
    db.add_memory("fact", "likes tea")
    dest = db.backup_to(tmp_path / "b" / "copy.db")
    copy = Database(dest)
    assert copy.list_memories()[0]["content"] == "likes tea"
