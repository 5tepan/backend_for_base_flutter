from __future__ import annotations

from typing import Any, Optional, TypeVar

T = TypeVar("T")


def api_response(
    *,
    data: Any,
    success: bool,
    error: Optional[str] = None,
    invalid_access_token: Optional[bool] = None,
) -> dict[str, Any]:
    """
    Flutter contract:
    - response is always `{ data: ..., meta: { success, error, invalidAccessToken } }`
    - `data` must be present (not null), otherwise the client fails with `missingData`.
    """

    meta: dict[str, Any] = {
        "success": success,
        "error": error,
        "invalidAccessToken": invalid_access_token,
    }

    return {"data": data, "meta": meta}


def api_ok(data: Any) -> dict[str, Any]:
    return api_response(data=data, success=True)


def api_error(
    *,
    message: str,
    invalid_access_token: bool = False,
    data: Optional[Any] = None,
) -> dict[str, Any]:
    # Ensure `data` isn't null (Flutter expects `data` key + non-null value).
    return api_response(
        data={} if data is None else data,
        success=False,
        error=message,
        invalid_access_token=invalid_access_token,
    )
