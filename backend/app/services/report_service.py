from ..repositories import report_repository as repo, rental_repository as rrepo, vehicle_repository as vrepo


def dashboard(c) -> dict:
    rrepo.sync_statuses(c)
    vrepo.sync_status(c)
    return {
        "summary": repo.summary(c),
        "revenue_trend": repo.revenue_trend(c, 12),
        "rentals_by_type": repo.rentals_by_type(c),
        "recent_rentals": rrepo.list_rentals(c, limit=8),
        "service_alerts": repo.service_alerts(c)[:8],
    }
