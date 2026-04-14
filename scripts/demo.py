"""Run a demo escrow cycle: create → deliver → release."""
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agentescrow.config import ESCROW_CONTRACT_ADDRESS, USDT_ADDRESS
from agentescrow.contract import (
    encode_create_escrow, encode_deliver, encode_release,
    call_contract, read_escrow, read_next_escrow_id, run_onchainos,
)
from agentescrow.db import Database
from agentescrow.reputation import update_reputation_after_escrow

DB_PATH = Path.home() / ".agentescrow" / "escrow.db"
WALLET = "0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5"
SELLER = WALLET  # demo: same wallet plays both roles


def main():
    if not ESCROW_CONTRACT_ADDRESS:
        print("Error: Set ESCROW_CONTRACT_ADDRESS in .env first.")
        print("Run: python scripts/deploy.py")
        sys.exit(1)

    db = Database(DB_PATH)
    db.initialize()

    print("=== AgentEscrow Demo ===\n")

    # Step 1: Create escrow (1 USDT, 1 hour timeout)
    next_id = read_next_escrow_id()
    print(f"1. Creating escrow #{next_id} (1 USDT, 1 hour timeout)...")

    calldata = encode_create_escrow(SELLER, USDT_ADDRESS, 1_000_000, 3600)
    tx = call_contract(calldata)
    print(f"   Tx: {tx}")

    db.insert_escrow({
        "escrow_id": next_id,
        "buyer": WALLET,
        "seller": SELLER,
        "token": USDT_ADDRESS,
        "amount": 1_000_000,
        "deadline": int(time.time()) + 3600,
        "proof_hash": "",
        "state": "Created",
        "tx_hash": tx,
        "created_at": int(time.time()),
    })
    print(f"   Escrow #{next_id} created.\n")
    time.sleep(5)

    # Step 2: Deliver proof
    proof = hashlib.sha256(b"demo deliverable: code review output v1").digest()
    print(f"2. Delivering proof: {proof.hex()[:32]}...")

    calldata = encode_deliver(next_id, proof)
    tx = call_contract(calldata)
    print(f"   Tx: {tx}")
    db.update_escrow_state(next_id, "Delivered", proof_hash=proof.hex())
    print(f"   Proof delivered.\n")
    time.sleep(5)

    # Step 3: Release
    print("3. Buyer verifying and releasing funds...")
    calldata = encode_release(next_id)
    tx = call_contract(calldata)
    print(f"   Tx: {tx}")
    db.update_escrow_state(next_id, "Released")
    update_reputation_after_escrow(db, SELLER, "released", delivery_time=5, volume_usd=1.0)
    print(f"   Funds released. Reputation updated.\n")

    # Step 4: Verify on-chain
    time.sleep(3)
    print("4. Reading escrow from chain...")
    on_chain = read_escrow(next_id)
    print(f"   State: {on_chain['state']}")
    print(f"   Proof: {on_chain['proofHash'][:32]}...")

    rep = db.get_reputation(SELLER)
    if rep:
        print(f"\n   Seller reputation: {rep['escrows_completed']} completed, "
              f"${rep['total_volume_usd']:.2f} volume")

    print("\nDemo complete!")
    db.close()


if __name__ == "__main__":
    main()
