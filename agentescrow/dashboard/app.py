from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from agentescrow.api import create_app as create_api_app
from agentescrow.config import DB_PATH
from agentescrow.db import Database
from agentescrow.reputation import compute_reputation_score

TEMPLATES_DIR = Path(__file__).parent / "templates"


def create_app(db_path=DB_PATH):
    app = create_api_app(db_path=db_path)

    import jinja2
    # cache_size=0 for Python 3.14 compatibility; auto_reload for development
    jinja_env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
        cache_size=0,
        auto_reload=True,
    )
    templates = Jinja2Templates(env=jinja_env)

    @app.get("/", include_in_schema=False)
    def dashboard(request: Request):
        db = Database(db_path)
        db.initialize()
        try:
            escrows = [dict(r) for r in db.get_all_escrows()]
            reps_raw = db.get_all_reputations()
            reputations = []
            for row in reps_raw:
                data = dict(row)
                data["score"] = compute_reputation_score(
                    data["escrows_completed"],
                    data["escrows_failed"],
                    data["escrows_disputed"],
                )
                reputations.append(data)
        finally:
            db.close()

        total = len(escrows)
        active = sum(1 for e in escrows if e["state"] in ("Created", "Delivered"))
        completed = sum(1 for e in escrows if e["state"] == "Released")
        disputed = sum(1 for e in escrows if e["state"] == "Disputed")
        volume = sum(int(e["amount"]) for e in escrows) / 1_000_000

        stats = {
            "total": total,
            "active": active,
            "completed": completed,
            "disputed": disputed,
            "volume": f"{volume:,.2f}",
        }

        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "stats": stats,
                "escrows": escrows,
                "reputations": reputations,
            },
        )

    return app
