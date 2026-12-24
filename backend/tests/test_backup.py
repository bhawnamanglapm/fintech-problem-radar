"""Database backup and restore (F11.3d), on scratch databases made and deleted by each test. Free."""

import uuid
from datetime import datetime, timezone

import pytest

import backup


@pytest.fixture
def scratch():
    client = backup._client()
    name = f"backuptest_{uuid.uuid4().hex[:8]}"
    made = [name, f"{name}_copy", f"{name}{backup.SCRATCH_SUFFIX}"]
    yield client, name
    for db in made:
        client.drop_database(db)


def _fill(client, name):
    db = client[name]
    db.users.insert_many([{"user_id": "u1", "email": "a@example.com", "created_at": datetime(2026, 12, 1, 9, 30, tzinfo=timezone.utc),
                           "prefs": {"categories": ["outage"], "email_on": True}},
                          {"user_id": "u2", "email": "b@example.com", "score": 1.5, "tags": []}])
    db.findings.insert_one({"id": "f1", "title": "Card outage", "severity": 4, "published_at": None})
    db.auth_hits.insert_one({"id": "link-ip:x:1", "count": 3})  # short-lived: left out


def test_a_backup_restores_every_document_with_its_types(scratch, tmp_path):
    client, name = scratch
    _fill(client, name)
    manifest = backup.dump(client, name, tmp_path)
    assert manifest["counts"] == {"findings": 1, "users": 2} and (tmp_path / "users.jsonl").is_file()

    counts = backup.restore(client, tmp_path, f"{name}_copy")
    assert counts == {"findings": 1, "users": 2}
    back = client[f"{name}_copy"].users.find_one({"user_id": "u1"})
    assert back["created_at"] == datetime(2026, 12, 1, 9, 30, tzinfo=timezone.utc)  # a date stays a date
    assert back["_id"] == client[name].users.find_one({"user_id": "u1"})["_id"]
    assert "auth_hits" not in client[f"{name}_copy"].list_collection_names()


def test_restore_refuses_a_database_with_data(scratch, tmp_path):
    client, name = scratch
    _fill(client, name)
    backup.dump(client, name, tmp_path)
    with pytest.raises(SystemExit):
        backup.restore(client, tmp_path, name)


def test_the_restore_check_passes_and_deletes_its_scratch_database(scratch, tmp_path):
    client, name = scratch
    _fill(client, name)
    backup.dump(client, name, tmp_path)
    assert backup.check(client, tmp_path, f"{name}{backup.SCRATCH_SUFFIX}") == []
    assert f"{name}{backup.SCRATCH_SUFFIX}" not in client.list_database_names()
    with pytest.raises(SystemExit):
        backup.check(client, tmp_path, name)  # never drops a database not named as a scratch one


def test_the_restore_check_finds_a_changed_backup(scratch, tmp_path):
    client, name = scratch
    _fill(client, name)
    backup.dump(client, name, tmp_path)
    lines = (tmp_path / "users.jsonl").read_text(encoding="utf-8").splitlines()
    (tmp_path / "users.jsonl").write_text(lines[0] + "\n", encoding="utf-8")  # one user lost
    assert backup.check(client, tmp_path, f"{name}{backup.SCRATCH_SUFFIX}") == ["users: 1 restored, 2 in the backup"]
