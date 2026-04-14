import sqlite3
from pathlib import Path
from typing import Optional


class Database:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def initialize(self) -> None:
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS escrows (
                escrow_id   TEXT PRIMARY KEY,
                buyer       TEXT NOT NULL,
                seller      TEXT NOT NULL,
                token       TEXT NOT NULL,
                amount      TEXT NOT NULL,
                deadline    INTEGER NOT NULL,
                proof_hash  TEXT,
                state       TEXT NOT NULL DEFAULT 'pending',
                tx_hash     TEXT,
                created_at  INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reputation (
                address              TEXT PRIMARY KEY,
                escrows_completed    INTEGER NOT NULL DEFAULT 0,
                escrows_failed       INTEGER NOT NULL DEFAULT 0,
                escrows_disputed     INTEGER NOT NULL DEFAULT 0,
                avg_delivery_time    REAL NOT NULL DEFAULT 0.0,
                total_volume_usd     REAL NOT NULL DEFAULT 0.0,
                last_updated         INTEGER NOT NULL DEFAULT 0
            );
        """)
        self.conn.commit()

    def list_tables(self) -> list[str]:
        cur = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        return [row["name"] for row in cur.fetchall()]

    def insert_escrow(self, data: dict) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO escrows
                (escrow_id, buyer, seller, token, amount, deadline,
                 proof_hash, state, tx_hash, created_at)
            VALUES
                (:escrow_id, :buyer, :seller, :token, :amount, :deadline,
                 :proof_hash, :state, :tx_hash, :created_at)
            """,
            data,
        )
        self.conn.commit()

    def get_escrow(self, escrow_id: str) -> Optional[sqlite3.Row]:
        cur = self.conn.execute(
            "SELECT * FROM escrows WHERE escrow_id = ?", (escrow_id,)
        )
        return cur.fetchone()

    def update_escrow_state(
        self, escrow_id: str, state: str, proof_hash: Optional[str] = None
    ) -> None:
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

    def get_escrows_by_address(self, addr: str) -> list[sqlite3.Row]:
        cur = self.conn.execute(
            "SELECT * FROM escrows WHERE buyer = ? OR seller = ?", (addr, addr)
        )
        return cur.fetchall()

    def get_all_escrows(self) -> list[sqlite3.Row]:
        cur = self.conn.execute("SELECT * FROM escrows")
        return cur.fetchall()

    def upsert_reputation(self, data: dict) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO reputation
                (address, escrows_completed, escrows_failed, escrows_disputed,
                 avg_delivery_time, total_volume_usd, last_updated)
            VALUES
                (:address, :escrows_completed, :escrows_failed, :escrows_disputed,
                 :avg_delivery_time, :total_volume_usd, :last_updated)
            """,
            data,
        )
        self.conn.commit()

    def get_reputation(self, address: str) -> Optional[sqlite3.Row]:
        cur = self.conn.execute(
            "SELECT * FROM reputation WHERE address = ?", (address,)
        )
        return cur.fetchone()

    def get_all_reputations(self) -> list[sqlite3.Row]:
        cur = self.conn.execute("SELECT * FROM reputation")
        return cur.fetchall()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None
