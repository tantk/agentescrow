from fastapi import FastAPI, HTTPException

from agentescrow.config import DB_PATH
from agentescrow.db import Database
from agentescrow.reputation import compute_reputation_score


def create_app(db_path=DB_PATH) -> FastAPI:
    app = FastAPI(title="AgentEscrow API")

    @app.get("/escrow/{escrow_id}")
    def get_escrow(escrow_id: str):
        db = Database(db_path)
        db.initialize()
        try:
            row = db.get_escrow(escrow_id)
            if row is None:
                raise HTTPException(status_code=404, detail="Escrow not found")
            return dict(row)
        finally:
            db.close()

    @app.get("/escrows")
    def list_escrows(address: str = None):
        db = Database(db_path)
        db.initialize()
        try:
            if address:
                rows = db.get_escrows_by_address(address)
            else:
                rows = db.get_all_escrows()
            return [dict(r) for r in rows]
        finally:
            db.close()

    @app.get("/reputation/{address}")
    def get_reputation(address: str):
        db = Database(db_path)
        db.initialize()
        try:
            row = db.get_reputation(address)
            if row is None:
                raise HTTPException(status_code=404, detail="Reputation not found")
            data = dict(row)
            data["score"] = compute_reputation_score(
                data["escrows_completed"],
                data["escrows_failed"],
                data["escrows_disputed"],
            )
            return data
        finally:
            db.close()

    @app.get("/reputations")
    def list_reputations():
        db = Database(db_path)
        db.initialize()
        try:
            rows = db.get_all_reputations()
            result = []
            for row in rows:
                data = dict(row)
                data["score"] = compute_reputation_score(
                    data["escrows_completed"],
                    data["escrows_failed"],
                    data["escrows_disputed"],
                )
                result.append(data)
            return result
        finally:
            db.close()

    return app
