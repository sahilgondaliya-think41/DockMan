import { FormEvent, useEffect, useState } from 'react'
import { Link, useLocation, useParams, useSearchParams } from 'react-router'
import {
  ApiError,
  getPurchaseOrder,
  listPurchaseOrders,
  PurchaseOrderDetails,
  PurchaseOrderStatus,
  PurchaseOrderSummary,
} from './api'

type PageProps = { onUnauthorized: () => void }

/** Lists purchase orders and keeps search and status filters in the URL. */
export function PurchaseOrdersPage({ onUnauthorized }: PageProps) {
  const [searchParams, setSearchParams] = useSearchParams()
  const query = searchParams.get('q')?.trim() ?? ''
  const statusParam = searchParams.get('status')
  const status: PurchaseOrderStatus | undefined = statusParam === 'open' || statusParam === 'closed'
    ? statusParam
    : undefined
  const [orders, setOrders] = useState<PurchaseOrderSummary[]>([])
  const [queryInput, setQueryInput] = useState(query)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const listQuery = searchParams.toString()
  const returnToList = listQuery ? `/?${listQuery}` : '/'

  useEffect(() => setQueryInput(query), [query])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    listPurchaseOrders({ query: query || undefined, status })
      .then((items) => {
        if (active) setOrders(items)
      })
      .catch((reason: unknown) => {
        if (!active) return
        if (reason instanceof ApiError && reason.status === 401) {
          onUnauthorized()
          return
        }
        setOrders([])
        setError(reason instanceof Error ? reason.message : 'Could not load purchase orders.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [onUnauthorized, query, status])

  /** Applies the search field to the current URL filters. */
  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    updateFilters(queryInput.trim(), status)
  }

  /** Writes the active filters into browser history. */
  function updateFilters(nextQuery: string, nextStatus?: PurchaseOrderStatus) {
    const next = new URLSearchParams()
    if (nextQuery) next.set('q', nextQuery)
    if (nextStatus) next.set('status', nextStatus)
    setSearchParams(next)
  }

  return (
    <section className="orders-page" aria-labelledby="orders-title">
      <header className="page-heading">
        <div>
          <h1 id="orders-title">Purchase orders</h1>
          <p>Track supplier orders and review the products on each order.</p>
        </div>
      </header>

      <form className="filter-bar" onSubmit={submitSearch}>
        <label className="filter-field search-field">
          <span>Search</span>
          <input
            type="search"
            name="q"
            value={queryInput}
            onChange={(event) => setQueryInput(event.target.value)}
            placeholder="Order number or supplier"
          />
        </label>
        <label className="filter-field status-field">
          <span>Status</span>
          <select
            name="status"
            value={status ?? ''}
              onChange={(event) => {
              const nextStatus = event.target.value as PurchaseOrderStatus | ''
                updateFilters(query, nextStatus || undefined)
            }}
          >
            <option value="">All orders</option>
            <option value="open">Open</option>
            <option value="closed">Closed</option>
          </select>
        </label>
        <button className="button button-primary" type="submit">Search orders</button>
        {(query || status) && (
          <button className="button button-quiet" type="button" onClick={() => updateFilters('')}>
            Clear filters
          </button>
        )}
      </form>

      {error && <p className="page-error" role="alert">{error}</p>}
      <header className="results-heading">
        <h2>{status ? `${status[0].toUpperCase()}${status.slice(1)} orders` : query ? 'Search results' : 'All orders'}</h2>
        <p className="result-summary" aria-live="polite" aria-label="Orders in current results">
          <span>{loading ? 'Loading orders' : `${orders.length} ${orders.length === 1 ? 'order' : 'orders'}`}</span>
          {!loading && !error && <span>{orders.filter((order) => order.status === 'open').length} open, {orders.filter((order) => order.status === 'closed').length} closed</span>}
        </p>
      </header>
      <div className="table-wrap">
        <table className="orders-table" aria-busy={loading}>
          <caption className="visually-hidden">Purchase orders matching the current filters</caption>
          <thead>
            <tr>
              <th scope="col">Order number</th>
              <th scope="col">Supplier</th>
              <th scope="col">Order date</th>
              <th className="numeric-head" scope="col">Lines</th>
              <th scope="col">Status</th>
              <th scope="col"><span className="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            {loading && <LoadingRows />}
            {!loading && !error && orders.length === 0 && (
              <tr><td className="empty-cell" colSpan={6}>
                <strong>No purchase orders match these filters.</strong>
                <span>Change the search or status filter to see other orders.</span>
              </td></tr>
            )}
            {!loading && !error && orders.map((order) => (
              <tr key={order.order_number}>
                <td data-label="Order number"><Link className="order-number" to={`/purchase-orders/${encodeURIComponent(order.order_number)}`} state={{ from: returnToList }}>{order.order_number}</Link></td>
                <td data-label="Supplier">{order.supplier.name}</td>
                <td data-label="Order date">{formatDate(order.ordered_at)}</td>
                <td className="numeric-cell" data-label="Lines">{order.line_count}</td>
                <td data-label="Status"><StatusLabel status={order.status} /></td>
                <td data-label="Action"><Link className="view-link" aria-label={`View order ${order.order_number}`} to={`/purchase-orders/${encodeURIComponent(order.order_number)}`} state={{ from: returnToList }}>View order</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

/** Shows supplier and product lines for one public order number. */
export function PurchaseOrderDetailsPage({ onUnauthorized }: PageProps) {
  const { orderNumber = '' } = useParams()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const listHref = (location.state as { from?: string } | null)?.from
    ?? (searchParams.size ? `/?${searchParams.toString()}` : '/')
  const [order, setOrder] = useState<PurchaseOrderDetails | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    getPurchaseOrder(orderNumber)
      .then((details) => {
        if (active) setOrder(details)
      })
      .catch((reason: unknown) => {
        if (!active) return
        if (reason instanceof ApiError && reason.status === 401) {
          onUnauthorized()
          return
        }
        setError(reason instanceof ApiError && reason.status === 404
          ? 'This purchase order could not be found.'
          : reason instanceof Error ? reason.message : 'Could not load purchase order details.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [onUnauthorized, orderNumber])

  if (loading) return <DetailLoading />
  if (error || !order) {
    return (
      <section className="detail-page">
        <Link className="back-link" to={listHref}>Back to orders</Link>
        <div className="detail-message" role="alert">
          <h1>Order unavailable</h1>
          <p>{error || 'This purchase order could not be found.'}</p>
        </div>
      </section>
    )
  }

  return (
    <section className="detail-page" aria-labelledby="detail-title">
      <Link className="back-link" to={listHref}>Back to orders</Link>
      <header className="detail-heading">
        <h1 id="detail-title">{order.order_number}</h1>
        <StatusLabel status={order.status} large />
      </header>
      <section className="order-overview" aria-labelledby="overview-title">
        <h2 id="overview-title">Order information</h2>
        <dl className="order-meta">
          <div><dt>Supplier</dt><dd>{order.supplier.name}</dd></div>
          <div><dt>Order date</dt><dd>{formatDate(order.ordered_at)}</dd></div>
        </dl>
      </section>
      <section className="lines-section" aria-labelledby="lines-title">
        <header className="lines-heading">
          <h2 id="lines-title">Order lines</h2>
          <div>
            <p>{order.lines.length} {order.lines.length === 1 ? 'product' : 'products'}</p>
            <p className="lines-description">Products and quantities requested from the supplier.</p>
          </div>
        </header>
        <div className="table-wrap">
          <table className="orders-table line-table">
            <caption className="visually-hidden">Products included in order {order.order_number}</caption>
            <thead><tr><th scope="col">Product</th><th scope="col">SKU</th><th className="numeric-head" scope="col">Quantity</th><th scope="col">Unit</th></tr></thead>
            <tbody>{order.lines.map((line) => (
              <tr key={line.product.sku}>
                <td data-label="Product">{line.product.name}</td>
                <td className="sku-value" data-label="SKU">{line.product.sku}</td>
                <td className="numeric-cell" data-label="Quantity">{line.ordered_quantity.toLocaleString()}</td>
                <td data-label="Unit">{line.product.unit}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </section>
      {order.status === 'closed' && <p className="closed-note">This order is closed and available for reference.</p>}
    </section>
  )
}

/** Shows an order state as text with a restrained color treatment. */
function StatusLabel({ status, large = false }: { status: PurchaseOrderStatus; large?: boolean }) {
  return <span className={`status-label status-${status}${large ? ' status-large' : ''}`}>{status === 'open' ? 'Open' : 'Closed'}</span>
}

/** Holds the order table shape while its request is pending. */
function LoadingRows() {
  return <tr><td className="loading-cell" colSpan={6}>
    <span className="visually-hidden" role="status">Loading purchase orders</span>
    <span className="table-skeleton" aria-hidden="true"><i /><i /><i /><i /></span>
  </td></tr>
}

/** Shows the detail layout while its request is pending. */
function DetailLoading() {
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const listHref = (location.state as { from?: string } | null)?.from
    ?? (searchParams.size ? `/?${searchParams.toString()}` : '/')
  return <section className="detail-page" aria-busy="true">
    <Link className="back-link" to={listHref}>Back to orders</Link>
    <span className="visually-hidden" role="status">Loading order details</span>
    <div className="detail-skeleton" aria-hidden="true"><i /><i /><i /></div>
  </section>
}

/** Formats API timestamps with the browser's local date format. */
function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(date)
}
