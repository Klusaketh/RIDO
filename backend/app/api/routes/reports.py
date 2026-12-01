import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from ...core.database import get_db
from ...middleware.dependencies import get_current_admin
from ...repositories import report_repository as repo
from ...services import report_service

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(get_current_admin)])


@router.get("/dashboard")
def dashboard(c=Depends(get_db)):
    return report_service.dashboard(c)


@router.get("/summary")
def summary(c=Depends(get_db)):
    return repo.summary(c)


@router.get("/revenue-trend")
def revenue_trend(months: int = 12, c=Depends(get_db)):
    return repo.revenue_trend(c, max(1, min(months, 36)))


@router.get("/most-rented")
def most_rented(limit: int = 10, c=Depends(get_db)):
    return repo.most_rented(c, max(1, min(limit, 50)))


@router.get("/top-customers")
def top_customers(limit: int = 10, c=Depends(get_db)):
    return repo.top_customers(c, max(1, min(limit, 50)))


@router.get("/maintenance-costs")
def maintenance_costs(months: int = 12, c=Depends(get_db)):
    return repo.maintenance_costs(c, max(1, min(months, 36)))


@router.get("/export.csv")
def export_csv(c=Depends(get_db)):
    data = repo.rental_export(c)
    buf = io.StringIO()
    if data:
        w = csv.DictWriter(buf, fieldnames=list(data[0].keys()))
        w.writeheader()
        w.writerows(data)
    buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=rentals.csv"})
