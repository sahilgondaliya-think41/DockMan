"""HTTP routes for searching and viewing purchase orders."""

from collections.abc import Callable
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from modules.core import AuthenticatedUser
from modules.products import ProductCatalogPort
from modules.purchase_orders.models import PurchaseOrderStatus
from modules.purchase_orders.ports import PurchaseOrderRepository
from modules.purchase_orders.services import (
    PurchaseOrderDataIntegrityError,
    get_order_details,
    search_orders,
)
from modules.suppliers import SupplierCatalogPort


class SupplierResponse(BaseModel):
    name: str


class ProductResponse(BaseModel):
    sku: str
    name: str
    unit: str


class PurchaseOrderListItemResponse(BaseModel):
    order_number: str
    supplier: SupplierResponse
    ordered_at: datetime
    status: PurchaseOrderStatus
    line_count: int


class PurchaseOrderListResponse(BaseModel):
    items: list[PurchaseOrderListItemResponse]


class PurchaseOrderLineResponse(BaseModel):
    product: ProductResponse
    ordered_quantity: int


class PurchaseOrderDetailsResponse(BaseModel):
    order_number: str
    supplier: SupplierResponse
    ordered_at: datetime
    status: PurchaseOrderStatus
    lines: list[PurchaseOrderLineResponse]


def create_router(
    repository_dependency: Callable,
    supplier_catalog_dependency: Callable,
    product_catalog_dependency: Callable,
    authenticated_user_dependency: Callable,
) -> APIRouter:
    router = APIRouter(prefix="/api/purchase-orders", tags=["purchase orders"])

    @router.get("", response_model=PurchaseOrderListResponse, summary="Search purchase orders")
    def list_purchase_orders(
        status_filter: PurchaseOrderStatus | None = Query(default=None, alias="status"),
        query: str | None = Query(default=None, alias="q"),
        repository: PurchaseOrderRepository = Depends(repository_dependency),
        suppliers: SupplierCatalogPort = Depends(supplier_catalog_dependency),
        _current_user: AuthenticatedUser = Depends(authenticated_user_dependency),
    ) -> PurchaseOrderListResponse:
        try:
            orders = search_orders(repository, suppliers, status_filter, query)
        except PurchaseOrderDataIntegrityError as error:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Purchase-order catalog references are inconsistent.",
            ) from error

        return PurchaseOrderListResponse(
            items=[
                PurchaseOrderListItemResponse(
                    order_number=order.order_number,
                    supplier=SupplierResponse(name=order.supplier_name),
                    ordered_at=order.ordered_at,
                    status=order.status,
                    line_count=order.line_count,
                )
                for order in orders
            ]
        )

    @router.get(
        "/{order_number}",
        response_model=PurchaseOrderDetailsResponse,
        summary="View a purchase order",
    )
    def read_purchase_order(
        order_number: str,
        repository: PurchaseOrderRepository = Depends(repository_dependency),
        suppliers: SupplierCatalogPort = Depends(supplier_catalog_dependency),
        products: ProductCatalogPort = Depends(product_catalog_dependency),
        _current_user: AuthenticatedUser = Depends(authenticated_user_dependency),
    ) -> PurchaseOrderDetailsResponse:
        try:
            order = get_order_details(order_number, repository, suppliers, products)
        except PurchaseOrderDataIntegrityError as error:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Purchase-order catalog references are inconsistent.",
            ) from error
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Purchase order not found.",
            )

        return PurchaseOrderDetailsResponse(
            order_number=order.order_number,
            supplier=SupplierResponse(name=order.supplier_name),
            ordered_at=order.ordered_at,
            status=order.status,
            lines=[
                PurchaseOrderLineResponse(
                    product=ProductResponse(sku=line.sku, name=line.name, unit=line.unit),
                    ordered_quantity=line.ordered_quantity,
                )
                for line in order.lines
            ],
        )

    return router
