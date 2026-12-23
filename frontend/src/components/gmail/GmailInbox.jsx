import { useCallback, useEffect, useState } from 'react'

import {
  connectGmail,
  disconnectGmail,
  getGmailEmail,
  getGmailEmails,
  getGmailStatus,
  analyzeGmailEmail,
  sendGmailEmail,
  getEmailAutomationRules,
  saveEmailAutomationRule,
  deleteEmailAutomationRule,
} from '../../api'

import { createApprovalQueueDraft } from '../../approvalQueueApi'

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


function getSenderEmail(sender = '') {
  const match = sender.match(/<([^>]+)>/)

  if (match) {
    return match[1].trim().toLowerCase()
  }

  const emailMatch = sender.match(
    /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i
  )

  return emailMatch ? emailMatch[0].toLowerCase() : ''
}


function getPriorityClass(priority = '') {
  return priority.toLowerCase()
}


function getModeLabel(mode) {
  const labels = {
    manual: 'Manual',
    approval: 'Approval',
    automatic: 'Automatic',
  }

  return labels[mode] || 'Manual'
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

  // Approval Queue state
  const [addingToQueue, setAddingToQueue] = useState(false)
  const [queueSuccess, setQueueSuccess] = useState('')

  // Email Automation state
  const [automationRules, setAutomationRules] = useState([])
  const [loadingRules, setLoadingRules] = useState(false)
  const [savingRule, setSavingRule] = useState(false)
  const [deletingRule, setDeletingRule] = useState(null)

  const [newRuleEmail, setNewRuleEmail] = useState('')
  const [newRuleMode, setNewRuleMode] = useState('manual')

  // Manual Reply Composer state
  const [replyComposerOpen, setReplyComposerOpen] = useState(false)
  const [replyRecipient, setReplyRecipient] = useState('')
  const [replySubject, setReplySubject] = useState('')
  const [replyBody, setReplyBody] = useState('')
  const [sendingEmail, setSendingEmail] = useState(false)
  const [sendSuccess, setSendSuccess] = useState('')


  function resetReplyComposer() {
    setReplyComposerOpen(false)
    setReplyRecipient('')
    setReplySubject('')
    setReplyBody('')
    setSendSuccess('')
  }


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
    setQueueSuccess('')
    resetReplyComposer()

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


  const loadAutomationRules = useCallback(async () => {
    setLoadingRules(true)

    try {
      const data = await getEmailAutomationRules()

      setAutomationRules(data.rules || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingRules(false)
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


  useEffect(() => {
    if (!status.connected) return

    const timeout = window.setTimeout(() => {
      loadAutomationRules()
    }, 0)

    return () => window.clearTimeout(timeout)
  }, [status.connected, loadAutomationRules])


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
      setQueueSuccess('')
      setPageTokens([null])
      setCurrentPage(0)
      setNextPageToken(null)
      setAutomationRules([])
      resetReplyComposer()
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
    setQueueSuccess('')
    resetReplyComposer()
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
    setQueueSuccess('')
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


  // Add Gemini's suggested reply to Approval Queue
  async function handleAddToApprovalQueue() {
    if (!selectedEmail?.id || !analysis?.suggested_reply?.trim()) {
      setError('Please analyze the email first.')
      return
    }

    const recipient = getSenderEmail(selectedEmail.from)

    if (!recipient) {
      setError('Unable to determine the sender email address.')
      return
    }

    const originalSubject = selectedEmail.subject || ''

    const subject = /^re:/i.test(originalSubject)
      ? originalSubject
      : `Re: ${originalSubject}`

    setAddingToQueue(true)
    setError('')
    setQueueSuccess('')

    try {
      await createApprovalQueueDraft({
        gmailMessageId: selectedEmail.id,
        gmailThreadId: selectedEmail.thread_id || null,
        recipient,
        subject,
        draftBody: analysis.suggested_reply,
      })

      setQueueSuccess(
        'AI reply added to Approval Queue successfully.'
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setAddingToQueue(false)
    }
  }


  function handleOpenReplyComposer() {
    if (!selectedEmail) return

    const senderEmail = getSenderEmail(selectedEmail.from)
    const originalSubject = selectedEmail.subject || ''

    const replySubject = /^re:/i.test(originalSubject)
      ? originalSubject
      : `Re: ${originalSubject}`

    setReplyRecipient(senderEmail)
    setReplySubject(replySubject)
    setReplyBody('')
    setSendSuccess('')
    setError('')
    setReplyComposerOpen(true)
  }


  function handleUseAiReply() {
    const suggestedReply = analysis?.suggested_reply

    if (!suggestedReply) return

    if (!replyComposerOpen) {
      handleOpenReplyComposer()
    }

    setReplyBody(suggestedReply)
    setSendSuccess('')
  }


  async function handleSendEmail(event) {
    event.preventDefault()

    const recipient = replyRecipient.trim()
    const subject = replySubject.trim()
    const body = replyBody.trim()

    if (!recipient || !subject || !body) {
      setError('Please complete the recipient, subject, and message fields.')
      return
    }

    const confirmed = window.confirm(
      `Send this email to ${recipient}?`
    )

    if (!confirmed) return

    setSendingEmail(true)
    setError('')
    setSendSuccess('')

    try {
      await sendGmailEmail(
        recipient,
        subject,
        body
      )

      setSendSuccess('Email sent successfully.')
      setReplyBody('')
    } catch (err) {
      setError(err.message)
    } finally {
      setSendingEmail(false)
    }
  }


  async function handleSaveRule(event) {
    event.preventDefault()

    const emailAddress = newRuleEmail.trim().toLowerCase()

    if (!emailAddress) {
      setError('Please enter an email address.')
      return
    }

    setSavingRule(true)
    setError('')

    try {
      await saveEmailAutomationRule(
        emailAddress,
        newRuleMode
      )

      setNewRuleEmail('')
      setNewRuleMode('manual')

      await loadAutomationRules()
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingRule(false)
    }
  }


  async function handleChangeRuleMode(emailAddress, mode) {
    setSavingRule(true)
    setError('')

    try {
      await saveEmailAutomationRule(emailAddress, mode)
      await loadAutomationRules()
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingRule(false)
    }
  }


  async function handleDeleteRule(emailAddress) {
    const confirmed = window.confirm(
      `Delete the automation rule for ${emailAddress}?`
    )

    if (!confirmed) return

    setDeletingRule(emailAddress)
    setError('')

    try {
      await deleteEmailAutomationRule(emailAddress)
      await loadAutomationRules()
    } catch (err) {
      setError(err.message)
    } finally {
      setDeletingRule(null)
    }
  }


  function getEmailAutomationMode(emailAddress) {
    const rule = automationRules.find(
      (item) => item.email_address.toLowerCase() === emailAddress.toLowerCase()
    )

    return rule?.mode || 'manual'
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
            Pulse Support can read your inbox and send emails when you explicitly confirm.
          </div>
        </div>

      ) : (

        <div className="gmail-workspace">

          {/* EMAIL AUTOMATION RULES */}

          <section className="gmail-automation">

            <div className="gmail-automation-header">
              <div>
                <div className="gmail-eyebrow">
                  PULSE AUTOMATION
                </div>

                <h2>Email Automation Rules</h2>

                <p>
                  Choose how Pulse Support should handle emails from specific senders.
                </p>
              </div>

              <button
                className="gmail-automation-refresh"
                onClick={loadAutomationRules}
                disabled={loadingRules}
              >
                ↻ Refresh
              </button>
            </div>


            <div className="gmail-automation-notice">
              <strong>Default behavior: Manual</strong>

              <span>
                Senders without an explicitly configured rule are always handled manually.
              </span>
            </div>


            <form
              className="gmail-automation-form"
              onSubmit={handleSaveRule}
            >

              <div className="gmail-automation-field">
                <label htmlFor="automation-email">
                  Sender email address
                </label>

                <input
                  id="automation-email"
                  type="email"
                  placeholder="customer@example.com"
                  value={newRuleEmail}
                  onChange={(event) => setNewRuleEmail(event.target.value)}
                  required
                />
              </div>


              <div className="gmail-automation-field">
                <label htmlFor="automation-mode">
                  Automation mode
                </label>

                <select
                  id="automation-mode"
                  value={newRuleMode}
                  onChange={(event) => setNewRuleMode(event.target.value)}
                >
                  <option value="manual">Manual</option>
                  <option value="approval">Approval</option>
                  <option value="automatic">Automatic</option>
                </select>
              </div>


              <button
                type="submit"
                className="gmail-automation-add"
                disabled={savingRule}
              >
                {savingRule ? 'Saving...' : '+ Add rule'}
              </button>

            </form>


            <div className="gmail-automation-list-header">
              <h3>Configured senders</h3>

              <span>
                {automationRules.length} rules
              </span>
            </div>


            {loadingRules ? (

              <div className="gmail-automation-empty">
                Loading automation rules...
              </div>

            ) : automationRules.length === 0 ? (

              <div className="gmail-automation-empty">
                <strong>No automation rules yet</strong>

                <span>
                  All incoming emails will use Manual mode until you configure a sender.
                </span>
              </div>

            ) : (

              <div className="gmail-automation-list">

                {automationRules.map((rule) => (

                  <div
                    className="gmail-automation-item"
                    key={rule.id}
                  >

                    <div className="gmail-automation-sender">
                      <strong>{rule.email_address}</strong>

                      <span>
                        Updated {formatDate(rule.updated_at)}
                      </span>
                    </div>


                    <select
                      className={`gmail-automation-mode ${rule.mode}`}
                      value={rule.mode}
                      onChange={(event) => handleChangeRuleMode(
                        rule.email_address,
                        event.target.value
                      )}
                      disabled={savingRule || deletingRule === rule.email_address}
                      aria-label={`Automation mode for ${rule.email_address}`}
                    >
                      <option value="manual">Manual</option>
                      <option value="approval">Approval</option>
                      <option value="automatic">Automatic</option>
                    </select>


                    <button
                      className="gmail-automation-delete"
                      onClick={() => handleDeleteRule(rule.email_address)}
                      disabled={deletingRule === rule.email_address}
                    >
                      {deletingRule === rule.email_address
                        ? 'Deleting...'
                        : 'Delete'}
                    </button>

                  </div>

                ))}

              </div>

            )}

          </section>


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
                      setQueueSuccess('')
                      resetReplyComposer()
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


                  <div className="gmail-automation-email-status">
                    <span>Automation mode for this sender</span>

                    <strong className={getEmailAutomationMode(
                      getSenderEmail(selectedEmail.from)
                    )}>
                      {getModeLabel(
                        getEmailAutomationMode(
                          getSenderEmail(selectedEmail.from)
                        )
                      )}
                    </strong>
                  </div>


                  <div className="gmail-email-body">
                    {selectedEmail.body || 'This email has no readable text content.'}
                  </div>


                  {/* MANUAL REPLY BUTTON */}

                  <div className="gmail-reply-actions">
                    <button
                      className="gmail-reply-button"
                      onClick={handleOpenReplyComposer}
                    >
                      ↩ Reply
                    </button>
                  </div>


                  {/* MANUAL REPLY COMPOSER */}

                  {replyComposerOpen && (

                    <section className="gmail-reply-composer">

                      <div className="gmail-reply-composer-header">
                        <div>
                          <div className="gmail-eyebrow">
                            MANUAL EMAIL
                          </div>

                          <h3>Compose Reply</h3>
                        </div>

                        <button
                          type="button"
                          className="gmail-reply-close"
                          onClick={resetReplyComposer}
                          disabled={sendingEmail}
                          aria-label="Close reply composer"
                        >
                          ×
                        </button>
                      </div>


                      <form onSubmit={handleSendEmail}>

                        <div className="gmail-reply-field">
                          <label htmlFor="reply-recipient">
                            To
                          </label>

                          <input
                            id="reply-recipient"
                            type="email"
                            value={replyRecipient}
                            onChange={(event) => setReplyRecipient(event.target.value)}
                            placeholder="customer@example.com"
                            required
                          />
                        </div>


                        <div className="gmail-reply-field">
                          <label htmlFor="reply-subject">
                            Subject
                          </label>

                          <input
                            id="reply-subject"
                            type="text"
                            value={replySubject}
                            onChange={(event) => setReplySubject(event.target.value)}
                            placeholder="Email subject"
                            maxLength={998}
                            required
                          />
                        </div>


                        <div className="gmail-reply-field">
                          <label htmlFor="reply-body">
                            Message
                          </label>

                          <textarea
                            id="reply-body"
                            value={replyBody}
                            onChange={(event) => {
                              setReplyBody(event.target.value)
                              setSendSuccess('')
                            }}
                            placeholder="Write your reply..."
                            rows={9}
                            maxLength={100000}
                            required
                          />
                        </div>


                        {analysis?.suggested_reply && (
                          <button
                            type="button"
                            className="gmail-use-ai-reply"
                            onClick={handleUseAiReply}
                            disabled={sendingEmail}
                          >
                            ✦ Use AI Reply
                          </button>
                        )}


                        {sendSuccess && (
                          <div className="gmail-send-success">
                            ✓ {sendSuccess}
                          </div>
                        )}


                        <div className="gmail-reply-footer">

                          <button
                            type="button"
                            className="gmail-reply-cancel"
                            onClick={resetReplyComposer}
                            disabled={sendingEmail}
                          >
                            Cancel
                          </button>

                          <button
                            type="submit"
                            className="gmail-send-button"
                            disabled={
                              sendingEmail ||
                              !replyRecipient.trim() ||
                              !replySubject.trim() ||
                              !replyBody.trim()
                            }
                          >
                            {sendingEmail
                              ? 'Sending...'
                              : 'Send Email →'}
                          </button>

                        </div>

                      </form>

                      <div className="gmail-reply-disclaimer">
                        Your email will only be sent after you confirm the action.
                      </div>

                    </section>

                  )}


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
                            <div className="gmail-suggested-reply-actions">

                              <button
                                className="gmail-copy-button"
                                onClick={handleCopyReply}
                              >
                                {copySuccess
                                  ? '✓ Copied!'
                                  : 'Copy Reply'}
                              </button>

                              <button
                                className="gmail-use-ai-reply"
                                onClick={handleUseAiReply}
                              >
                                Use AI Reply
                              </button>

                              <button
                                type="button"
                                className="gmail-reply-button"
                                onClick={handleAddToApprovalQueue}
                                disabled={addingToQueue || Boolean(queueSuccess)}
                              >
                                {addingToQueue
                                  ? 'Adding...'
                                  : queueSuccess
                                    ? '✓ Added to Queue'
                                    : '+ Add to Approval Queue'}
                              </button>

                            </div>
                          )}

                        </div>


                        {queueSuccess && (
                          <div className="gmail-send-success">
                            ✓ {queueSuccess}
                          </div>
                        )}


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