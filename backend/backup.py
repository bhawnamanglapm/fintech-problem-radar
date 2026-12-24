"""Back up the database to files and restore it (F11.3d). Free: it needs only pymongo, which the app already uses.

    python backup.py dump FOLDER              every collection to FOLDER/<collection>.jsonl, plus manifest.json
    python backup.py restore FOLDER --into DB copy a backup into DB, which must be empty (never over live data)
    python backup.py check FOLDER             restore into a scratch database, compare every document, delete it

MONGO_URL and DB_NAME come from backend/.env, as for the app. The files are MongoDB Extended JSON, so dates and ids
come back as the same types. Indexes are not copied: the app creates them when it starts (lib/db.py).

A backup holds personal data (email addresses, consent records, votes). Keep it somewhere private, never in this
repository (backups/ is ignored by git) and never as a public CI artifact. Short-lived sign-in data is left out.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(Path(__file__).parent / ".env")

# Rebuilt on their own within minutes or hours, and useless after a restore.
SKIP = {"auth_hits", "login_tokens", "oauth_states", "review_links", "push_subscriptions"}
SCRATCH_SUFFIX = "_restore_test"
JSON = json_util.JSONOptions(json_mode=json_util.JSONMode.CANONICAL, tz_aware=True, tzinfo=timezone.utc)


def _client() -> MongoClient:
    return MongoClient(os.environ["MONGO_URL"], tz_aware=True, tzinfo=timezone.utc)


def dump(client: MongoClient, db_name: str, folder: Path) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    db = client[db_name]
    counts = {}
    for name in sorted(db.list_collection_names()):
        if name in SKIP or name.startswith("system."):
            continue
        n = 0
        with open(folder / f"{name}.jsonl", "w", encoding="utf-8") as out:
            for doc in db[name].find().sort("_id", 1):
                out.write(json_util.dumps(doc, json_options=JSON) + "\n")
                n += 1
        counts[name] = n
    manifest = {"database": db_name, "made_at": datetime.now(timezone.utc).isoformat(), "counts": counts}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def _read(folder: Path, name: str):
    with open(folder / f"{name}.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json_util.loads(line, json_options=JSON)


def restore(client: MongoClient, folder: Path, into: str) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    target = client[into]
    if any(target[c].estimated_document_count() for c in target.list_collection_names()):
        raise SystemExit(f"{into} already has data; restore only into an empty database")
    counts = {}
    for name in manifest["counts"]:
        batch, n = [], 0
        for doc in _read(folder, name):
            batch.append(doc)
            if len(batch) == 1000:
                target[name].insert_many(batch)
                n, batch = n + len(batch), []
        if batch:
            target[name].insert_many(batch)
            n += len(batch)
        counts[name] = n
    return counts


def check(client: MongoClient, folder: Path, scratch: str) -> list[str]:
    """Restore into `scratch`, compare it document by document with the backup files, then delete `scratch`.
    Returns the problems found; empty means the backup restores exactly."""
    if not scratch.endswith(SCRATCH_SUFFIX):
        raise SystemExit(f"the scratch database's name must end in {SCRATCH_SUFFIX}")
    client.drop_database(scratch)
    problems = []
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        counts = restore(client, folder, scratch)
        for name, want in manifest["counts"].items():
            if counts.get(name) != want:
                problems.append(f"{name}: {counts.get(name)} restored, {want} in the backup")
                continue
            restored = client[scratch][name].find().sort("_id", 1)
            for saved, back in zip(_read(folder, name), restored):
                if saved != back:
                    problems.append(f"{name}: document {saved.get('_id')} differs after the restore")
                    break
    finally:
        client.drop_database(scratch)
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("action", choices=["dump", "restore", "check"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--into", help="restore: the empty database to restore into")
    args = parser.parse_args(argv)
    client = _client()
    db_name = os.environ["DB_NAME"]
    if args.action == "dump":
        manifest = dump(client, db_name, args.folder)
        print(f"Backed up {sum(manifest['counts'].values())} documents in {len(manifest['counts'])} collections "
              f"from {db_name} to {args.folder}")
    elif args.action == "restore":
        if not args.into:
            parser.error("restore needs --into DATABASE")
        if args.into == db_name:
            parser.error("restore into a new, empty database, then point DB_NAME at it")
        counts = restore(client, args.folder, args.into)
        print(f"Restored {sum(counts.values())} documents into {args.into}")
    else:
        problems = check(client, args.folder, f"{db_name}{SCRATCH_SUFFIX}")
        print("\n".join(problems) if problems else "Restore check passed: every document came back the same")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
