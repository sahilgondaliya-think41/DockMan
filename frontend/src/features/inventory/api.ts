export type InventoryItem = {
  product: { sku: string; name: string; unit: string }
  on_hand_quantity: number
  updated_at: string | null
}

export class InventoryApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
    this.name = 'InventoryApiError'
  }
}

/** Loads product stock through the public Inventory HTTP contract. */
export async function getInventory(): Promise<InventoryItem[]> {
  const response = await fetch('/api/inventory', { credentials: 'same-origin' })
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null
    throw new InventoryApiError(
      body?.detail ?? 'The inventory request could not be completed.',
      response.status,
    )
  }
  const result = (await response.json()) as { items: InventoryItem[] }
  return result.items
}
