from __future__ import annotations

from fastapi import APIRouter

from app.core.responses import api_error, api_ok
from app.services.forms_service import FormsService

router = APIRouter()
service = FormsService()


@router.get("/forms/{form_id}/schema")
async def fetch_form_schema(form_id: str) -> dict:
    """
    Public (no Bearer) — Flutter uses PublicApi.

    Contract: `data.form_schema` with `version` + `fields`.
    """
    schema = service.get_schema(form_id=form_id)
    if schema is None:
        return api_error(message="dataNotFound")
    return api_ok({"form_schema": schema.model_dump(exclude_none=True)})
