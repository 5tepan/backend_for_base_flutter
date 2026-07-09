from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.deps import get_current_user_id
from app.core.responses import api_error, api_ok
from app.services.shop_service import ShopService

router = APIRouter()
service = ShopService()


@router.get("/shop/products")
async def fetch_products(
    page: int = 0,
    pageSize: int = Query(default=20, alias="pageSize"),
    _user_id: str = Depends(get_current_user_id),
) -> dict:
    products = service.list_products(page=page, page_size=pageSize)
    return api_ok({"products": [p.model_dump() for p in products]})


@router.get("/shop/products/{product_id}")
async def fetch_product(
    product_id: str,
    _user_id: str = Depends(get_current_user_id),
) -> dict:
    product = service.get_product(product_id=product_id)
    if product is None:
        return api_error(message="dataNotFound")
    return api_ok({"product": product.model_dump()})
