import os
import shutil
import requests
import uuid

from fastapi.responses import Response

from services.pdf_service import generate_pdf_report


from fastapi.middleware.cors import CORSMiddleware

from pathlib import Path

from fastapi.staticfiles import StaticFiles

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Query
)

from services.ai_orchestrator import run_analysis

from services.satellite_service import search_satellite

from services.satellite_manager import (
    get_satellite_config,
    get_all_satellites
)

from services.database_service import (
    save_report,
    get_report,
    get_all_reports
)

from services.change_detection_service import compare_reports


# ===================================
# FASTAPI APPLICATION
# ===================================

app = FastAPI(
    title="GeoPulse API",
    description="Multi-Satellite Environmental Intelligence Platform",
    version="1.5.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===================================
# STATIC CHANGE MAP IMAGE SERVING
# ===================================

PROJECT_ROOT = Path(__file__).resolve().parent

CHANGE_MAP_DIR = PROJECT_ROOT / "uploads" / "change_maps"

CHANGE_MAP_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/change-maps",
    StaticFiles(directory=str(CHANGE_MAP_DIR)),
    name="change-maps"
)

# ===================================
# HOME
# ===================================

@app.get("/")
def home():
    return {
        "message": "Welcome to GeoPulse",
        "status": "Backend running successfully",
        "platform": "Multi-Satellite Intelligence"
    }


# ===================================
# HEALTH CHECK
# ===================================

@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


# ===================================
# AVAILABLE SATELLITES
# ===================================

@app.get("/api/satellites")
def available_satellites():
    return {
        "supported_satellites": get_all_satellites()
    }


# ===================================
# SATELLITE SEARCH
# ===================================

@app.get("/api/satellite/search")
def satellite_search(
    west: float = Query(..., ge=-180, le=180),
    south: float = Query(..., ge=-90, le=90),
    east: float = Query(..., ge=-180, le=180),
    north: float = Query(..., ge=-90, le=90),
    satellite: str = Query("sentinel-1"),
    days: int = Query(7, ge=1, le=90),
    limit: int = Query(10, ge=1, le=50)
):

    try:
        config = get_satellite_config(satellite)

        result = search_satellite(
            bbox=[west, south, east, north],
            collection_id=config["collections"][0],
            satellite_name=config["name"],
            days=days,
            limit=limit
        )

        return result

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Satellite catalogue request failed: {error}"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ===================================
# SATELLITE IMAGE UPLOAD AND ANALYSIS
# ===================================

@app.post("/api/satellite/upload")
async def upload_satellite_image(
    file: UploadFile = File(...)
):

    allowed_extensions = {
        ".png",
        ".jpg",
        ".jpeg",
        ".tif",
        ".tiff"
    }

    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format."
        )

    os.makedirs("uploads", exist_ok=True)

    filename = f"{uuid.uuid4().hex}{extension}"

    image_path = os.path.join(
        "uploads",
        filename
    )

    try:

        # Save uploaded image
        with open(image_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Run AI analysis
        result = run_analysis(image_path)

        # Extract generated report
        report = result["report"]

        # Save report to SQLite
        save_report(report)

        return {
            "status": "success",
            "filename": filename,
            "report_saved": True,
            "ai_analysis": result
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {str(error)}"
        )

    finally:
        await file.close()


# ===================================
# LIST ALL SAVED REPORTS
# ===================================

@app.get("/api/reports")
def list_reports(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):

    reports = get_all_reports(
        limit=limit,
        offset=offset
    )

    return {
        "status": "success",
        "total_returned": len(reports),
        "reports": reports
    }


# ===================================
# HISTORICAL REPORT COMPARISON
# KEEP BEFORE DYNAMIC REPORT ID
# ===================================

@app.get("/api/reports/compare")
def compare_historical_reports(
    previous_id: str,
    latest_id: str
):

    try:

        previous_report = get_report(previous_id)
        latest_report = get_report(latest_id)

        if previous_report is None:
            raise HTTPException(
                status_code=404,
                detail="Previous report not found."
            )

        if latest_report is None:
            raise HTTPException(
                status_code=404,
                detail="Latest report not found."
            )

        comparison = compare_reports(
            previous_report,
            latest_report
        )

        return {
            "status": "success",
            "comparison": comparison
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ===================================
# RETRIEVE INDIVIDUAL REPORT
# ===================================

@app.get("/api/reports/{report_id}")
def retrieve_report(report_id: str):

    report = get_report(report_id)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    return {
        "status": "success",
        "report": report
    }

@app.get("/api/reports/{report_id}/pdf")
def download_report_pdf(report_id: str):

    report = get_report(report_id)

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    try:
        pdf_bytes = generate_pdf_report(report)

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="GeoPulse_{report_id}.pdf"'
                )
            }
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {str(error)}"
        )