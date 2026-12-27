"""Stand des Scan-Ordners für die Übersicht (F01)."""

from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request

from app.features.scan_folder.schemas import ScanOverviewOut
from app.features.scan_folder.watcher import ScanFolder

router = APIRouter(tags=["Scan-Ordner"])


def get_scan_folder(request: Request) -> ScanFolder:
    return cast(ScanFolder, request.app.state.scan_folder)


@router.get("/scans")
def get_scans(scans: Annotated[ScanFolder, Depends(get_scan_folder)]) -> ScanOverviewOut:
    return ScanOverviewOut.model_validate(scans.overview())


@router.post("/scans/{notice_id}/retry")
def retry_scan(notice_id: int, scans: Annotated[ScanFolder, Depends(get_scan_folder)]) -> ScanOverviewOut:
    """Legt eine Datei aus dem Unterordner ``fehler`` zurück in den Scan-Ordner."""
    scans.retry(notice_id)
    return ScanOverviewOut.model_validate(scans.overview())
