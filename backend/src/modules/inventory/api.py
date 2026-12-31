"""HTTP routes for reading current inventory."""

from collections.abc import Callable
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from modules.core import AuthenticatedUser
from modules.inventory import InventoryBalancePort, list_stock
from modules.products import ProductCatalogPort


class InventoryProductResponse(BaseModel):
    sku: str
    name: str
    unit: str


class InventoryItemResponse(BaseModel):
    product: InventoryProductResponse
    on_hand_quantity: int
    updated_at: datetime | None


class InventoryListResponse(BaseModel):
    items: list[InventoryItemResponse]


def create_router(
    balance_repository_dependency: Callable,
    product_catalog_dependency: Callable,
    authenticated_user_dependency: Callable,
) -> APIRouter:
    router = APIRouter(prefix="/api/inventory", tags=["inventory"])

    @router.get("", response_model=InventoryListResponse, summary="Read current inventory")
    def get_inventory(
        balances: InventoryBalancePort = Depends(balance_repository_dependency),
        products: ProductCatalogPort = Depends(product_catalog_dependency),
        _current_user: AuthenticatedUser = Depends(authenticated_user_dependency),
    ) -> InventoryListResponse:
        stock = list_stock(products, balances)
        return InventoryListResponse(
            items=[
                InventoryItemResponse(
                    product=InventoryProductResponse(
                        sku=item.product.sku,
                        name=item.product.name,
                        unit=item.product.unit,
                    ),
                    on_hand_quantity=item.on_hand_quantity,
                    updated_at=item.updated_at,
                )
                for item in stock
            ]
        )

    return router
