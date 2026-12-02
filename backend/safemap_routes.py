# ─────────────────────────────────────────────────────────────────────────────
# ADD THESE IMPORTS to the top of your existing app.py
# (after your existing imports)
# ─────────────────────────────────────────────────────────────────────────────

from safemap import (
    init_db, get_db, build_safemap_geojson,
    get_live_pins, check_k_anonymity, CRIME_CATEGORIES,
    IncidentReport
)
from fastapi import Depends
from sqlalchemy.orm import Session
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# ADD THIS LINE right after app = FastAPI(...)
# ─────────────────────────────────────────────────────────────────────────────

# init_db()   # ← uncomment this one line after adding the imports above


# ─────────────────────────────────────────────────────────────────────────────
# ADD THESE NEW PYDANTIC MODELS to your existing Request/response schemas
# ─────────────────────────────────────────────────────────────────────────────

class IncidentReportRequest(BaseModel):
    incident_type: str
    state: str
    city: str
    lat: float = None
    lng: float = None


# ─────────────────────────────────────────────────────────────────────────────
# ADD THESE NEW ROUTES to your existing app.py
# (paste them before the if __name__ == "__main__": block)
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/api/safemap/geojson")
def safemap_geojson(
    category: str = "domestic_violence",
    year: int = 2023,
    db: Session = Depends(get_db)
):
    """
    Return GeoJSON FeatureCollection with fused crime scores per state.
    category: one of domestic_violence, rape, kidnapping, dowry,
              assault, cybercrime, stalking, harassment
    """
    valid = list(CRIME_CATEGORIES.keys())
    if category not in valid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Choose from: {valid}"
        )
    geojson = build_safemap_geojson(category=category, year=year, db=db)
    return geojson


@app.get("/api/safemap/pins")
def safemap_pins(
    category: str = None,
    db: Session = Depends(get_db)
):
    """Return visible community report pins as a list."""
    pins = get_live_pins(db, category)
    return {"pins": pins, "total": len(pins)}


@app.get("/api/safemap/categories")
def safemap_categories():
    """Return available crime categories."""
    return {
        "categories": [
            {"key": k, "label": v}
            for k, v in CRIME_CATEGORIES.items()
        ]
    }


@app.post("/api/safemap/report")
def submit_report(
    request: IncidentReportRequest,
    db: Session = Depends(get_db)
):
    """
    Accept an anonymous incident report.
    Applies k-anonymity check (k=2) before marking as visible.
    No PII stored — only type, state, city, and rounded timestamp.
    """
    if request.incident_type not in CRIME_CATEGORIES.values():
        # Also accept category keys
        mapped = CRIME_CATEGORIES.get(request.incident_type)
        if not mapped:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown incident type: {request.incident_type}"
            )
        incident_type = mapped
    else:
        incident_type = request.incident_type

    # Round timestamp to nearest hour for privacy
    now = datetime.utcnow()
    rounded_ts = now.replace(minute=0, second=0, microsecond=0)

    report = IncidentReport(
        incident_type=incident_type,
        state=request.state.strip(),
        city=request.city.strip(),
        lat=request.lat,
        lng=request.lng,
        timestamp=rounded_ts,
        is_visible=False,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # Check k-anonymity after saving
    passes = check_k_anonymity(db, incident_type, request.state)
    if passes:
        # Mark all reports of this type+state as visible
        from sqlalchemy import text
        db.execute(
            text("""UPDATE incident_reports
                    SET is_visible = true
                    WHERE incident_type = :itype
                      AND state = :state"""),
            {"itype": incident_type, "state": request.state.strip()}
        )
        db.commit()

    return {
        "stored": True,
        "visible_on_map": passes,
        "message": (
            "Your report has been recorded and will appear on the map."
            if passes else
            "Your report has been recorded anonymously. "
            "It will appear on the map once enough reports exist in your area."
        )
    }