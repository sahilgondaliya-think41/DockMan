"""Inventory stock-reading capability."""

from uuid import UUID

from modules.inventory.models import (
    AcceptedReceiptQuantity,
    InventoryMovement,
    InventoryStockItem,
    ReceiptStockResult,
)
from modules.inventory.ports import InventoryBalancePort
from modules.products import ProductCatalogPort


class InvalidStockPosting(ValueError):
    """Raised when accepted receipt quantities are invalid."""


class InventoryDataIntegrityError(RuntimeError):
    """Raised when receipt quantities reference missing catalog products."""


def list_stock(
    products: ProductCatalogPort,
    balances: InventoryBalancePort,
) -> list[InventoryStockItem]:
    """List every product, treating a missing balance as zero usable stock."""
    catalog = products.list_all()
    balance_by_product = balances.get_balances({product.id for product in catalog})

    return [
        InventoryStockItem(
            product=product,
            on_hand_quantity=(
                balance_by_product[product.id].on_hand_quantity
                if product.id in balance_by_product
                else 0
            ),
            updated_at=(
                balance_by_product[product.id].updated_at
                if product.id in balance_by_product
                else None
            ),
        )
        for product in catalog
    ]


def apply_finalized_receipt_stock(
    receipt_id: UUID,
    quantities: list[AcceptedReceiptQuantity],
    products: ProductCatalogPort,
    balances: InventoryBalancePort,
) -> tuple[ReceiptStockResult, ...]:
    """Apply accepted quantities after Receiving has finalized the receipt.

    Writes join the caller's unit of work. Receiving owns the decision that the
    receipt is finalized and must pass the same immutable quantities on retries.
    """
    product_ids: set[UUID] = set()
    for line in quantities:
        if line.product_id in product_ids:
            raise InvalidStockPosting("A product may appear only once per receipt")
        product_ids.add(line.product_id)
        if type(line.quantity) is not int or line.quantity < 0:
            raise InvalidStockPosting("Accepted quantities must be non-negative whole numbers")

    catalog = products.get_many(product_ids)
    missing_ids = product_ids.difference(catalog)
    if missing_ids:
        raise InventoryDataIntegrityError("A receipt references an unknown product")

    positive_quantities = [line for line in quantities if line.quantity > 0]
    expected_movements = {
        line.product_id: line.quantity for line in positive_quantities
    }
    existing_movements = balances.get_receipt_movements(receipt_id)
    if existing_movements:
        existing_by_product = {
            movement.product_id: movement.quantity_delta for movement in existing_movements
        }
        if existing_by_product == expected_movements:
            return tuple(_resolve_receipt_results(existing_movements, products))
        raise InvalidStockPosting(
            "A finalized receipt cannot be reposted with different quantities"
        )
    if positive_quantities:
        movements = balances.apply_receipt(receipt_id, positive_quantities)
    else:
        movements = []
    return tuple(_resolve_receipt_results(movements, products))


def get_receipt_stock_results(
    receipt_id: UUID,
    products: ProductCatalogPort,
    balances: InventoryBalancePort,
) -> tuple[ReceiptStockResult, ...]:
    """Read the immutable product deltas and resulting balances for one receipt."""
    return tuple(_resolve_receipt_results(balances.get_receipt_movements(receipt_id), products))


def _resolve_receipt_results(
    movements: list[InventoryMovement], products: ProductCatalogPort
) -> list[ReceiptStockResult]:
    product_details = products.get_many({movement.product_id for movement in movements})
    if len(product_details) != len(movements):
        raise InventoryDataIntegrityError("A stock movement references an unknown product")
    return [
        ReceiptStockResult(
            product=product_details[movement.product_id],
            accepted_quantity=movement.quantity_delta,
            resulting_quantity=movement.resulting_quantity,
        )
        for movement in movements
    ]
