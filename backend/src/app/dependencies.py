"""Composition providers for module persistence and catalog capabilities."""

from fastapi import Depends
from sqlalchemy.orm import Session

from modules.inventory.repository import SqlAlchemyInventoryRepository
from modules.products.repository import SqlAlchemyProductCatalog
from modules.purchase_orders.repository import SqlAlchemyPurchaseOrderRepository
from modules.suppliers.repository import SqlAlchemySupplierCatalog
from shared.database import get_db


def get_inventory_repository(
    session: Session = Depends(get_db),
) -> SqlAlchemyInventoryRepository:
    return SqlAlchemyInventoryRepository(session)


def get_purchase_order_repository(
    session: Session = Depends(get_db),
) -> SqlAlchemyPurchaseOrderRepository:
    return SqlAlchemyPurchaseOrderRepository(session)


def get_supplier_catalog(session: Session = Depends(get_db)) -> SqlAlchemySupplierCatalog:
    return SqlAlchemySupplierCatalog(session)


def get_product_catalog(session: Session = Depends(get_db)) -> SqlAlchemyProductCatalog:
    return SqlAlchemyProductCatalog(session)
