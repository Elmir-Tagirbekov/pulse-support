import { useCallback, useEffect, useState } from 'react'

import {
  connectGmail,
  disconnectGmail,
  getGmailEmail,
  getGmailEmails,
  getGmailStatus,
  analyzeGmailEmail,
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


function getPriorityClass(priority = '') {
  return priority.toLowerCase()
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

  // AI Analyzer state
  const [analysis, setAnalysis] = useState(null)
  const [analyzing, setAnalyzing] = useState(false)
  const [copySuccess, setCopySuccess] = useState(false)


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
    setAnalysis(null)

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
      setAnalysis(null)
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
    setAnalysis(null)
    setCopySuccess(false)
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


  async function handleAnalyzeEmail() {
    if (!selectedEmail?.id) return

    setAnalyzing(true)
    setAnalysis(null)
    setError('')
    setCopySuccess(false)

    try {
      const data = await analyzeGmailEmail(selectedEmail.id)

      setAnalysis(data.analysis)
    } catch (err) {
      setError(err.message)
    } finally {
      setAnalyzing(false)
    }
  }


  async function handleCopyReply() {
    const reply = analysis?.suggested_reply

    if (!reply) return

    try {
      await navigator.clipboard.writeText(reply)

      setCopySuccess(true)

      window.setTimeout(() => {
        setCopySuccess(false)
      }, 2500)
    } catch {
      setError('Unable to copy the reply. Please copy it manually.')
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
                    onClick={() => {
                      setSelectedEmail(null)
                      setAnalysis(null)
                    }}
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


                  {/* AI EMAIL ANALYZER */}

                  <div className="gmail-analyzer">

                    <div className="gmail-analyzer-header">
                      <div>
                        <div className="gmail-eyebrow">
                          PULSE AI
                        </div>

                        <h3>AI Email Analysis</h3>
                      </div>

                      <span className="gmail-ai-badge">
                        ✦ Gemini
                      </span>
                    </div>

                    <p className="gmail-analyzer-description">
                      Analyze this email and generate a suggested customer reply.
                    </p>

                    <button
                      className="gmail-analyze-button"
                      onClick={handleAnalyzeEmail}
                      disabled={analyzing}
                    >
                      {analyzing
                        ? 'Analyzing email...'
                        : analysis
                          ? '↻ Analyze again'
                          : '✦ Analyze with AI'}
                    </button>


                    {analyzing && (
                      <div className="gmail-analysis-loading">
                        <div className="gmail-analysis-spinner" />
                        <span>
                          Gemini is analyzing the email...
                        </span>
                      </div>
                    )}


                    {analysis && (

                      <div className="gmail-analysis-results">

                        <div className="gmail-analysis-grid">

                          <div className="gmail-analysis-card">
                            <span>Category</span>
                            <strong>{analysis.category || 'Unknown'}</strong>
                          </div>

                          <div className="gmail-analysis-card">
                            <span>Priority</span>

                            <strong
                              className={`gmail-priority ${getPriorityClass(
                                analysis.priority
                              )}`}
                            >
                              {analysis.priority || 'Unknown'}
                            </strong>
                          </div>

                          <div className="gmail-analysis-card">
                            <span>Sentiment</span>
                            <strong>{analysis.sentiment || 'Unknown'}</strong>
                          </div>

                        </div>


                        <div className="gmail-analysis-section">
                          <h4>Customer intent</h4>

                          <p>
                            {analysis.customer_intent || 'No information available.'}
                          </p>
                        </div>


                        <div className="gmail-analysis-section">
                          <h4>Email summary</h4>

                          <p>
                            {analysis.summary || 'No summary available.'}
                          </p>
                        </div>


                        <div className="gmail-suggested-reply">

                          <div className="gmail-suggested-reply-header">
                            <h4>Suggested Reply</h4>

                            <span>AI generated</span>
                          </div>

                          <div className="gmail-suggested-reply-content">
                            {analysis.suggested_reply || 'No reply generated.'}
                          </div>

                          {analysis.suggested_reply && (
                            <button
                              className="gmail-copy-button"
                              onClick={handleCopyReply}
                            >
                              {copySuccess
                                ? '✓ Copied!'
                                : 'Copy Reply'}
                            </button>
                          )}

                        </div>

                        <div className="gmail-analysis-disclaimer">
                          Review the suggested reply before sending it to the customer.
                        </div>

                      </div>

                    )}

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