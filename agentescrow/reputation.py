import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agentescrow.db import Database


def compute_reputation_score(completed: int, failed: int, disputed: int) -> int:
    """Return an integer score 0-100. Returns 0 if no history."""
    total = completed + failed + disputed
    if total == 0:
        return 0
    return round(completed / total * 100)


def update_reputation_after_escrow(
    db: "Database",
    address: str,
    outcome: str,
    delivery_time: float,
    volume_usd: float,
) -> None:
    """
    Update (or create) the reputation record for *address* after an escrow
    resolves.

    outcome: one of "released", "refunded", "disputed"
    delivery_time: seconds (or any consistent unit) taken to complete
    volume_usd: USD value of the escrow
    """
    existing = db.get_reputation(address)
    if existing is not None:
        rec = dict(existing)
    else:
        rec = {
            "address": address,
            "escrows_completed": 0,
            "escrows_failed": 0,
            "escrows_disputed": 0,
            "avg_delivery_time": 0.0,
            "total_volume_usd": 0.0,
            "last_updated": 0,
        }

    if outcome == "released":
        rec["escrows_completed"] += 1
    elif outcome == "refunded":
        rec["escrows_failed"] += 1
    elif outcome == "disputed":
        rec["escrows_disputed"] += 1

    # Running average: new_avg = (old_avg * old_count + new_value) / new_count
    total_before = (
        (rec["escrows_completed"] - (1 if outcome == "released" else 0))
        + (rec["escrows_failed"] - (1 if outcome == "refunded" else 0))
        + (rec["escrows_disputed"] - (1 if outcome == "disputed" else 0))
    )
    new_total = total_before + 1
    rec["avg_delivery_time"] = (
        rec["avg_delivery_time"] * total_before + delivery_time
    ) / new_total

    rec["total_volume_usd"] = rec["total_volume_usd"] + volume_usd
    rec["last_updated"] = int(time.time())

    db.upsert_reputation(rec)
