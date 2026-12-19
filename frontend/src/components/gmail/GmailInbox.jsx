import { useCallback, useEffect, useState } from 'react'

import {
  connectGmail,
  disconnectGmail,
  getGmailEmail,
  getGmailEmails,
  getGmailStatus,
} from '../../api'

import './GmailInbox.css'


function formatDate(dateString) {
  if (!dateString) return ''

  const date = new Date(dateString)

  if (Number.isNaN(date.getTime())) {
    return dateString
  }

  return new Intl.DateTimeFormat('en', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}


function getSenderName(sender = '') {
  const match = sender.match(/^"?([^"<]+)"?\s*</)

  if (match) {
    return match[1].trim()
  }

  return sender || 'Unknown sender'
}


function GmailInbox() {
  const [status, setStatus] = useState({
    connected: false,
    email: null,
  })

  const [emails, setEmails] = useState([])
  const [selectedEmail, setSelectedEmail] = useState(null)

  const [search, setSearch] = useState('')
  const [activeSearch, setActiveSearch] = useState('')

  const [nextPageToken, setNextPageToken] = useState(null)
  const [pageTokens, setPageTokens] = useState([null])
  const [currentPage, setCurrentPage] = useState(0)

  const [loadingStatus, setLoadingStatus] = useState(true)
  const [loadingEmails, setLoadingEmails] = useState(false)
  const [loadingDetails, setLoadingDetails] = useState(false)

  const [error, setError] = useState(() => {
    const params = new URLSearchParams(window.location.search)

    return params.get('gmail') === 'denied'
      ? 'Google authorization was cancelled.'
      : ''
  })

  const [actionLoading, setActionLoading] = useState(false)


  const loadStatus = useCallback(async () => {
    setLoadingStatus(true)

    try {
      const data = await getGmailStatus()

      setStatus({
        connected: data.connected,
        email: data.email,
      })
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingStatus(false)
    }
  }, [])


  const loadEmails = useCallback(async (query, pageToken = null) => {
    setLoadingEmails(true)
    setError('')
    setSelectedEmail(null)

    try {
      const data = await getGmailEmails(
        query,
        20,
        pageToken
      )

      setEmails(data.emails || [])
      setNextPageToken(data.next_page_token || null)
    } catch (err) {
      setError(err.message)
      setEmails([])
      setNextPageToken(null)
    } finally {
      setLoadingEmails(false)
    }
  }, [])


  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const gmailResult = params.get('gmail')

    if (gmailResult === 'connected' || gmailResult === 'denied') {
      window.history.replaceState(
        {},
        document.title,
        window.location.pathname
      )
    }

    const timeout = window.setTimeout(() => {
      loadStatus()
    }, 0)

    return () => window.clearTimeout(timeout)
  }, [loadStatus])


  useEffect(() => {
    if (!status.connected) return

    const timeout = window.setTimeout(() => {
      loadEmails(
        activeSearch,
        pageTokens[currentPage] || null
      )
    }, 0)

    return () => window.clearTimeout(timeout)
  }, [
    status.connected,
    activeSearch,
    currentPage,
    pageTokens,
    loadEmails,
  ])


  async function handleConnect() {
    setActionLoading(true)
    setError('')

    try {
      const data = await connectGmail()

      window.location.assign(data.authorization_url)
    } catch (err) {
      setError(err.message)
      setActionLoading(false)
    }
  }


  async function handleDisconnect() {
    const confirmed = window.confirm(
      'Are you sure you want to disconnect your Gmail account?'
    )

    if (!confirmed) return

    setActionLoading(true)
    setError('')

    try {
      await disconnectGmail()

      setStatus({
        connected: false,
        email: null,
      })

      setEmails([])
      setSelectedEmail(null)
      setPageTokens([null])
      setCurrentPage(0)
      setNextPageToken(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setActionLoading(false)
    }
  }


  function handleSearch(event) {
    event.preventDefault()

    setCurrentPage(0)
    setPageTokens([null])
    setActiveSearch(search.trim())
  }


  async function handleSelectEmail(email) {
    setSelectedEmail(null)
    setLoadingDetails(true)
    setError('')

    try {
      const data = await getGmailEmail(email.id)
      setSelectedEmail(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingDetails(false)
    }
  }


  function handleNextPage() {
    if (!nextPageToken) return

    setPageTokens((previous) => [
      ...previous.slice(0, currentPage + 1),
      nextPageToken,
    ])

    setCurrentPage((previous) => previous + 1)
  }


  function handlePreviousPage() {
    if (currentPage === 0) return

    setCurrentPage((previous) => previous - 1)
  }


  if (loadingStatus) {
    return (
      <div className="gmail-page">
        <div className="gmail-loading">
          Checking Gmail connection...
        </div>
      </div>
    )
  }


  return (
    <div className="gmail-page">

      <div className="gmail-header">
        <div>
          <div className="gmail-eyebrow">
            WORKSPACE INTEGRATION
          </div>

          <h1>Gmail Inbox</h1>

          <p>
            Manage your customer emails directly inside Pulse Support.
          </p>
        </div>

        {status.connected && (
          <div className="gmail-account">
            <div className="gmail-account-indicator" />

            <div className="gmail-account-info">
              <span>Connected account</span>
              <strong>{status.email}</strong>
            </div>

            <button
              className="gmail-disconnect-button"
              onClick={handleDisconnect}
              disabled={actionLoading}
            >
              {actionLoading ? 'Disconnecting...' : 'Disconnect'}
            </button>
          </div>
        )}
      </div>


      {error && (
        <div className="gmail-error">
          <span>{error}</span>

          <button
            onClick={() => setError('')}
            aria-label="Dismiss error"
          >
            ×
          </button>
        </div>
      )}


      {!status.connected ? (

        <div className="gmail-connect-card">
          <div className="gmail-connect-icon">
            ✉
          </div>

          <h2>Connect your Gmail account</h2>

          <p>
            Connect your Google account to access your inbox
            and manage customer emails from one workspace.
          </p>

          <button
            className="gmail-connect-button"
            onClick={handleConnect}
            disabled={actionLoading}
          >
            <span>G</span>

            {actionLoading
              ? 'Connecting...'
              : 'Connect with Google'}
          </button>

          <div className="gmail-security-note">
            Gmail access is restricted to read-only permissions.
          </div>
        </div>

      ) : (

        <div className="gmail-workspace">

          <div className="gmail-toolbar">

            <form
              className="gmail-search"
              onSubmit={handleSearch}
            >
              <span className="gmail-search-icon">
                ⌕
              </span>

              <input
                type="text"
                placeholder="Search emails..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />

              {search && (
                <button
                  type="button"
                  className="gmail-clear-search"
                  onClick={() => {
                    setSearch('')
                    setActiveSearch('')
                    setCurrentPage(0)
                    setPageTokens([null])
                  }}
                >
                  ×
                </button>
              )}

              <button
                type="submit"
                className="gmail-search-button"
              >
                Search
              </button>
            </form>

            <button
              className="gmail-refresh-button"
              onClick={() => loadEmails(
                activeSearch,
                pageTokens[currentPage] || null
              )}
              disabled={loadingEmails}
            >
              ↻ Refresh
            </button>

          </div>


          <div className="gmail-content">

            <div className="gmail-email-panel">

              <div className="gmail-panel-header">
                <div>
                  <h2>Inbox</h2>

                  <span>
                    {emails.length} messages
                  </span>
                </div>

                <div className="gmail-pagination">
                  <button
                    onClick={handlePreviousPage}
                    disabled={currentPage === 0 || loadingEmails}
                  >
                    ‹
                  </button>

                  <span>{currentPage + 1}</span>

                  <button
                    onClick={handleNextPage}
                    disabled={!nextPageToken || loadingEmails}
                  >
                    ›
                  </button>
                </div>
              </div>


              {loadingEmails ? (

                <div className="gmail-empty-state">
                  Loading emails...
                </div>

              ) : emails.length === 0 ? (

                <div className="gmail-empty-state">
                  <div>✉</div>
                  <h3>No emails found</h3>
                  <p>
                    Your inbox is empty or no messages match your search.
                  </p>
                </div>

              ) : (

                <div className="gmail-email-list">

                  {emails.map((email) => (

                    <button
                      key={email.id}
                      className={`gmail-email-item ${
                        selectedEmail?.id === email.id
                          ? 'selected'
                          : ''
                      }`}
                      onClick={() => handleSelectEmail(email)}
                    >

                      <div className="gmail-email-top">
                        <strong>
                          {getSenderName(email.from)}
                        </strong>

                        <span>
                          {formatDate(email.date)}
                        </span>
                      </div>

                      <div className="gmail-email-subject">
                        {email.subject || '(No subject)'}
                      </div>

                      <div className="gmail-email-snippet">
                        {email.snippet}
                      </div>

                    </button>

                  ))}

                </div>
              )}

            </div>


            <div className="gmail-details-panel">

              {loadingDetails ? (

                <div className="gmail-empty-state">
                  Loading email...
                </div>

              ) : selectedEmail ? (

                <div className="gmail-email-details">

                  <button
                    className="gmail-back-button"
                    onClick={() => setSelectedEmail(null)}
                  >
                    ← Back to inbox
                  </button>

                  <h2>
                    {selectedEmail.subject || '(No subject)'}
                  </h2>

                  <div className="gmail-detail-meta">
                    <div>
                      <strong>From:</strong>
                      <span>{selectedEmail.from}</span>
                    </div>

                    <div>
                      <strong>To:</strong>
                      <span>{selectedEmail.to || 'Unknown'}</span>
                    </div>

                    <div>
                      <strong>Date:</strong>
                      <span>{formatDate(selectedEmail.date)}</span>
                    </div>
                  </div>

                  <div className="gmail-email-body">
                    {selectedEmail.body || 'This email has no readable text content.'}
                  </div>

                </div>

              ) : (

                <div className="gmail-empty-state gmail-details-empty">
                  <div>✉</div>
                  <h3>Select an email</h3>
                  <p>
                    Choose a message from your inbox to read it here.
                  </p>
                </div>

              )}

            </div>

          </div>

        </div>

      )}

    </div>
  )
}


export default GmailInbox