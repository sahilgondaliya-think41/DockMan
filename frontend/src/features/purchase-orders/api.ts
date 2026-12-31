export type PurchaseOrderStatus = 'open' | 'closed'

export type PurchaseOrderSummary = {
  order_number: string
  supplier: { name: string }
  ordered_at: string
  status: PurchaseOrderStatus
  line_count: number
}

export type PurchaseOrderDetails = Omit<PurchaseOrderSummary, 'line_count'> & {
  lines: Array<{
    product: { sku: string; name: string; unit: string }
    ordered_quantity: number
  }>
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

/** Parses successful responses and turns HTTP failures into typed errors. */
async function readResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null
    throw new ApiError(body?.detail ?? 'The request could not be completed.', response.status)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

/** Loads purchase orders using the public HTTP contract. */
export async function listPurchaseOrders(filters: {
  query?: string
  status?: PurchaseOrderStatus
}): Promise<PurchaseOrderSummary[]> {
  const params = new URLSearchParams()
  if (filters.query) params.set('q', filters.query)
  if (filters.status) params.set('status', filters.status)
  const suffix = params.size ? `?${params.toString()}` : ''
  const response = await fetch(`/api/purchase-orders${suffix}`, { credentials: 'same-origin' })
  const result = await readResponse<{ items: PurchaseOrderSummary[] }>(response)
  return result.items
}

/** Loads one purchase order by its public order number. */
export async function getPurchaseOrder(orderNumber: string): Promise<PurchaseOrderDetails> {
  const response = await fetch(`/api/purchase-orders/${encodeURIComponent(orderNumber)}`, {
    credentials: 'same-origin',
  })
  return readResponse<PurchaseOrderDetails>(response)
}

/** Starts a browser session through the development authentication adapter. */
export async function devLogin(token: string): Promise<void> {
  const response = await fetch('/api/dev-auth/login', {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token }),
  })
  await readResponse<{ authenticated: boolean }>(response)
}

/** Clears the current development browser session. */
export async function devLogout(): Promise<void> {
  const response = await fetch('/api/dev-auth/logout', {
    method: 'POST',
    credentials: 'same-origin',
  })
  await readResponse<void>(response)
}
