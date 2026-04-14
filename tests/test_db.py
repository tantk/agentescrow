import pytest
from agentescrow.db import Database


SAMPLE_ESCROW = {
    "escrow_id": "esc-001",
    "buyer": "0xBuyer",
    "seller": "0xSeller",
    "token": "USDT",
    "amount": "100",
    "deadline": 9999999999,
    "proof_hash": None,
    "state": "pending",
    "tx_hash": "0xabc",
    "created_at": 1700000000,
}


@pytest.fixture
def db(tmp_db_path):
    database = Database(tmp_db_path)
    database.initialize()
    yield database
    database.close()


# ---------------------------------------------------------------------------
# initialize
# ---------------------------------------------------------------------------

def test_initialize_creates_tables(db):
    tables = db.list_tables()
    assert "escrows" in tables
    assert "reputation" in tables


# ---------------------------------------------------------------------------
# escrow CRUD
# ---------------------------------------------------------------------------

def test_insert_and_get_escrow(db):
    db.insert_escrow(SAMPLE_ESCROW)
    row = db.get_escrow("esc-001")
    assert row is not None
    assert row["escrow_id"] == "esc-001"
    assert row["buyer"] == "0xBuyer"
    assert row["state"] == "pending"


def test_get_escrow_not_found_returns_none(db):
    assert db.get_escrow("nonexistent") is None


def test_update_state_without_proof_hash(db):
    db.insert_escrow(SAMPLE_ESCROW)
    db.update_escrow_state("esc-001", "released")
    row = db.get_escrow("esc-001")
    assert row["state"] == "released"
    # proof_hash was None before, should remain None
    assert row["proof_hash"] is None


def test_update_state_with_proof_hash(db):
    db.insert_escrow(SAMPLE_ESCROW)
    db.update_escrow_state("esc-001", "released", proof_hash="0xdeadbeef")
    row = db.get_escrow("esc-001")
    assert row["state"] == "released"
    assert row["proof_hash"] == "0xdeadbeef"


def test_get_escrows_by_address_buyer(db):
    db.insert_escrow(SAMPLE_ESCROW)
    rows = db.get_escrows_by_address("0xBuyer")
    assert len(rows) == 1
    assert rows[0]["escrow_id"] == "esc-001"


def test_get_escrows_by_address_seller(db):
    db.insert_escrow(SAMPLE_ESCROW)
    rows = db.get_escrows_by_address("0xSeller")
    assert len(rows) == 1
    assert rows[0]["escrow_id"] == "esc-001"


def test_get_escrows_by_address_both_roles(db):
    # Address appears as buyer in one escrow and seller in another
    escrow_a = {**SAMPLE_ESCROW, "escrow_id": "esc-a", "buyer": "0xAlice", "seller": "0xBob"}
    escrow_b = {**SAMPLE_ESCROW, "escrow_id": "esc-b", "buyer": "0xBob", "seller": "0xAlice"}
    db.insert_escrow(escrow_a)
    db.insert_escrow(escrow_b)
    rows = db.get_escrows_by_address("0xAlice")
    ids = {r["escrow_id"] for r in rows}
    assert ids == {"esc-a", "esc-b"}


def test_get_escrows_by_address_no_match(db):
    db.insert_escrow(SAMPLE_ESCROW)
    rows = db.get_escrows_by_address("0xStranger")
    assert rows == []


def test_get_all_escrows(db):
    escrow2 = {**SAMPLE_ESCROW, "escrow_id": "esc-002"}
    db.insert_escrow(SAMPLE_ESCROW)
    db.insert_escrow(escrow2)
    rows = db.get_all_escrows()
    assert len(rows) == 2


# ---------------------------------------------------------------------------
# reputation CRUD
# ---------------------------------------------------------------------------

SAMPLE_REP = {
    "address": "0xAgent",
    "escrows_completed": 5,
    "escrows_failed": 1,
    "escrows_disputed": 0,
    "avg_delivery_time": 3600.0,
    "total_volume_usd": 500.0,
    "last_updated": 1700000000,
}


def test_upsert_and_get_reputation(db):
    db.upsert_reputation(SAMPLE_REP)
    row = db.get_reputation("0xAgent")
    assert row is not None
    assert row["address"] == "0xAgent"
    assert row["escrows_completed"] == 5
    assert row["total_volume_usd"] == 500.0


def test_reputation_not_found_returns_none(db):
    assert db.get_reputation("0xUnknown") is None


def test_upsert_reputation_overwrites(db):
    db.upsert_reputation(SAMPLE_REP)
    updated = {**SAMPLE_REP, "escrows_completed": 10}
    db.upsert_reputation(updated)
    row = db.get_reputation("0xAgent")
    assert row["escrows_completed"] == 10


def test_get_all_reputations(db):
    rep2 = {**SAMPLE_REP, "address": "0xOther"}
    db.upsert_reputation(SAMPLE_REP)
    db.upsert_reputation(rep2)
    rows = db.get_all_reputations()
    assert len(rows) == 2
