from __future__ import annotations

from typing import Optional

from app.schemas.shop import Product


class ShopService:
    TOTAL_PRODUCTS = 45

    @staticmethod
    def _product_at(index: int) -> Product:
        # Keep ids identical to Flutter mock: `product_$index`
        return Product(
            id=f"product_{index}",
            name=f"Product {index + 1}",
            description=f"Description for product {index + 1}",
        )

    def list_products(self, *, page: int, page_size: int) -> list[Product]:
        page = max(0, page)
        page_size = max(1, page_size)
        start = page * page_size
        if start >= self.TOTAL_PRODUCTS:
            return []
        end = min(self.TOTAL_PRODUCTS, start + page_size)
        return [self._product_at(i) for i in range(start, end)]

    def get_product(self, *, product_id: str) -> Optional[Product]:
        if not product_id.startswith("product_"):
            return None
        try:
            idx = int(product_id.replace("product_", ""))
        except ValueError:
            return None
        if idx < 0 or idx >= self.TOTAL_PRODUCTS:
            return None
        return self._product_at(idx)
