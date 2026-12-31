import { useEffect, useState } from 'react'
import { InventoryApiError, getInventory, InventoryItem } from './api'
import './inventory.css'

type PageProps = { onUnauthorized: () => void }

/** Shows every catalog product with its current usable quantity. */
export function InventoryPage({ onUnauthorized }: PageProps) {
  const [items, setItems] = useState<InventoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    getInventory()
      .then((result) => {
        if (active) setItems(result)
      })
      .catch((reason: unknown) => {
        if (!active) return
        if (reason instanceof InventoryApiError && reason.status === 401) {
          onUnauthorized()
          return
        }
        setItems([])
        setError(reason instanceof Error ? reason.message : 'Could not load inventory.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [onUnauthorized, reloadKey])

  return (
    <section className="inventory-page" aria-labelledby="inventory-title">
      <header className="page-heading">
        <div>
          <h1 id="inventory-title">Inventory</h1>
          <p>Current usable stock across the product catalog.</p>
        </div>
      </header>

      {error ? (
        <div className="inventory-error" role="alert">
          <p>{error}</p>
          <button className="button button-quiet" type="button" onClick={() => setReloadKey((key) => key + 1)}>
            Try again
          </button>
        </div>
      ) : (
        <>
          <header className="results-heading">
            <h2>Product stock</h2>
            <p className="result-summary" aria-live="polite">
              {loading ? 'Loading inventory' : `${items.length} ${items.length === 1 ? 'product' : 'products'}`}
            </p>
          </header>
          <div className="table-wrap">
            <table className="orders-table inventory-table" aria-busy={loading}>
              <caption className="visually-hidden">Current inventory for all products</caption>
              <thead>
                <tr>
                  <th scope="col">Product</th>
                  <th scope="col">SKU</th>
                  <th className="numeric-head" scope="col">Available</th>
                  <th scope="col">Last changed</th>
                </tr>
              </thead>
              <tbody>
                {loading && <InventoryLoadingRows />}
                {!loading && items.length === 0 && (
                  <tr>
                    <td className="empty-cell" colSpan={4}>
                      <strong>No products in the catalog.</strong>
                      <span>Products will appear here when they are added to the catalog.</span>
                    </td>
                  </tr>
                )}
                {!loading && items.map((item) => (
                  <tr key={item.product.sku}>
                    <td className="inventory-product-name" data-label="Product">{item.product.name}</td>
                    <td className="sku-value" data-label="SKU">{item.product.sku}</td>
                    <td className="numeric-cell" data-label="Available">
                      {item.on_hand_quantity.toLocaleString()} <span className="inventory-unit">{item.product.unit}</span>
                    </td>
                    <td data-label="Last changed">{item.updated_at ? formatDateTime(item.updated_at) : 'Not recorded'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  )
}

/** Holds the inventory table shape while the stock request is pending. */
function InventoryLoadingRows() {
  return <tr><td className="loading-cell" colSpan={4}>
    <span className="visually-hidden" role="status">Loading inventory</span>
    <span className="table-skeleton" aria-hidden="true"><i /><i /><i /><i /></span>
  </td></tr>
}

/** Formats a server timestamp in the browser's local timezone. */
function formatDateTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}
