"""CSV import endpoints."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.audit import record_event
from app.db.session import get_db
from app.models import User
from app.schemas.imports import CSVImportMapping, CSVImportResponse, CSVPreviewResponse
from app.services.csv_import import auto_detect_mapping, import_csv, preview_csv

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post("/preview", response_model=CSVPreviewResponse, summary="Preview a CSV and auto-detect a mapping.")
async def preview(file: UploadFile = File(...)):
    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty file.")
    try:
        columns, sample, total = preview_csv(content)
    except ValueError as e:
        raise HTTPException(400, str(e))
    suggested = auto_detect_mapping(columns)
    return CSVPreviewResponse(columns=columns, sample_rows=sample, suggested_mapping=CSVImportMapping(**{
        k: suggested.get(k) for k in [
            "date", "description", "amount", "transaction_type",
            "category", "subcategory", "merchant", "account",
            "withdrawal_column", "deposit_column", "type_strategy",
        ]
    }), total_rows=total)


@router.post("/csv", response_model=CSVImportResponse, summary="Import a CSV into transactions.")
async def import_csv_route(
    file: UploadFile = File(...),
    mapping: str = Form(...),
    account_name: str | None = Form(default=None),
    currency: str = Form(default="INR"),
    date_format: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """``mapping`` is JSON-encoded ``CSVImportMapping``."""
    import json
    try:
        mapping_data = json.loads(mapping)
    except json.JSONDecodeError:
        raise HTTPException(400, "Mapping must be a valid JSON object.")

    content = await file.read()
    if not content:
        raise HTTPException(400, "Empty file.")
    try:
        stats = import_csv(
            db,
            user,
            content=content,
            mapping=mapping_data,
            account_name=account_name,
            currency=currency,
            date_format=date_format,
        )
    except Exception as exc:  # noqa: BLE001 — surface the upstream error gracefully
        record_event(db, event="import.csv_failed", user_id=user.id, status="failure", detail=str(exc)[:255])
        raise HTTPException(400, f"Import failed: {exc}")

    record_event(
        db,
        event="import.csv_success",
        user_id=user.id,
        resource_type="csv",
        detail=f"imported={stats.imported} rows={stats.total_rows}",
    )

    return CSVImportResponse(
        total_rows=stats.total_rows,
        imported=stats.imported,
        duplicates=stats.duplicates,
        invalid=stats.invalid,
        income_total=round(stats.income_total, 2),
        expense_total=round(stats.expense_total, 2),
        net_flow=round(stats.income_total - stats.expense_total, 2),
        errors=stats.errors,
    )
