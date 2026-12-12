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


def test_upgrade_from_v1_keeps_messages(tmp_path: Path) -> None:
    import progga_api.db as dbmod

    path = tmp_path / "old.db"
    old = Database(path)
    real = dbmod.MIGRATIONS
    try:
        dbmod.MIGRATIONS = real[:1]  # a database created by PROGGA 0.1.0
        old.migrate()
        cid = old.create_conversation("x")
        with old.connect() as conn:
            conn.execute(
                "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, 'user', 'hi', 't')",
                (cid,),
            )
    finally:
        dbmod.MIGRATIONS = real
    new = Database(path)
    assert new.migrate() == real[-1][0]
    msgs = new.get_messages(cid)
    assert msgs[0]["content"] == "hi" and msgs[0]["prompt_content"] is None
