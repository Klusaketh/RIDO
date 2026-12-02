from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.core.config import today
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/dashboard")
def dashboard():
    return report_service.dashboard()


@router.get("/summary")
def summary():
    return report_service.summary()


@router.get("/revenue-trend")
def revenue_trend(months: int = Query(default=12, ge=1, le=36)):
    return report_service.revenue_trend(months)


@router.get("/most-rented")
def most_rented(limit: int = Query(default=10, ge=1, le=100)):
    return report_service.most_rented(limit)


@router.get("/top-customers")
def top_customers(limit: int = Query(default=10, ge=1, le=100)):
    return report_service.top_customers(limit)


@router.get("/maintenance-costs")
def maintenance_costs():
    return report_service.maintenance_costs()


@router.get("/export.csv")
def export_csv(kind: str = Query(default="rentals", max_length=20)):
    body = report_service.export_csv(kind)
    return Response(content=body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{kind}-{today().isoformat()}.csv"'})
