# AgentEscrow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a smart contract escrow + Python REST API for trustless agent-to-agent payments on X Layer with auto-verification and reputation tracking.

**Architecture:** Solidity escrow contract deployed on X Layer via Hardhat, Python FastAPI service that interacts with the contract via web3.py/onchainos, SQLite reputation database. Agentic Wallet (ERC-4337, paymaster-sponsored gas) for all on-chain operations.

**Tech Stack:** Solidity, Hardhat, Python 3.10+, FastAPI, web3.py, SQLite, OnchainOS CLI

---

## Key Facts

- **Chain:** X Layer (chain ID 196), RPC: `https://rpc.xlayer.tech`
- **Gas:** Free via ERC-4337 paymaster (Agentic Wallet). No OKB needed.
- **USDT on X Layer:** `0x779ded0c9e1022225f8e0630b35a9b54be713736` (6 decimals)
- **Wallet:** `0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5`
- **Funds available:** ~9 USDT + 0.012 OKB on X Layer
- **Project directory:** `/home/clawd/project/agentescrow`
- **Use `uv` instead of `pip`** for all Python package management.

## File Structure

```
agentescrow/
├── contracts/
│   └── AgentEscrow.sol           # Solidity escrow contract
├── hardhat.config.js             # Hardhat config for X Layer
├── package.json                  # Node deps (hardhat, ethers)
├── agentescrow/
│   ├── __init__.py
│   ├── config.py                 # Chain config, contract address, paths
│   ├── db.py                     # SQLite schema + queries (escrows + reputation)
│   ├── contract.py               # Web3 contract interaction wrapper
│   ├── reputation.py             # Reputation score computation
│   ├── api.py                    # FastAPI REST API
│   └── dashboard/
│       ├── app.py                # Dashboard factory (overview + escrow list)
│       └── templates/
│           ├── base.html
│           └── index.html
├── tests/
│   ├── conftest.py
│   ├── test_db.py
│   ├── test_reputation.py
│   └── test_api.py
├── scripts/
│   ├── deploy.py                 # Compile + deploy via Hardhat + onchainos
│   └── demo.py                   # Run a demo escrow cycle
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

---

## Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `agentescrow/__init__.py`
- Create: `agentescrow/config.py`
- Create: `package.json`
- Create: `hardhat.config.js`

- [ ] **Step 1: Create pyproject.toml**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "agentescrow"
version = "0.1.0"
description = "Trustless escrow for agent-to-agent commerce on X Layer"
requires-python = ">=3.10"
dependencies = [
    "fastapi>=0.110",
    "uvicorn>=0.29",
    "jinja2>=3.1",
    "web3>=7.0",
    "python-dotenv>=1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "httpx>=0.27",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
```

- [ ] **Step 2: Create .env.example**

```
XLAYER_RPC=https://rpc.xlayer.tech
ESCROW_CONTRACT_ADDRESS=
ADMIN_WALLET=0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5
USDT_ADDRESS=0x779ded0c9e1022225f8e0630b35a9b54be713736
DB_PATH=~/.agentescrow/escrow.db
```

- [ ] **Step 3: Create .gitignore**

```
.venv/
*.pyc
__pycache__/
.env
*.db
node_modules/
artifacts/
cache/
```

- [ ] **Step 4: Create agentescrow/__init__.py**

```python
__version__ = "0.1.0"
```

- [ ] **Step 5: Create agentescrow/config.py**

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

XLAYER_CHAIN_ID = 196
XLAYER_RPC = os.environ.get("XLAYER_RPC", "https://rpc.xlayer.tech")
USDT_ADDRESS = os.environ.get("USDT_ADDRESS", "0x779ded0c9e1022225f8e0630b35a9b54be713736")
ESCROW_CONTRACT_ADDRESS = os.environ.get("ESCROW_CONTRACT_ADDRESS", "")
ADMIN_WALLET = os.environ.get("ADMIN_WALLET", "0xc0092a8f2a5ff04a9bd88c8c4cf23a68ec981ef5")
DB_PATH = Path(os.environ.get("DB_PATH", Path.home() / ".agentescrow" / "escrow.db")).expanduser()
```

- [ ] **Step 6: Create package.json**

```json
{
  "name": "agentescrow-contracts",
  "version": "0.1.0",
  "devDependencies": {
    "hardhat": "^3.3.0",
    "@nomicfoundation/hardhat-ethers": "^3.0.0",
    "ethers": "^6.0.0",
    "@openzeppelin/contracts": "^5.0.0"
  }
}
```

- [ ] **Step 7: Create hardhat.config.js**

```javascript
require("@nomicfoundation/hardhat-ethers");

module.exports = {
  solidity: "0.8.24",
  networks: {
    xlayer: {
      url: "https://rpc.xlayer.tech",
      chainId: 196,
    },
  },
};
```

- [ ] **Step 8: Init git, install deps, commit**

```bash
cd /home/clawd/project/agentescrow
git init && git branch -m main
git config user.email "layerx@agent.local"
git config user.name "LayerX Agent"
python3 -m venv .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
npm install
git add -A
git commit -m "feat: project scaffold with config, hardhat, and python deps"
```

---

## Task 2: Solidity Escrow Contract

**Files:**
- Create: `contracts/AgentEscrow.sol`

- [ ] **Step 1: Write the escrow contract**

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

contract AgentEscrow {
    using SafeERC20 for IERC20;

    enum State { Created, Delivered, Released, Refunded, Disputed }

    struct Escrow {
        address buyer;
        address seller;
        address token;
        uint256 amount;
        uint256 deadline;
        bytes32 proofHash;
        State state;
    }

    address public admin;
    uint256 public nextEscrowId;
    mapping(uint256 => Escrow) public escrows;

    event EscrowCreated(uint256 indexed id, address indexed buyer, address indexed seller, uint256 amount, uint256 deadline);
    event ProofDelivered(uint256 indexed id, bytes32 proofHash);
    event FundsReleased(uint256 indexed id, address indexed seller, uint256 amount);
    event FundsRefunded(uint256 indexed id, address indexed buyer, uint256 amount);
    event DisputeRaised(uint256 indexed id);
    event DisputeResolved(uint256 indexed id, address indexed releasedTo);

    modifier onlyBuyer(uint256 escrowId) {
        require(msg.sender == escrows[escrowId].buyer, "Not buyer");
        _;
    }

    modifier onlySeller(uint256 escrowId) {
        require(msg.sender == escrows[escrowId].seller, "Not seller");
        _;
    }

    modifier onlyAdmin() {
        require(msg.sender == admin, "Not admin");
        _;
    }

    constructor() {
        admin = msg.sender;
    }

    function createEscrow(
        address seller,
        address token,
        uint256 amount,
        uint256 timeout
    ) external returns (uint256) {
        require(seller != address(0), "Invalid seller");
        require(amount > 0, "Amount must be > 0");
        require(timeout >= 60, "Timeout too short");

        uint256 id = nextEscrowId++;
        escrows[id] = Escrow({
            buyer: msg.sender,
            seller: seller,
            token: token,
            amount: amount,
            deadline: block.timestamp + timeout,
            proofHash: bytes32(0),
            state: State.Created
        });

        IERC20(token).safeTransferFrom(msg.sender, address(this), amount);
        emit EscrowCreated(id, msg.sender, seller, amount, block.timestamp + timeout);
        return id;
    }

    function deliver(uint256 escrowId, bytes32 proofHash) external onlySeller(escrowId) {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Created, "Wrong state");
        require(block.timestamp <= e.deadline, "Deadline passed");
        require(proofHash != bytes32(0), "Empty proof");

        e.proofHash = proofHash;
        e.state = State.Delivered;
        emit ProofDelivered(escrowId, proofHash);
    }

    function release(uint256 escrowId) external onlyBuyer(escrowId) {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Delivered, "Not delivered");

        e.state = State.Released;
        IERC20(e.token).safeTransfer(e.seller, e.amount);
        emit FundsReleased(escrowId, e.seller, e.amount);
    }

    function refund(uint256 escrowId) external {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Created, "Wrong state");
        require(block.timestamp > e.deadline, "Deadline not passed");

        e.state = State.Refunded;
        IERC20(e.token).safeTransfer(e.buyer, e.amount);
        emit FundsRefunded(escrowId, e.buyer, e.amount);
    }

    function dispute(uint256 escrowId) external onlyBuyer(escrowId) {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Delivered, "Not delivered");

        e.state = State.Disputed;
        emit DisputeRaised(escrowId);
    }

    function resolveDispute(uint256 escrowId, bool releaseToSeller) external onlyAdmin {
        Escrow storage e = escrows[escrowId];
        require(e.state == State.Disputed, "Not disputed");

        address recipient = releaseToSeller ? e.seller : e.buyer;
        e.state = State.Released; // reuse Released state for resolved
        IERC20(e.token).safeTransfer(recipient, e.amount);
        emit DisputeResolved(escrowId, recipient);
    }

    function getEscrow(uint256 escrowId) external view returns (Escrow memory) {
        return escrows[escrowId];
    }
}
```

- [ ] **Step 2: Compile with Hardhat**

```bash
cd /home/clawd/project/agentescrow
npx hardhat compile
```

Expected: Compiles successfully, creates `artifacts/` directory.

- [ ] **Step 3: Commit**

```bash
git add contracts/AgentEscrow.sol
git commit -m "feat: Solidity escrow contract with create/deliver/release/refund/dispute"
```

---

## Task 3: Database Layer

**Files:**
- Create: `agentescrow/db.py`
- Create: `tests/conftest.py`
- Create: `tests/test_db.py`

- [ ] **Step 1: Write database tests**

Create `tests/conftest.py`:

```python
import pytest
from pathlib import Path


@pytest.fixture
def tmp_db_path(tmp_path):
    return tmp_path / "test.db"
```

Create `tests/test_db.py`:

```python
import time
import pytest
from agentescrow.db import Database


@pytest.fixture
def db(tmp_db_path):
    database = Database(tmp_db_path)
    database.initialize()
    return database


def test_initialize_creates_tables(db):
    tables = db.list_tables()
    assert "escrows" in tables
    assert "reputation" in tables


def test_insert_escrow(db):
    esc = {
        "escrow_id": 0,
        "buyer": "0xbuyer",
        "seller": "0xseller",
        "token": "0xusdt",
        "amount": 1000000,
        "deadline": int(time.time()) + 3600,
        "proof_hash": "",
        "state": "Created",
        "tx_hash": "0xtx1",
        "created_at": int(time.time()),
    }
    db.insert_escrow(esc)
    result = db.get_escrow(0)
    assert result["buyer"] == "0xbuyer"
    assert result["state"] == "Created"


def test_update_escrow_state(db):
    db.insert_escrow({
        "escrow_id": 0, "buyer": "0xbuyer", "seller": "0xseller",
        "token": "0xusdt", "amount": 1000000,
        "deadline": int(time.time()) + 3600,
        "proof_hash": "", "state": "Created",
        "tx_hash": "0xtx1", "created_at": int(time.time()),
    })
    db.update_escrow_state(0, "Delivered", proof_hash="0xproof123")
    result = db.get_escrow(0)
    assert result["state"] == "Delivered"
    assert result["proof_hash"] == "0xproof123"


def test_get_escrows_by_address(db):
    now = int(time.time())
    db.insert_escrow({
        "escrow_id": 0, "buyer": "0xalice", "seller": "0xbob",
        "token": "0xusdt", "amount": 1000000, "deadline": now + 3600,
        "proof_hash": "", "state": "Created", "tx_hash": "0xtx1", "created_at": now,
    })
    db.insert_escrow({
        "escrow_id": 1, "buyer": "0xbob", "seller": "0xcharlie",
        "token": "0xusdt", "amount": 2000000, "deadline": now + 3600,
        "proof_hash": "", "state": "Created", "tx_hash": "0xtx2", "created_at": now,
    })
    alice_escrows = db.get_escrows_by_address("0xalice")
    assert len(alice_escrows) == 1
    bob_escrows = db.get_escrows_by_address("0xbob")
    assert len(bob_escrows) == 2  # buyer in one, seller in other


def test_upsert_reputation(db):
    db.upsert_reputation({
        "address": "0xseller",
        "escrows_completed": 5,
        "escrows_failed": 1,
        "escrows_disputed": 0,
        "avg_delivery_time": 120,
        "total_volume_usd": 50.0,
        "last_updated": int(time.time()),
    })
    rep = db.get_reputation("0xseller")
    assert rep["escrows_completed"] == 5
    assert rep["total_volume_usd"] == 50.0


def test_get_reputation_not_found(db):
    rep = db.get_reputation("0xnonexistent")
    assert rep is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/clawd/project/agentescrow && source .venv/bin/activate && python -m pytest tests/test_db.py -v`
Expected: FAIL

- [ ] **Step 3: Implement db.py**

```python
import sqlite3
from pathlib import Path


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row

    def initialize(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS escrows (
                escrow_id INTEGER PRIMARY KEY,
                buyer TEXT NOT NULL,
                seller TEXT NOT NULL,
                token TEXT NOT NULL,
                amount INTEGER NOT NULL,
                deadline INTEGER NOT NULL,
                proof_hash TEXT DEFAULT '',
                state TEXT NOT NULL DEFAULT 'Created',
                tx_hash TEXT,
                created_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_escrow_buyer ON escrows(buyer);
            CREATE INDEX IF NOT EXISTS idx_escrow_seller ON escrows(seller);
            CREATE INDEX IF NOT EXISTS idx_escrow_state ON escrows(state);

            CREATE TABLE IF NOT EXISTS reputation (
                address TEXT PRIMARY KEY,
                escrows_completed INTEGER DEFAULT 0,
                escrows_failed INTEGER DEFAULT 0,
                escrows_disputed INTEGER DEFAULT 0,
                avg_delivery_time REAL DEFAULT 0,
                total_volume_usd REAL DEFAULT 0,
                last_updated INTEGER
            );
        """)

    def list_tables(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        return [r["name"] for r in rows]

    def insert_escrow(self, esc: dict):
        self.conn.execute(
            """INSERT OR REPLACE INTO escrows
            (escrow_id, buyer, seller, token, amount, deadline,
             proof_hash, state, tx_hash, created_at)
            VALUES (:escrow_id, :buyer, :seller, :token, :amount,
                    :deadline, :proof_hash, :state, :tx_hash, :created_at)""",
            esc,
        )
        self.conn.commit()

    def get_escrow(self, escrow_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM escrows WHERE escrow_id = ?", (escrow_id,)
        ).fetchone()
        return dict(row) if row else None

    def update_escrow_state(self, escrow_id: int, state: str, proof_hash: str | None = None):
        if proof_hash is not None:
            self.conn.execute(
                "UPDATE escrows SET state = ?, proof_hash = ? WHERE escrow_id = ?",
                (state, proof_hash, escrow_id),
            )
        else:
            self.conn.execute(
                "UPDATE escrows SET state = ? WHERE escrow_id = ?",
                (state, escrow_id),
            )
        self.conn.commit()

    def get_escrows_by_address(self, address: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM escrows WHERE buyer = ? OR seller = ? ORDER BY created_at DESC",
            (address, address),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_escrows(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM escrows ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def upsert_reputation(self, rep: dict):
        self.conn.execute(
            """INSERT INTO reputation
            (address, escrows_completed, escrows_failed, escrows_disputed,
             avg_delivery_time, total_volume_usd, last_updated)
            VALUES (:address, :escrows_completed, :escrows_failed, :escrows_disputed,
                    :avg_delivery_time, :total_volume_usd, :last_updated)
            ON CONFLICT(address) DO UPDATE SET
                escrows_completed = :escrows_completed,
                escrows_failed = :escrows_failed,
                escrows_disputed = :escrows_disputed,
                avg_delivery_time = :avg_delivery_time,
                total_volume_usd = :total_volume_usd,
                last_updated = :last_updated""",
            rep,
        )
        self.conn.commit()

    def get_reputation(self, address: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM reputation WHERE address = ?", (address,)
        ).fetchone()
        return dict(row) if row else None

    def get_all_reputations(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM reputation ORDER BY escrows_completed DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self):
        self.conn.close()
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_db.py -v`
Expected: All pass

- [ ] **Step 5: Commit**

```bash
git add agentescrow/db.py tests/conftest.py tests/test_db.py
git commit -m "feat: SQLite database for escrows and reputation"
```

---

## Task 4: Reputation Module

**Files:**
- Create: `agentescrow/reputation.py`
- Create: `tests/test_reputation.py`

- [ ] **Step 1: Write reputation tests**

Create `tests/test_reputation.py`:

```python
import time
import pytest
from agentescrow.db import Database
from agentescrow.reputation import compute_reputation_score, update_reputation_after_escrow


@pytest.fixture
def db(tmp_db_path):
    database = Database(tmp_db_path)
    database.initialize()
    return database


def test_score_no_history():
    score = compute_reputation_score(completed=0, failed=0, disputed=0)
    assert score == 0


def test_score_perfect():
    score = compute_reputation_score(completed=10, failed=0, disputed=0)
    assert score == 100


def test_score_with_failures():
    score = compute_reputation_score(completed=7, failed=3, disputed=0)
    assert score == 70


def test_score_with_disputes():
    score = compute_reputation_score(completed=8, failed=1, disputed=1)
    assert score == 80


def test_update_after_release(db):
    update_reputation_after_escrow(
        db, address="0xseller", outcome="released",
        delivery_time=60, volume_usd=5.0,
    )
    rep = db.get_reputation("0xseller")
    assert rep["escrows_completed"] == 1
    assert rep["avg_delivery_time"] == 60.0
    assert rep["total_volume_usd"] == 5.0


def test_update_after_refund(db):
    update_reputation_after_escrow(
        db, address="0xseller", outcome="refunded",
        delivery_time=0, volume_usd=5.0,
    )
    rep = db.get_reputation("0xseller")
    assert rep["escrows_failed"] == 1


def test_update_cumulative(db):
    for i in range(3):
        update_reputation_after_escrow(
            db, address="0xseller", outcome="released",
            delivery_time=60 + i * 10, volume_usd=5.0,
        )
    rep = db.get_reputation("0xseller")
    assert rep["escrows_completed"] == 3
    assert rep["total_volume_usd"] == 15.0
    assert rep["avg_delivery_time"] == pytest.approx(70.0)  # (60+70+80)/3
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_reputation.py -v`
Expected: FAIL

- [ ] **Step 3: Implement reputation.py**

```python
import time
from agentescrow.db import Database


def compute_reputation_score(completed: int, failed: int, disputed: int) -> int:
    total = completed + failed + disputed
    if total == 0:
        return 0
    return round(completed / total * 100)


def update_reputation_after_escrow(
    db: Database,
    address: str,
    outcome: str,
    delivery_time: float,
    volume_usd: float,
):
    existing = db.get_reputation(address)

    if existing:
        completed = existing["escrows_completed"]
        failed = existing["escrows_failed"]
        disputed = existing["escrows_disputed"]
        old_avg = existing["avg_delivery_time"]
        old_volume = existing["total_volume_usd"]
    else:
        completed = 0
        failed = 0
        disputed = 0
        old_avg = 0.0
        old_volume = 0.0

    if outcome == "released":
        completed += 1
        # Running average of delivery time
        total_delivered = completed
        old_avg = ((old_avg * (total_delivered - 1)) + delivery_time) / total_delivered
    elif outcome == "refunded":
        failed += 1
    elif outcome == "disputed":
        disputed += 1

    db.upsert_reputation({
        "address": address,
        "escrows_completed": completed,
        "escrows_failed": failed,
        "escrows_disputed": disputed,
        "avg_delivery_time": old_avg,
        "total_volume_usd": old_volume + volume_usd,
        "last_updated": int(time.time()),
    })
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_reputation.py -v`
Expected: All pass

- [ ] **Step 5: Commit**

```bash
git add agentescrow/reputation.py tests/test_reputation.py
git commit -m "feat: reputation scoring and update logic"
```

---

## Task 5: Contract Interaction Wrapper

**Files:**
- Create: `agentescrow/contract.py`

- [ ] **Step 1: Implement contract.py**

This wraps web3.py calls to the deployed contract. Since the Agentic Wallet uses ERC-4337 (account abstraction), we can't sign transactions directly with web3.py — we need to use `onchainos wallet contract-call` for writes. Web3.py is used for reads only.

```python
import json
import subprocess
from pathlib import Path

from web3 import Web3

from agentescrow.config import XLAYER_RPC, ESCROW_CONTRACT_ADDRESS, USDT_ADDRESS


def get_web3() -> Web3:
    return Web3(Web3.HTTPProvider(XLAYER_RPC))


def get_contract_abi() -> list:
    artifact_path = Path(__file__).parent.parent / "artifacts" / "contracts" / "AgentEscrow.sol" / "AgentEscrow.json"
    with open(artifact_path) as f:
        return json.load(f)["abi"]


def get_contract(w3: Web3 | None = None):
    if w3 is None:
        w3 = get_web3()
    return w3.eth.contract(
        address=Web3.to_checksum_address(ESCROW_CONTRACT_ADDRESS),
        abi=get_contract_abi(),
    )


def read_escrow(escrow_id: int) -> dict:
    contract = get_contract()
    result = contract.functions.getEscrow(escrow_id).call()
    return {
        "buyer": result[0],
        "seller": result[1],
        "token": result[2],
        "amount": result[3],
        "deadline": result[4],
        "proofHash": result[5].hex(),
        "state": ["Created", "Delivered", "Released", "Refunded", "Disputed"][result[6]],
    }


def read_next_escrow_id() -> int:
    contract = get_contract()
    return contract.functions.nextEscrowId().call()


def run_onchainos(*args: str, timeout: int = 60) -> dict:
    result = subprocess.run(
        ["onchainos", *args],
        capture_output=True, text=True, timeout=timeout,
    )
    if not result.stdout.strip():
        raise RuntimeError(f"onchainos returned no output. stderr: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    if not data.get("ok"):
        raise RuntimeError(data.get("error", "Unknown error"))
    return data


def call_contract(function_name: str, calldata: str, value: str = "0") -> str:
    """Call the escrow contract via onchainos wallet contract-call. Returns tx hash."""
    result = run_onchainos(
        "wallet", "contract-call",
        "--chain", "xlayer",
        "--to", ESCROW_CONTRACT_ADDRESS,
        "--input-data", calldata,
        "--amt", value,
        "--force",
    )
    return result["data"]["txHash"]


def encode_create_escrow(seller: str, token: str, amount: int, timeout: int) -> str:
    contract = get_contract()
    return contract.functions.createEscrow(
        Web3.to_checksum_address(seller),
        Web3.to_checksum_address(token),
        amount,
        timeout,
    )._encode_transaction_data()


def encode_deliver(escrow_id: int, proof_hash: bytes) -> str:
    contract = get_contract()
    return contract.functions.deliver(escrow_id, proof_hash)._encode_transaction_data()


def encode_release(escrow_id: int) -> str:
    contract = get_contract()
    return contract.functions.release(escrow_id)._encode_transaction_data()


def encode_refund(escrow_id: int) -> str:
    contract = get_contract()
    return contract.functions.refund(escrow_id)._encode_transaction_data()


def encode_dispute(escrow_id: int) -> str:
    contract = get_contract()
    return contract.functions.dispute(escrow_id)._encode_transaction_data()
```

- [ ] **Step 2: Verify it loads without error**

Run: `python -c "from agentescrow.contract import get_web3; print(get_web3().eth.chain_id)"`
Expected: `196`

- [ ] **Step 3: Commit**

```bash
git add agentescrow/contract.py
git commit -m "feat: contract interaction wrapper using web3.py reads + onchainos writes"
```

---

## Task 6: REST API

**Files:**
- Create: `agentescrow/api.py`
- Create: `tests/test_api.py`

- [ ] **Step 1: Write API tests**

Create `tests/test_api.py`:

```python
import time
import json
import pytest
from fastapi.testclient import TestClient
from agentescrow.db import Database
from agentescrow.api import create_app


@pytest.fixture
def db(tmp_db_path):
    database = Database(tmp_db_path)
    database.initialize()
    return database


@pytest.fixture
def client(db, tmp_db_path):
    app = create_app(db_path=tmp_db_path)
    return TestClient(app)


def test_get_escrow_not_found(client):
    resp = client.get("/escrow/999")
    assert resp.status_code == 404


def test_list_escrows_empty(client):
    resp = client.get("/escrows?address=0xtest")
    assert resp.status_code == 200
    assert resp.json() == []


def test_reputation_not_found(client):
    resp = client.get("/reputation/0xtest")
    assert resp.status_code == 404


def test_list_escrows_with_data(client, db):
    now = int(time.time())
    db.insert_escrow({
        "escrow_id": 0, "buyer": "0xalice", "seller": "0xbob",
        "token": "0xusdt", "amount": 1000000, "deadline": now + 3600,
        "proof_hash": "", "state": "Created", "tx_hash": "0xtx1",
        "created_at": now,
    })
    resp = client.get("/escrows?address=0xalice")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["buyer"] == "0xalice"


def test_get_reputation_with_data(client, db):
    db.upsert_reputation({
        "address": "0xbob",
        "escrows_completed": 10,
        "escrows_failed": 2,
        "escrows_disputed": 1,
        "avg_delivery_time": 45.0,
        "total_volume_usd": 100.0,
        "last_updated": int(time.time()),
    })
    resp = client.get("/reputation/0xbob")
    assert resp.status_code == 200
    data = resp.json()
    assert data["escrows_completed"] == 10
    assert data["score"] == 77  # 10/(10+2+1)*100
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_api.py -v`
Expected: FAIL

- [ ] **Step 3: Implement api.py**

```python
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agentescrow.config import DB_PATH
from agentescrow.db import Database
from agentescrow.reputation import compute_reputation_score


class EscrowCreate(BaseModel):
    seller: str
    amount: int
    timeout: int = 3600


class DeliverProof(BaseModel):
    proof_hash: str


def create_app(db_path: Path = DB_PATH) -> FastAPI:
    app = FastAPI(title="AgentEscrow API")

    def get_db() -> Database:
        db = Database(db_path)
        db.initialize()
        return db

    @app.get("/escrow/{escrow_id}")
    async def get_escrow(escrow_id: int):
        db = get_db()
        esc = db.get_escrow(escrow_id)
        db.close()
        if not esc:
            raise HTTPException(404, "Escrow not found")
        return esc

    @app.get("/escrows")
    async def list_escrows(address: str | None = None):
        db = get_db()
        if address:
            escrows = db.get_escrows_by_address(address)
        else:
            escrows = db.get_all_escrows()
        db.close()
        return escrows

    @app.get("/reputation/{address}")
    async def get_reputation(address: str):
        db = get_db()
        rep = db.get_reputation(address)
        db.close()
        if not rep:
            raise HTTPException(404, "No reputation data")
        score = compute_reputation_score(
            rep["escrows_completed"],
            rep["escrows_failed"],
            rep["escrows_disputed"],
        )
        return {**rep, "score": score}

    @app.get("/reputations")
    async def list_reputations():
        db = get_db()
        reps = db.get_all_reputations()
        db.close()
        return [
            {**r, "score": compute_reputation_score(
                r["escrows_completed"], r["escrows_failed"], r["escrows_disputed"]
            )}
            for r in reps
        ]

    return app
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_api.py -v`
Expected: All pass

- [ ] **Step 5: Commit**

```bash
git add agentescrow/api.py tests/test_api.py
git commit -m "feat: FastAPI REST API for escrows and reputation"
```

---

## Task 7: Dashboard

**Files:**
- Create: `agentescrow/dashboard/__init__.py`
- Create: `agentescrow/dashboard/app.py`
- Create: `agentescrow/dashboard/templates/base.html`
- Create: `agentescrow/dashboard/templates/index.html`

- [ ] **Step 1: Create dashboard app**

Create `agentescrow/dashboard/__init__.py` (empty file).

Create `agentescrow/dashboard/app.py`:

```python
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from agentescrow.config import DB_PATH
from agentescrow.db import Database
from agentescrow.reputation import compute_reputation_score
from agentescrow.api import create_app as create_api_app

TEMPLATES_DIR = Path(__file__).parent / "templates"


def create_app(db_path: Path = DB_PATH) -> FastAPI:
    app = create_api_app(db_path=db_path)

    # Jinja2 workaround for Python 3.14 compatibility
    import jinja2
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=True,
        cache_size=0,
    )
    templates = Jinja2Templates(env=env)

    def get_db() -> Database:
        db = Database(db_path)
        db.initialize()
        return db

    @app.get("/", response_class=HTMLResponse)
    async def dashboard(request: Request):
        db = get_db()
        escrows = db.get_all_escrows()
        reps = db.get_all_reputations()
        db.close()

        rep_with_scores = [
            {**r, "score": compute_reputation_score(
                r["escrows_completed"], r["escrows_failed"], r["escrows_disputed"]
            )}
            for r in reps
        ]

        stats = {
            "total_escrows": len(escrows),
            "active": sum(1 for e in escrows if e["state"] in ("Created", "Delivered")),
            "completed": sum(1 for e in escrows if e["state"] == "Released"),
            "disputed": sum(1 for e in escrows if e["state"] == "Disputed"),
            "refunded": sum(1 for e in escrows if e["state"] == "Refunded"),
            "total_volume": sum(e["amount"] for e in escrows) / 1e6,
        }

        return templates.TemplateResponse(request, "index.html", {
            "stats": stats,
            "escrows": escrows,
            "reputations": rep_with_scores,
        })

    return app
```

- [ ] **Step 2: Create base.html**

Create `agentescrow/dashboard/templates/base.html`:

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>AgentEscrow — {% block title %}Dashboard{% endblock %}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace; background: #0a0a0a; color: #e0e0e0; }
        nav { background: #111; border-bottom: 1px solid #333; padding: 1rem 2rem; display: flex; gap: 2rem; align-items: center; }
        nav .logo { font-weight: bold; font-size: 1.2rem; color: #ffa726; }
        main { max-width: 1200px; margin: 2rem auto; padding: 0 2rem; }
        h1 { font-size: 1.5rem; margin-bottom: 1.5rem; color: #fff; }
        h2 { font-size: 1.2rem; margin: 2rem 0 1rem; color: #ccc; }
        .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
        .card { background: #1a1a1a; border: 1px solid #333; border-radius: 8px; padding: 1.2rem; }
        .card .label { font-size: 0.8rem; color: #888; text-transform: uppercase; margin-bottom: 0.3rem; }
        .card .value { font-size: 1.5rem; font-weight: bold; color: #ffa726; }
        table { width: 100%; border-collapse: collapse; background: #1a1a1a; border: 1px solid #333; border-radius: 8px; overflow: hidden; margin-bottom: 2rem; }
        th { background: #222; text-align: left; padding: 0.8rem 1rem; font-size: 0.8rem; color: #888; text-transform: uppercase; }
        td { padding: 0.8rem 1rem; border-top: 1px solid #222; font-size: 0.9rem; }
        tr:hover { background: #1e1e1e; }
        .state { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; font-weight: bold; }
        .state-Created { background: #0d47a1; color: #90caf9; }
        .state-Delivered { background: #e65100; color: #ffcc80; }
        .state-Released { background: #1b5e20; color: #a5d6a7; }
        .state-Refunded { background: #4a148c; color: #ce93d8; }
        .state-Disputed { background: #b71c1c; color: #ef9a9a; }
        .score { font-weight: bold; }
        .score-high { color: #a5d6a7; }
        .score-med { color: #ffcc80; }
        .score-low { color: #ef9a9a; }
        .addr { font-family: monospace; font-size: 0.8rem; color: #90caf9; }
    </style>
</head>
<body>
    <nav>
        <span class="logo">AgentEscrow</span>
    </nav>
    <main>{% block content %}{% endblock %}</main>
</body>
</html>
```

- [ ] **Step 3: Create index.html**

Create `agentescrow/dashboard/templates/index.html`:

```html
{% extends "base.html" %}
{% block content %}
<h1>Escrow Dashboard</h1>
<div class="cards">
    <div class="card">
        <div class="label">Total Escrows</div>
        <div class="value">{{ stats.total_escrows }}</div>
    </div>
    <div class="card">
        <div class="label">Active</div>
        <div class="value">{{ stats.active }}</div>
    </div>
    <div class="card">
        <div class="label">Completed</div>
        <div class="value">{{ stats.completed }}</div>
    </div>
    <div class="card">
        <div class="label">Disputed</div>
        <div class="value">{{ stats.disputed }}</div>
    </div>
    <div class="card">
        <div class="label">Total Volume</div>
        <div class="value">${{ "%.2f"|format(stats.total_volume) }}</div>
    </div>
</div>

<h2>Escrows</h2>
<table>
    <thead>
        <tr><th>ID</th><th>Buyer</th><th>Seller</th><th>Amount</th><th>State</th><th>Deadline</th></tr>
    </thead>
    <tbody>
    {% for e in escrows %}
        <tr>
            <td>{{ e.escrow_id }}</td>
            <td class="addr">{{ e.buyer[:16] }}...</td>
            <td class="addr">{{ e.seller[:16] }}...</td>
            <td>${{ "%.2f"|format(e.amount / 1000000) }}</td>
            <td><span class="state state-{{ e.state }}">{{ e.state }}</span></td>
            <td>{{ e.deadline }}</td>
        </tr>
    {% endfor %}
    {% if not escrows %}
        <tr><td colspan="6" style="text-align:center;color:#666">No escrows yet</td></tr>
    {% endif %}
    </tbody>
</table>

<h2>Reputation</h2>
<table>
    <thead>
        <tr><th>Address</th><th>Score</th><th>Completed</th><th>Failed</th><th>Disputed</th><th>Avg Delivery</th><th>Volume</th></tr>
    </thead>
    <tbody>
    {% for r in reputations %}
        {% set sc = "score-high" if r.score >= 70 else ("score-med" if r.score >= 40 else "score-low") %}
        <tr>
            <td class="addr">{{ r.address[:16] }}...</td>
            <td><span class="score {{ sc }}">{{ r.score }}%</span></td>
            <td>{{ r.escrows_completed }}</td>
            <td>{{ r.escrows_failed }}</td>
            <td>{{ r.escrows_disputed }}</td>
            <td>{{ "%.0f"|format(r.avg_delivery_time) }}s</td>
            <td>${{ "%.2f"|format(r.total_volume_usd) }}</td>
        </tr>
    {% endfor %}
    {% if not reputations %}
        <tr><td colspan="7" style="text-align:center;color:#666">No reputation data yet</td></tr>
    {% endif %}
    </tbody>
</table>
{% endblock %}
```

- [ ] **Step 4: Test dashboard loads**

Run: `python -c "from agentescrow.dashboard.app import create_app; print('OK')"`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add agentescrow/dashboard/
git commit -m "feat: dashboard with escrow list, stats, and reputation table"
```

---

## Task 8: Deploy Script & Demo

**Files:**
- Create: `scripts/deploy.py`
- Create: `scripts/demo.py`

- [ ] **Step 1: Create deploy script**

Create `scripts/deploy.py`:

```python
"""Deploy AgentEscrow contract to X Layer via Hardhat + onchainos."""
import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


def compile_contract():
    print("Compiling contract...")
    result = subprocess.run(
        ["npx", "hardhat", "compile"],
        cwd=str(PROJECT_ROOT),
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"Compile failed: {result.stderr}")
        sys.exit(1)
    print("Compilation successful.")


def get_bytecode() -> str:
    artifact_path = PROJECT_ROOT / "artifacts" / "contracts" / "AgentEscrow.sol" / "AgentEscrow.json"
    with open(artifact_path) as f:
        artifact = json.load(f)
    return artifact["bytecode"]


def deploy():
    compile_contract()
    bytecode = get_bytecode()

    print("Deploying to X Layer via onchainos...")
    result = subprocess.run(
        [
            "onchainos", "wallet", "contract-call",
            "--chain", "xlayer",
            "--to", "0x0000000000000000000000000000000000000000",
            "--input-data", bytecode,
            "--amt", "0",
            "--force",
        ],
        capture_output=True, text=True, timeout=120,
    )

    if not result.stdout.strip():
        print(f"Deploy failed. stderr: {result.stderr}")
        sys.exit(1)

    data = json.loads(result.stdout)
    if not data.get("ok"):
        print(f"Deploy failed: {data.get('error', 'Unknown')}")
        sys.exit(1)

    tx_hash = data["data"]["txHash"]
    print(f"Deploy tx: {tx_hash}")
    print("Waiting for receipt...")

    # Get contract address from receipt
    import time
    time.sleep(5)
    receipt_result = subprocess.run(
        ["curl", "-s", "https://rpc.xlayer.tech",
         "-X", "POST", "-H", "Content-Type: application/json",
         "-d", json.dumps({
             "jsonrpc": "2.0",
             "method": "eth_getTransactionReceipt",
             "params": [tx_hash],
             "id": 1,
         })],
        capture_output=True, text=True, timeout=30,
    )
    receipt = json.loads(receipt_result.stdout)
    if receipt.get("result") and receipt["result"].get("contractAddress"):
        addr = receipt["result"]["contractAddress"]
        print(f"\nContract deployed at: {addr}")
        print(f"\nAdd to .env:\nESCROW_CONTRACT_ADDRESS={addr}")
    else:
        print(f"Could not get contract address. Check tx: {tx_hash}")
        print(f"Receipt: {json.dumps(receipt, indent=2)[:500]}")


if __name__ == "__main__":
    deploy()
```

- [ ] **Step 2: Create demo script**

Create `scripts/demo.py`:

```python
"""Run a demo escrow cycle — create, deliver, release."""
import hashlib
import json
import time
import sys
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
# For demo, buyer and seller are the same wallet
SELLER = WALLET


def main():
    if not ESCROW_CONTRACT_ADDRESS:
        print("Set ESCROW_CONTRACT_ADDRESS in .env first. Run scripts/deploy.py.")
        sys.exit(1)

    db = Database(DB_PATH)
    db.initialize()

    print("=== AgentEscrow Demo ===\n")

    # Step 1: Approve USDT spending
    print("1. Approving USDT for escrow contract...")
    approve_data = run_onchainos(
        "swap", "approve",
        "--token", USDT_ADDRESS,
        "--amount", "1000000",  # 1 USDT
        "--chain", "xlayer",
    )
    print(f"   Approval ready.\n")

    # Step 2: Create escrow
    next_id = read_next_escrow_id()
    print(f"2. Creating escrow #{next_id} (1 USDT, 1 hour timeout)...")
    calldata = encode_create_escrow(SELLER, USDT_ADDRESS, 1000000, 3600)
    tx = call_contract("createEscrow", calldata)
    print(f"   Tx: {tx}")

    # Record in DB
    db.insert_escrow({
        "escrow_id": next_id,
        "buyer": WALLET,
        "seller": SELLER,
        "token": USDT_ADDRESS,
        "amount": 1000000,
        "deadline": int(time.time()) + 3600,
        "proof_hash": "",
        "state": "Created",
        "tx_hash": tx,
        "created_at": int(time.time()),
    })
    print(f"   Escrow #{next_id} created.\n")

    time.sleep(3)

    # Step 3: Deliver proof
    proof = hashlib.sha256(b"demo code review output v1").digest()
    print(f"3. Delivering proof: {proof.hex()[:16]}...")
    calldata = encode_deliver(next_id, proof)
    tx = call_contract("deliver", calldata)
    print(f"   Tx: {tx}")
    db.update_escrow_state(next_id, "Delivered", proof_hash=proof.hex())
    print(f"   Proof delivered.\n")

    time.sleep(3)

    # Step 4: Release
    print("4. Buyer verifying and releasing funds...")
    calldata = encode_release(next_id)
    tx = call_contract("release", calldata)
    print(f"   Tx: {tx}")
    db.update_escrow_state(next_id, "Released")

    # Update reputation
    update_reputation_after_escrow(db, SELLER, "released", delivery_time=3, volume_usd=1.0)
    print(f"   Funds released. Reputation updated.\n")

    # Step 5: Read from chain
    print("5. Reading escrow from chain...")
    on_chain = read_escrow(next_id)
    print(f"   State: {on_chain['state']}")
    print(f"   Proof: {on_chain['proofHash'][:16]}...")

    rep = db.get_reputation(SELLER)
    if rep:
        print(f"\n   Seller reputation: {rep['escrows_completed']} completed, "
              f"{rep['total_volume_usd']:.2f} USD volume")

    print("\nDemo complete!")
    db.close()


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Commit**

```bash
git add scripts/
git commit -m "feat: deploy and demo scripts for X Layer"
```

---

## Task 9: README & Final

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create README**

```markdown
# AgentEscrow

Trustless escrow for agent-to-agent commerce on X Layer.

Agents accept jobs and don't deliver. 34% silent failure rate. AgentEscrow fixes this: deposit funds into a smart contract, release on verified delivery, automatic refund on timeout.

## How It Works

1. **Buyer** creates escrow → deposits USDT into smart contract with timeout
2. **Seller** delivers → submits proof hash on-chain
3. **Buyer** verifies → checks proof, releases payment
4. If no delivery → automatic refund after timeout
5. If dispute → admin resolves (v1), decentralized arbitration (v2)

Every escrow builds **reputation** for both parties.

## Quick Start

```bash
# Install
pip install -e ".[dev]"
npm install

# Deploy contract to X Layer
python scripts/deploy.py

# Add contract address to .env
echo "ESCROW_CONTRACT_ADDRESS=0x..." >> .env

# Run demo escrow cycle
python scripts/demo.py

# Start API + dashboard
uvicorn agentescrow.dashboard.app:create_app --factory --port 8080
```

## API

```bash
# Get escrow
GET /escrow/{id}

# List escrows for an address
GET /escrows?address=0x...

# Get reputation
GET /reputation/{address}

# Dashboard
GET /
```

## On-Chain (X Layer)

- Contract: `AgentEscrow.sol` (Solidity)
- Gas: Free (ERC-4337 paymaster)
- Token: USDT on X Layer
- Each escrow = 3-4 on-chain transactions

## Tech Stack

- Solidity + Hardhat (smart contract)
- Python + FastAPI (API + dashboard)
- SQLite (reputation tracking)
- OnchainOS (wallet, contract calls)
- X Layer (chain ID 196, zero gas)

## Hackathon

Built for the OKX Build X AI Hackathon (Skill Arena track).
```

- [ ] **Step 2: Run full test suite**

Run: `python -m pytest tests/ -v`
Expected: All pass

- [ ] **Step 3: Commit and push**

```bash
git add README.md
git commit -m "docs: README with quick start and API reference"
gh repo create agentescrow --public --description "Trustless escrow for agent-to-agent commerce on X Layer" --source . --push
```
