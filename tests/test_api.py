import time

import pytest
from fastapi.testclient import TestClient

from agentescrow.api import create_app
from agentescrow.db import Database


@pytest.fixture
def client(tmp_db_path):
    app = create_app(db_path=tmp_db_path)
    return TestClient(app)


@pytest.fixture
def db_with_escrow(tmp_db_path):
    db = Database(tmp_db_path)
    db.initialize()
    db.insert_escrow({
        "escrow_id": "esc-001",
        "buyer": "0xBuyer",
        "seller": "0xSeller",
        "token": "USDT",
        "amount": "1000000",
        "deadline": int(time.time()) + 3600,
        "proof_hash": None,
        "state": "Created",
        "tx_hash": "0xabc",
        "created_at": int(time.time()),
    })
    db.close()
    return tmp_db_path


@pytest.fixture
def db_with_reputation(tmp_db_path):
    db = Database(tmp_db_path)
    db.initialize()
    db.upsert_reputation({
        "address": "0xAgent",
        "escrows_completed": 10,
        "escrows_failed": 2,
        "escrows_disputed": 1,
        "avg_delivery_time": 120.0,
        "total_volume_usd": 5000.0,
        "last_updated": int(time.time()),
    })
    db.close()
    return tmp_db_path


def test_get_escrow_not_found(client):
    resp = client.get("/escrow/nonexistent")
    assert resp.status_code == 404


def test_list_escrows_empty(client):
    resp = client.get("/escrows")
    assert resp.status_code == 200
    assert resp.json() == []


def test_reputation_not_found(client):
    resp = client.get("/reputation/0xUnknown")
    assert resp.status_code == 404


def test_list_escrows_with_data(db_with_escrow):
    app = create_app(db_path=db_with_escrow)
    c = TestClient(app)

    resp = c.get("/escrows")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["escrow_id"] == "esc-001"
    assert data[0]["buyer"] == "0xBuyer"
    assert data[0]["seller"] == "0xSeller"

    # filter by address
    resp2 = c.get("/escrows?address=0xBuyer")
    assert resp2.status_code == 200
    assert len(resp2.json()) == 1

    resp3 = c.get("/escrows?address=0xOther")
    assert resp3.status_code == 200
    assert resp3.json() == []

    resp4 = c.get("/escrow/esc-001")
    assert resp4.status_code == 200
    assert resp4.json()["escrow_id"] == "esc-001"


def test_get_reputation_with_data(db_with_reputation):
    app = create_app(db_path=db_with_reputation)
    c = TestClient(app)

    resp = c.get("/reputation/0xAgent")
    assert resp.status_code == 200
    data = resp.json()
    assert data["address"] == "0xAgent"
    assert data["escrows_completed"] == 10
    assert data["escrows_failed"] == 2
    assert data["escrows_disputed"] == 1
    # score = round(10 / (10+2+1) * 100) = round(76.923...) = 77
    assert data["score"] == 77

    # also check reputations list
    resp2 = c.get("/reputations")
    assert resp2.status_code == 200
    lst = resp2.json()
    assert len(lst) == 1
    assert lst[0]["score"] == 77
