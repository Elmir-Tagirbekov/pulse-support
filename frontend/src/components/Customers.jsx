import { useEffect, useMemo, useRef, useState } from 'react'
import { getCustomers, getCustomer } from '../api.js'
import './Customers.css'

const PAGE_SIZE = 20

function formatDate(value) {
  if (!value) return 'Unknown'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Unknown'

  return date.toLocaleString()
}

function formatDay(value) {
  if (!value) return 'Unknown date'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Unknown date'

  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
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

function formatAddresses(value) {
  if (!value) return ''

  if (Array.isArray(value)) {
    return value
      .map((item) => {
        if (typeof item === 'string') return item
        return item?.email || item?.address || ''
      })
      .filter(Boolean)
      .join(', ')
  }

  return String(value)
}

function getGmailMessageUrl(messageId) {
  if (!messageId) return null

  return `https://mail.google.com/mail/u/0/#all/${encodeURIComponent(messageId)}`
}

function CustomerAvatar({ name, email, size = 42 }) {
  return (
    <div
      className="customers-avatar"
      style={{
        width: size,
        height: size,
        minWidth: size,
        fontSize: size > 40 ? '14px' : '12px',
      }}
      aria-hidden="true"
    >
      {getInitials(name, email)}
    </div>
  )
}

function MetricCard({ label, value, icon, description }) {
  return (
    <div className="customers-stat-card">
      <div className="customers-stat-top">
        <span>{label}</span>
        <div className="customers-stat-icon">{icon}</div>
      </div>

      <strong>{formatCount(value).toLocaleString()}</strong>

      {description && (
        <small>{description}</small>
      )}
    </div>
  )
}

function CustomerProfile({ customer, onBack }) {
  const received = formatCount(customer.total_received)
  const sent = formatCount(customer.total_sent)

  const history = useMemo(
    () => Array.isArray(customer.history) ? customer.history : [],
    [customer.history]
  )

  const [filter, setFilter] = useState('all')
  const [historySearch, setHistorySearch] = useState('')

  const filteredHistory = useMemo(() => {
    const query = historySearch.trim().toLowerCase()

    return history.filter((email) => {
      if (filter !== 'all' && email.direction !== filter) {
        return false
      }

      if (!query) return true

      return [
        email.subject,
        email.snippet,
        email.sender,
        email.recipient,
        email.cc,
      ].some((value) =>
        String(value || '').toLowerCase().includes(query)
      )
    })
  }, [history, filter, historySearch])

  const groupedHistory = useMemo(() => {
    return filteredHistory.reduce((groups, email) => {
      const key = formatDay(email.date)

      if (!groups[key]) {
        groups[key] = []
      }

      groups[key].push(email)

      return groups
    }, {})
  }, [filteredHistory])

  const groupEntries = Object.entries(groupedHistory)

  return (
    <section className="customers-page">
      <button
        type="button"
        className="customers-back"
        onClick={onBack}
      >
        ← Back to customers
      </button>

      <div className="customer-profile-card">
        <div className="customer-profile-header">
          <CustomerAvatar
            name={customer.name}
            email={customer.email}
            size={68}
          />

          <div className="customer-profile-info">
            <h2>{customer.name || 'Unnamed customer'}</h2>

            <p>{customer.email}</p>

            <span className="customer-profile-label">
              Gmail customer
            </span>
          </div>
        </div>

        <div className="customer-contact-details">
          <div className="customer-contact-item">
            <span>Email address</span>
            <strong>{customer.email || 'Not available'}</strong>
          </div>

          <div className="customer-contact-item">
            <span>Customer name</span>
            <strong>
              {customer.name || 'Unnamed customer'}
            </strong>
          </div>

          <div className="customer-contact-item">
            <span>Last contact</span>
            <strong>
              {formatDate(customer.last_contact_at)}
            </strong>
          </div>
        </div>

        <div className="customers-stats">
          <MetricCard
            label="Received emails"
            value={received}
            icon="↓"
            description="Incoming messages"
          />

          <MetricCard
            label="Sent emails"
            value={sent}
            icon="↑"
            description="Outgoing messages"
          />

          <MetricCard
            label="Total emails"
            value={received + sent}
            icon="✉"
            description="Total communication"
          />
        </div>
      </div>

      <div className="customer-history-section">
        <div className="customers-card-heading">
          <div>
            <h3>Communication history</h3>
            <p>
              {history.length} messages in this customer's history
            </p>
          </div>

          <span>{filteredHistory.length} shown</span>
        </div>

        <div className="customer-history-toolbar">
          <div className="customer-history-filters">
            {[
              { value: 'all', label: 'All emails' },
              { value: 'received', label: 'Received' },
              { value: 'sent', label: 'Sent' },
            ].map((item) => (
              <button
                key={item.value}
                type="button"
                className={`customer-history-filter ${
                  filter === item.value ? 'active' : ''
                }`}
                onClick={() => setFilter(item.value)}
                aria-pressed={filter === item.value}
              >
                {item.label}
              </button>
            ))}
          </div>

          <input
            type="search"
            className="customer-history-search"
            value={historySearch}
            onChange={(event) =>
              setHistorySearch(event.target.value)
            }
            placeholder="Search email history..."
            aria-label="Search email history"
          />
        </div>

        {!filteredHistory.length ? (
          <div className="customers-state">
            {history.length === 0
              ? 'No email history found.'
              : 'No emails match your search or selected filter.'}
          </div>
        ) : (
          <div className="customer-history">
            {groupEntries.map(([day, emails]) => (
              <div className="customer-history-group" key={day}>
                <div className="customer-history-date">
                  <span>{day}</span>
                  <span>{emails.length} messages</span>
                </div>

                {emails.map((email, index) => {
                  const isReceived = email.direction === 'received'

                  const recipient = formatAddresses(email.recipient)
                  const cc = formatAddresses(email.cc)

                  const gmailUrl = getGmailMessageUrl(
                    email.message_id
                  )

                  return (
                    <article
                      className="customer-history-item"
                      key={
                        email.message_id ||
                        `${email.date}-${index}`
                      }
                    >
                      <div className="customer-history-top">
                        <span
                          className={`customer-direction ${
                            isReceived ? 'received' : 'sent'
                          }`}
                        >
                          {isReceived ? '↓ Received' : '↑ Sent'}
                        </span>

                        <time>{formatDate(email.date)}</time>
                      </div>

                      <h4 className="customer-history-subject">
                        {email.subject || '(No subject)'}
                      </h4>

                      <div className="customer-history-addresses">
                        {email.sender && (
                          <div>
                            <span>From</span>
                            <p>{email.sender}</p>
                          </div>
                        )}

                        {recipient && (
                          <div>
                            <span>To</span>
                            <p>{recipient}</p>
                          </div>
                        )}

                        {cc && (
                          <div>
                            <span>Cc</span>
                            <p>{cc}</p>
                          </div>
                        )}
                      </div>

                      <p className="customer-history-snippet">
                        {email.snippet || 'No preview available.'}
                      </p>

                      {gmailUrl && (
                        <div className="customer-history-actions">
                          <a
                            href={gmailUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="customer-gmail-link"
                          >
                            Open in Gmail ↗
                          </a>
                        </div>
                      )}
                    </article>
                  )
                })}
              </div>
            ))}
          </div>
        )}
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
  const [activeFilter, setActiveFilter] = useState('all')
  const [sortBy, setSortBy] = useState('recent')

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshVersion, setRefreshVersion] = useState(0)

  const [selectedCustomer, setSelectedCustomer] = useState(null)
  const [profileLoading, setProfileLoading] = useState(false)
  const [profileError, setProfileError] = useState('')

  const profileRequestId = useRef(0)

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

  const visibleCustomers = useMemo(() => {
    let result = [...customers]

    if (activeFilter === 'received') {
      result = result.filter(
        (customer) => formatCount(customer.total_received) > 0
      )
    }

    if (activeFilter === 'sent') {
      result = result.filter(
        (customer) => formatCount(customer.total_sent) > 0
      )
    }

    result.sort((a, b) => {
      if (sortBy === 'name') {
        return String(a.name || a.email || '').localeCompare(
          String(b.name || b.email || '')
        )
      }

      if (sortBy === 'received') {
        return (
          formatCount(b.total_received) -
          formatCount(a.total_received)
        )
      }

      if (sortBy === 'sent') {
        return (
          formatCount(b.total_sent) -
          formatCount(a.total_sent)
        )
      }

      return (
        new Date(b.last_contact_at || 0).getTime() -
        new Date(a.last_contact_at || 0).getTime()
      )
    })

    return result
  }, [customers, activeFilter, sortBy])

  const pageReceived = customers.reduce(
    (sum, customer) =>
      sum + formatCount(customer.total_received),
    0
  )

  const pageSent = customers.reduce(
    (sum, customer) =>
      sum + formatCount(customer.total_sent),
    0
  )

  if (profileLoading) {
    return (
      <section className="customers-page">
        <button
          type="button"
          className="customers-back"
          onClick={closeCustomer}
        >
          ← Back to customers
        </button>

        <div className="customers-loading-panel">
          <div className="customers-spinner" />
          <strong>Loading customer profile</strong>
          <span>Retrieving communication history...</span>
        </div>
      </section>
    )
  }

  if (profileError) {
    return (
      <section className="customers-page">
        <div className="customers-error">
          <p>{profileError}</p>

          <button
            type="button"
            className="customers-back"
            onClick={closeCustomer}
          >
            ← Back to customers
          </button>
        </div>
      </section>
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

  const firstItem = total === 0
    ? 0
    : currentPage * PAGE_SIZE + 1

  const lastItem = Math.min(
    (currentPage + 1) * PAGE_SIZE,
    total
  )

  return (
    <section className="customers-page">
      <div className="customers-heading">
        <div>
          <div className="welcome-date">
            CUSTOMER RELATIONSHIPS
          </div>

          <h1>Customers</h1>

          <p>
            Manage your Gmail contacts and track every customer interaction.
          </p>
        </div>

        <button
          type="button"
          className="customers-refresh"
          onClick={loadCustomers}
          disabled={loading}
        >
          <span className={loading ? 'refresh-spinning' : ''}>
            ↻
          </span>
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      <div className="customers-stats">
        <MetricCard
          label="Total customers"
          value={total}
          icon="♙"
          description="Gmail customer directory"
        />

        <MetricCard
          label="Received emails"
          value={pageReceived}
          icon="↓"
          description="On this page"
        />

        <MetricCard
          label="Sent emails"
          value={pageSent}
          icon="↑"
          description="On this page"
        />
      </div>

      <div className="customers-card">
        <div className="customers-toolbar">
          <div className="customers-toolbar-heading">
            <div>
              <h3>Customer directory</h3>
              <p>
                {total.toLocaleString()} customers found in your Gmail account
              </p>
            </div>
          </div>

          <div className="customers-search">
            <span aria-hidden="true">⌕</span>

            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search customers..."
              aria-label="Search customers"
            />

            {search && (
              <button
                type="button"
                onClick={() => setSearch('')}
                aria-label="Clear search"
              >
                ×
              </button>
            )}
          </div>
        </div>

        <div className="customers-controls">
          <div className="customers-filters">
            {[
              { value: 'all', label: 'All customers' },
              { value: 'received', label: 'Received emails' },
              { value: 'sent', label: 'Sent emails' },
            ].map((item) => (
              <button
                key={item.value}
                type="button"
                className={`customers-filter ${
                  activeFilter === item.value ? 'active' : ''
                }`}
                onClick={() => setActiveFilter(item.value)}
                aria-pressed={activeFilter === item.value}
              >
                {item.label}
              </button>
            ))}
          </div>

          <label className="customers-sort">
            <span>Sort by</span>

            <select
              value={sortBy}
              onChange={(event) => setSortBy(event.target.value)}
            >
              <option value="recent">Recent activity</option>
              <option value="name">Customer name</option>
              <option value="received">Most received</option>
              <option value="sent">Most sent</option>
            </select>
          </label>
        </div>

        {loading && (
          <div className="customers-loading-panel">
            <div className="customers-spinner" />
            <strong>Loading customers</strong>
            <span>Getting the latest customer information...</span>
          </div>
        )}

        {!loading && error && (
          <div className="customers-error">
            <p>{error}</p>

            <button
              type="button"
              className="customers-refresh"
              onClick={loadCustomers}
            >
              Try again
            </button>
          </div>
        )}

        {!loading && !error && customers.length === 0 && (
          <div className="customers-empty">
            <div className="customers-empty-icon">♙</div>

            <h3>No customers found</h3>

            <p>
              {debouncedSearch
                ? `No customers found for "${debouncedSearch}".`
                : 'Connect your Gmail account and check your inbox.'}
            </p>
          </div>
        )}

        {!loading && !error && customers.length > 0 &&
          visibleCustomers.length === 0 && (
            <div className="customers-empty">
              <div className="customers-empty-icon">⌕</div>

              <h3>No matching customers</h3>

              <p>
                Try another filter to see more customers.
              </p>
            </div>
          )}

        {!loading && !error && visibleCustomers.length > 0 && (
          <div className="customers-table-wrapper">
            <table className="customers-table">
              <thead>
                <tr>
                  <th>CUSTOMER</th>
                  <th>RECEIVED</th>
                  <th>SENT</th>
                  <th>LAST CONTACT</th>
                  <th>LATEST EMAIL</th>
                  <th />
                </tr>
              </thead>

              <tbody>
                {visibleCustomers.map((customer) => (
                  <tr
                    key={customer.email}
                    onClick={() => openCustomer(customer.email)}
                    tabIndex={0}
                    onKeyDown={(event) => {
                      if (
                        event.key === 'Enter' ||
                        event.key === ' '
                      ) {
                        event.preventDefault()
                        openCustomer(customer.email)
                      }
                    }}
                    aria-label={`Open customer ${
                      customer.name || customer.email
                    }`}
                  >
                    <td>
                      <div className="customers-person">
                        <CustomerAvatar
                          name={customer.name}
                          email={customer.email}
                        />

                        <div>
                          <strong>
                            {customer.name || 'Unnamed customer'}
                          </strong>

                          <span>{customer.email}</span>
                        </div>
                      </div>
                    </td>

                    <td>
                      <span className="customers-state-badge received">
                        {formatCount(customer.total_received)}
                      </span>
                    </td>

                    <td>
                      <span className="customers-state-badge sent">
                        {formatCount(customer.total_sent)}
                      </span>
                    </td>

                    <td className="customers-time">
                      {formatDate(customer.last_contact_at)}
                    </td>

                    <td>
                      <div className="customers-subject">
                        <strong>
                          {customer.latest_subject || '(No subject)'}
                        </strong>

                        <span>
                          {customer.latest_snippet ||
                            'No preview available'}
                        </span>
                      </div>
                    </td>

                    <td>
                      <span className="customers-row-arrow">
                        →
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loading && !error && total > 0 && (
          <div className="customers-pagination">
            <span>
              Showing {firstItem}–{lastItem} of {total} customers
            </span>

            <div>
              <button
                type="button"
                className="customers-page-button"
                disabled={currentPage === 0}
                onClick={() =>
                  setCurrentPage((page) => page - 1)
                }
              >
                ← Previous
              </button>

              <span className="customers-page-number">
                Page {currentPage + 1} of {totalPages}
              </span>

              <button
                type="button"
                className="customers-page-button"
                disabled={currentPage >= totalPages - 1}
                onClick={() =>
                  setCurrentPage((page) => page + 1)
                }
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