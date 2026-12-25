import { useEffect, useRef, useState } from 'react'
import { getCustomers, getCustomer } from '../api.js'

function formatDate(value) {
  if (!value) return 'Unknown'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Unknown'

  return date.toLocaleString()
}

function formatCount(value) {
  const number = Number(value)

  return Number.isFinite(number) ? number : 0
}

function getInitials(name, email) {
  const value = name || email || '?'

  return value
    .split(/[\s@._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

function CustomerAvatar({ name, email, size = 42 }) {
  return (
    <div
      style={{
        width: size,
        height: size,
        minWidth: size,
        borderRadius: '12px',
        background: '#f0edff',
        color: '#7563e9',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: size > 40 ? '13px' : '11px',
        fontWeight: 700,
      }}
      aria-hidden="true"
    >
      {getInitials(name, email)}
    </div>
  )
}

function MetricCard({ label, value, color }) {
  return (
    <div
      style={{
        background: '#fff',
        border: '1px solid #eeeef4',
        borderRadius: '12px',
        padding: '18px',
        minWidth: 0,
      }}
    >
      <div style={{ color: '#85879a', fontSize: '12px' }}>
        {label}
      </div>

      <strong
        style={{
          display: 'block',
          marginTop: '9px',
          fontSize: '25px',
          color: color || '#292940',
        }}
      >
        {formatCount(value)}
      </strong>
    </div>
  )
}

function CustomerProfile({ customer, onBack }) {
  const received = formatCount(customer.total_received)
  const sent = formatCount(customer.total_sent)
  const history = Array.isArray(customer.history)
    ? customer.history
    : []

  return (
    <section>
      <button
        type="button"
        className="period-button"
        onClick={onBack}
        style={{
          cursor: 'pointer',
          marginBottom: '18px',
        }}
      >
        ← Back to customers
      </button>

      <div
        className="conversations-card"
        style={{ padding: '24px' }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '15px',
            flexWrap: 'wrap',
            paddingBottom: '22px',
            borderBottom: '1px solid #eeeef4',
          }}
        >
          <CustomerAvatar
            name={customer.name}
            email={customer.email}
            size={58}
          />

          <div style={{ minWidth: 0, flex: 1 }}>
            <h2
              style={{
                fontSize: '19px',
                color: '#292940',
                margin: '0 0 6px',
                overflowWrap: 'anywhere',
              }}
            >
              {customer.name || 'Unnamed customer'}
            </h2>

            <p
              style={{
                color: '#85879a',
                fontSize: '13px',
                margin: 0,
                overflowWrap: 'anywhere',
              }}
            >
              {customer.email}
            </p>
          </div>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
            gap: '14px',
            padding: '22px 0',
          }}
        >
          <MetricCard
            label="Received emails"
            value={received}
            color="#5685df"
          />

          <MetricCard
            label="Sent emails"
            value={sent}
            color="#2eaa78"
          />

          <MetricCard
            label="Total emails"
            value={received + sent}
          />
        </div>

        <div style={{ paddingTop: '8px' }}>
          <h3
            style={{
              fontSize: '15px',
              color: '#292940',
              marginBottom: '16px',
            }}
          >
            Email history
          </h3>

          {!history.length ? (
            <p style={{ color: '#85879a', fontSize: '13px' }}>
              No email history found.
            </p>
          ) : (
            <div
              style={{
                display: 'flex',
                flexDirection: 'column',
                gap: '12px',
              }}
            >
              {history.map((email, index) => {
                const isReceived = email.direction === 'received'

                return (
                  <div
                    key={email.message_id || `${email.date}-${index}`}
                    style={{
                      border: '1px solid #eeeef4',
                      borderRadius: '10px',
                      padding: '15px',
                      background: '#fff',
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        gap: '12px',
                        flexWrap: 'wrap',
                        marginBottom: '9px',
                      }}
                    >
                      <span
                        style={{
                          fontSize: '11px',
                          fontWeight: 700,
                          color: isReceived ? '#5685df' : '#2eaa78',
                          background: isReceived ? '#eff5ff' : '#eaf8f1',
                          padding: '5px 9px',
                          borderRadius: '20px',
                        }}
                      >
                        {isReceived ? 'Received' : 'Sent'}
                      </span>

                      <span
                        style={{
                          fontSize: '11px',
                          color: '#85879a',
                        }}
                      >
                        {formatDate(email.date)}
                      </span>
                    </div>

                    <strong
                      style={{
                        display: 'block',
                        color: '#292940',
                        fontSize: '13px',
                        marginBottom: '7px',
                        overflowWrap: 'anywhere',
                      }}
                    >
                      {email.subject || '(No subject)'}
                    </strong>

                    <p
                      style={{
                        color: '#77798c',
                        fontSize: '12px',
                        lineHeight: '1.6',
                        margin: 0,
                        overflowWrap: 'anywhere',
                      }}
                    >
                      {email.snippet || 'No preview available.'}
                    </p>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </div>
    </section>
  )
}

function Customers() {
  const [customers, setCustomers] = useState([])
  const [total, setTotal] = useState(0)
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [currentPage, setCurrentPage] = useState(0)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshVersion, setRefreshVersion] = useState(0)

  const [selectedCustomer, setSelectedCustomer] = useState(null)
  const [profileLoading, setProfileLoading] = useState(false)
  const [profileError, setProfileError] = useState('')

  const profileRequestId = useRef(0)

  const PAGE_SIZE = 20
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  useEffect(() => {
    const timeout = setTimeout(() => {
      setDebouncedSearch(search.trim())
      setCurrentPage(0)
    }, 350)

    return () => clearTimeout(timeout)
  }, [search])

  function loadCustomers() {
    setRefreshVersion((version) => version + 1)
  }

  useEffect(() => {
    let active = true

    async function fetchCustomers() {
      setLoading(true)
      setError('')

      try {
        const data = await getCustomers(
          debouncedSearch,
          PAGE_SIZE,
          currentPage * PAGE_SIZE
        )

        if (active) {
          setCustomers(
            Array.isArray(data.customers)
              ? data.customers
              : []
          )

          setTotal(formatCount(data.total))
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Failed to load customers.')
          setCustomers([])
          setTotal(0)
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    fetchCustomers()

    return () => {
      active = false
    }
  }, [debouncedSearch, currentPage, refreshVersion])

  async function openCustomer(email) {
    const requestId = ++profileRequestId.current

    setSelectedCustomer(null)
    setProfileLoading(true)
    setProfileError('')

    try {
      const data = await getCustomer(email)

      if (requestId !== profileRequestId.current) return

      setSelectedCustomer(data)
    } catch (err) {
      if (requestId !== profileRequestId.current) return

      setProfileError(
        err.message || 'Failed to load customer profile.'
      )
    } finally {
      if (requestId === profileRequestId.current) {
        setProfileLoading(false)
      }
    }
  }

  function closeCustomer() {
    profileRequestId.current += 1
    setSelectedCustomer(null)
    setProfileLoading(false)
    setProfileError('')
  }

  if (profileLoading) {
    return (
      <div
        className="conversations-card"
        style={{ padding: '45px 20px', textAlign: 'center' }}
      >
        Loading customer profile...
      </div>
    )
  }

  if (profileError) {
    return (
      <div className="conversations-card" style={{ padding: '25px' }}>
        <p style={{ color: '#d45b6b', fontSize: '13px' }}>
          {profileError}
        </p>

        <button
          type="button"
          className="period-button"
          onClick={closeCustomer}
          style={{ cursor: 'pointer' }}
        >
          Back to customers
        </button>
      </div>
    )
  }

  if (selectedCustomer) {
    return (
      <CustomerProfile
        customer={selectedCustomer}
        onBack={closeCustomer}
      />
    )
  }

  const firstItem = total === 0 ? 0 : currentPage * PAGE_SIZE + 1
  const lastItem = Math.min((currentPage + 1) * PAGE_SIZE, total)

  return (
    <section>
      <div
        className="welcome-section"
        style={{ marginBottom: '22px' }}
      >
        <div>
          <div className="welcome-date">CUSTOMER RELATIONSHIPS</div>

          <h1>Customers</h1>

          <p>
            Manage your Gmail contacts and view customer communication history.
          </p>
        </div>

        <button
          type="button"
          className="new-conversation"
          onClick={loadCustomers}
          disabled={loading}
        >
          ↻ Refresh
        </button>
      </div>

      <div
        className="conversations-card"
        style={{ marginBottom: '20px' }}
      >
        <div
          className="card-heading"
          style={{
            padding: '20px',
            flexWrap: 'wrap',
            gap: '14px',
          }}
        >
          <div>
            <h3>Customer directory</h3>
            <p>{total} customers found in your Gmail account</p>
          </div>

          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '9px',
              background: '#f8f8fc',
              border: '1px solid #e9e9f1',
              borderRadius: '9px',
              padding: '0 12px',
              minWidth: '230px',
            }}
          >
            <span style={{ color: '#85879a' }}>⌕</span>

            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search customers..."
              aria-label="Search customers"
              style={{
                width: '100%',
                border: 'none',
                outline: 'none',
                background: 'transparent',
                padding: '11px 0',
                fontSize: '12px',
                color: '#292940',
              }}
            />

            {search && (
              <button
                type="button"
                onClick={() => setSearch('')}
                aria-label="Clear search"
                style={{
                  border: 'none',
                  background: 'transparent',
                  color: '#85879a',
                  cursor: 'pointer',
                  fontSize: '17px',
                }}
              >
                ×
              </button>
            )}
          </div>
        </div>

        {loading && (
          <div
            style={{
              padding: '40px 15px',
              textAlign: 'center',
              color: '#85879a',
              fontSize: '13px',
            }}
          >
            Loading customers...
          </div>
        )}

        {!loading && error && (
          <div
            style={{
              padding: '30px 15px',
              textAlign: 'center',
            }}
          >
            <p
              style={{
                color: '#d45b6b',
                fontSize: '13px',
                marginBottom: '14px',
              }}
            >
              {error}
            </p>

            <button
              type="button"
              className="new-conversation"
              onClick={loadCustomers}
            >
              Try again
            </button>
          </div>
        )}

        {!loading && !error && customers.length === 0 && (
          <div
            style={{
              padding: '40px 15px',
              textAlign: 'center',
              color: '#85879a',
              fontSize: '13px',
            }}
          >
            {debouncedSearch
              ? `No customers found for "${debouncedSearch}".`
              : 'No customers found. Connect your Gmail account and check your inbox.'}
          </div>
        )}

        {!loading && !error && customers.length > 0 && (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>CUSTOMER</th>
                  <th>RECEIVED</th>
                  <th>SENT</th>
                  <th>LAST CONTACT</th>
                  <th>LATEST EMAIL</th>
                </tr>
              </thead>

              <tbody>
                {customers.map((customer) => (
                  <tr
                    key={customer.email}
                    onClick={() => openCustomer(customer.email)}
                    tabIndex={0}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault()
                        openCustomer(customer.email)
                      }
                    }}
                    aria-label={`Open customer ${customer.name || customer.email}`}
                    style={{ cursor: 'pointer' }}
                  >
                    <td>
                      <div className="customer-cell">
                        <CustomerAvatar
                          name={customer.name}
                          email={customer.email}
                        />

                        <div style={{ minWidth: 0 }}>
                          <strong>
                            {customer.name || 'Unnamed customer'}
                          </strong>

                          <span
                            style={{
                              overflowWrap: 'anywhere',
                            }}
                          >
                            {customer.email}
                          </span>
                        </div>
                      </div>
                    </td>

                    <td>
                      <span className="status open">
                        {formatCount(customer.total_received)}
                      </span>
                    </td>

                    <td>
                      <span className="status open">
                        {formatCount(customer.total_sent)}
                      </span>
                    </td>

                    <td className="time-cell">
                      {formatDate(customer.last_contact_at)}
                    </td>

                    <td>
                      <div className="subject-cell">
                        <strong>
                          {customer.latest_subject || '(No subject)'}
                        </strong>

                        <span>
                          {customer.latest_snippet || 'No preview available'}
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loading && !error && total > 0 && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '14px',
              padding: '18px 20px',
              borderTop: '1px solid #eeeef4',
            }}
          >
            <span style={{ fontSize: '12px', color: '#85879a' }}>
              Showing {firstItem}–{lastItem} of {total} customers
            </span>

            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
              }}
            >
              <button
                type="button"
                className="period-button"
                disabled={currentPage === 0}
                onClick={() => setCurrentPage((page) => page - 1)}
              >
                ← Previous
              </button>

              <span style={{ fontSize: '12px', color: '#45465c' }}>
                Page {currentPage + 1} of {totalPages}
              </span>

              <button
                type="button"
                className="period-button"
                disabled={currentPage >= totalPages - 1}
                onClick={() => setCurrentPage((page) => page + 1)}
              >
                Next →
              </button>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}

export default Customers