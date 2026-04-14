import pytest
from agentescrow.db import Database
from agentescrow.reputation import compute_reputation_score, update_reputation_after_escrow


@pytest.fixture
def db(tmp_db_path):
    database = Database(tmp_db_path)
    database.initialize()
    yield database
    database.close()


# ---------------------------------------------------------------------------
# compute_reputation_score
# ---------------------------------------------------------------------------

def test_score_no_history():
    assert compute_reputation_score(0, 0, 0) == 0


def test_score_perfect():
    assert compute_reputation_score(10, 0, 0) == 100


def test_score_with_failures():
    # 7 completed out of 10 total → 70%
    assert compute_reputation_score(7, 2, 1) == 70


def test_score_only_failures():
    assert compute_reputation_score(0, 5, 0) == 0


def test_score_rounds_correctly():
    # 2 out of 3 → 66.67 → rounds to 67
    assert compute_reputation_score(2, 1, 0) == 67


# ---------------------------------------------------------------------------
# update_reputation_after_escrow
# ---------------------------------------------------------------------------

def test_update_after_release_creates_record(db):
    update_reputation_after_escrow(db, "0xAgent", "released", 1800.0, 100.0)
    row = db.get_reputation("0xAgent")
    assert row is not None
    assert row["escrows_completed"] == 1
    assert row["escrows_failed"] == 0
    assert row["escrows_disputed"] == 0
    assert row["avg_delivery_time"] == pytest.approx(1800.0)
    assert row["total_volume_usd"] == pytest.approx(100.0)


def test_update_after_refund(db):
    update_reputation_after_escrow(db, "0xAgent", "refunded", 0.0, 50.0)
    row = db.get_reputation("0xAgent")
    assert row["escrows_failed"] == 1
    assert row["escrows_completed"] == 0
    assert row["total_volume_usd"] == pytest.approx(50.0)


def test_update_after_disputed(db):
    update_reputation_after_escrow(db, "0xAgent", "disputed", 0.0, 200.0)
    row = db.get_reputation("0xAgent")
    assert row["escrows_disputed"] == 1
    assert row["total_volume_usd"] == pytest.approx(200.0)


def test_cumulative_updates(db):
    # Two releases followed by one refund
    update_reputation_after_escrow(db, "0xAgent", "released", 1000.0, 100.0)
    update_reputation_after_escrow(db, "0xAgent", "released", 3000.0, 200.0)
    update_reputation_after_escrow(db, "0xAgent", "refunded", 0.0, 50.0)

    row = db.get_reputation("0xAgent")
    assert row["escrows_completed"] == 2
    assert row["escrows_failed"] == 1
    assert row["escrows_disputed"] == 0
    assert row["total_volume_usd"] == pytest.approx(350.0)
    # avg of 1000, 3000, 0 → 4000/3 ≈ 1333.33
    assert row["avg_delivery_time"] == pytest.approx(4000.0 / 3, rel=1e-4)


def test_delivery_time_running_average(db):
    update_reputation_after_escrow(db, "0xA", "released", 100.0, 0.0)
    update_reputation_after_escrow(db, "0xA", "released", 200.0, 0.0)
    row = db.get_reputation("0xA")
    # avg of 100 and 200 = 150
    assert row["avg_delivery_time"] == pytest.approx(150.0)
