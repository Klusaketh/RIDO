from fastapi import APIRouter, Depends
from ...core.database import get_db
from ...core.errors import NotFound
from ...middleware.dependencies import get_current_admin
from ...repositories import maintenance_repository as repo, vehicle_repository as vrepo
from ...schemas.models import MaintenanceIn, MaintenanceUpdate

router = APIRouter(prefix="/api/maintenance", tags=["maintenance"], dependencies=[Depends(get_current_admin)])


def _after_change(c, vehicle_id: int):
    vrepo.refresh_service_dates(c, vehicle_id)
    vrepo.sync_status(c, vehicle_id)


@router.get("")
def list_records(vehicle_id: int | None = None, status: str | None = None, c=Depends(get_db)):
    return repo.list_records(c, vehicle_id=vehicle_id, status=status)


@router.post("", status_code=201)
def create_record(body: MaintenanceIn, c=Depends(get_db)):
    if not vrepo.get(c, body.vehicle_id):
        raise NotFound("Vehicle")
    created = repo.insert(c, body.model_dump())
    _after_change(c, body.vehicle_id)
    return repo.get(c, created["maintenance_id"])


@router.put("/{mid}")
def update_record(mid: int, body: MaintenanceUpdate, c=Depends(get_db)):
    rec = repo.get(c, mid)
    if not rec:
        raise NotFound("Maintenance record")
    repo.update(c, mid, body.model_dump(exclude_unset=True))
    _after_change(c, rec["vehicle_id"])
    return repo.get(c, mid)


@router.delete("/{mid}", status_code=204)
def delete_record(mid: int, c=Depends(get_db)):
    rec = repo.get(c, mid)
    if not rec:
        raise NotFound("Maintenance record")
    repo.delete(c, mid)
    _after_change(c, rec["vehicle_id"])
