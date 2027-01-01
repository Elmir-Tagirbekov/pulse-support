
import { useCallback, useEffect, useState } from 'react'

import {
  getApprovalQueue,
  getApprovalQueueHistory,
  updateApprovalQueueDraft,
  approveApprovalQueueItem,
  rejectApprovalQueueItem,
} from '../approvalQueueApi'

import './ApprovalQueue.css'

const STATUS_OPTIONS = [
  'pending',
  'approved',
  'rejected',
  'sending',
  'sent',
  'failed',
]

const HISTORY_ACTION_LABELS = {
  created: 'Email added to queue',
  draft_updated: 'Draft updated',
  approved: 'Reply approved',
  rejected: 'Reply rejected',
  sending_started: 'Email sending started',
  sent: 'Email successfully sent',
  sending_failed: 'Email sending failed',
}

function formatDate(value) {
  if (!value) return 'Unknown date'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return date.toLocaleString()
}

function getHistoryDetails(details) {
  if (!details) return {}

  if (typeof details === 'object') return details

  try {
    return JSON.parse(details)
  } catch {
    return { message: details }
  }
}

function ApprovalQueue() {
  const [items, setItems] = useState([])
  const [selectedItem, setSelectedItem] = useState(null)
  const [history, setHistory] = useState([])

  const [statusFilter, setStatusFilter] = useState('pending')
  const [draftBody, setDraftBody] = useState('')

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadItems = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const result = await getApprovalQueue(statusFilter || null, 50, 0)
      const newItems = result.items || []

      setItems(newItems)

      setSelectedItem((current) => {
        if (!current) return null

        return newItems.find((item) => item.id === current.id) || null
      })
    } catch (err) {
      setError(err.message || 'Failed to load approval queue.')
    } finally {
      setLoading(false)
    }
  }, [statusFilter])

  useEffect(() => {
    let cancelled = false

    async function fetchItems() {
      setLoading(true)
      setError('')

      try {
        const result = await getApprovalQueue(statusFilter || null, 50, 0)

        if (cancelled) return

        const newItems = result.items || []
        setItems(newItems)

        setSelectedItem((current) => {
          if (!current) return null

          return newItems.find((item) => item.id === current.id) || null
        })
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Failed to load approval queue.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    fetchItems()

    return () => {
      cancelled = true
    }
  }, [statusFilter])

  useEffect(() => {
    if (!selectedItem) return undefined

    let cancelled = false

    async function fetchHistory() {
      try {
        const result = await getApprovalQueueHistory(selectedItem.id)

        if (!cancelled) {
          setHistory(result.history || [])
        }
      } catch {
        if (!cancelled) {
          setHistory([])
        }
      }
    }

    fetchHistory()

    return () => {
      cancelled = true
    }
  }, [selectedItem])

  function selectItem(item) {
    setSelectedItem(item)
    setDraftBody(item.draft_body || '')
    setHistory([])
    setSuccess('')
    setError('')
  }

  async function handleSaveDraft() {
    if (!selectedItem) return

    setSaving(true)
    setError('')
    setSuccess('')

    try {
      const updated = await updateApprovalQueueDraft(
        selectedItem.id,
        draftBody
      )

      setSelectedItem(updated)
      setSuccess('Draft saved successfully.')

      await loadItems()
    } catch (err) {
      setError(err.message || 'Failed to save draft.')
    } finally {
      setSaving(false)
    }
  }

  async function handleApprove() {
    if (!selectedItem) return

    const confirmed = window.confirm(
      'Approve and SEND this email to ' +
      selectedItem.recipient +
      '? This action will send the email through Gmail.'
    )

    if (!confirmed) return

    setSaving(true)
    setError('')
    setSuccess('')

    try {
      await approveApprovalQueueItem(selectedItem.id)

      setSuccess('Email sent successfully through Gmail!')

      setSelectedItem(null)
      setDraftBody('')
      setHistory([])

      await loadItems()
    } catch (err) {
      setError(
        err.message || 'Email sending failed. Check the queue status before retrying.'
      )

      await loadItems()
    } finally {
      setSaving(false)
    }
  }

  async function handleReject() {
    if (!selectedItem) return

    const confirmed = window.confirm(
      'Are you sure you want to reject this reply?'
    )

    if (!confirmed) return

    setSaving(true)
    setError('')
    setSuccess('')

    try {
      await rejectApprovalQueueItem(selectedItem.id)

      setSuccess('Reply rejected successfully.')

      setSelectedItem(null)
      setDraftBody('')
      setHistory([])

      await loadItems()
    } catch (err) {
      setError(err.message || 'Failed to reject reply.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="approval-page">
      <div className="approval-header">
        <div>
          <span className="approval-eyebrow">
            EMAIL MANAGEMENT
          </span>

          <h1>Approval Queue</h1>

          <p>
            Review AI-generated replies before taking action.
          </p>
        </div>

        <button
          className="approval-refresh"
          onClick={loadItems}
          disabled={loading}
        >
          {loading ? 'Loading...' : 'Refresh'}
        </button>
      </div>

      {error && (
        <div className="approval-alert approval-alert-error">
          {error}
        </div>
      )}

      {success && (
        <div className="approval-alert approval-alert-success">
          {success}
        </div>
      )}

      <div className="approval-layout">
        <section className="approval-list-panel">
          <div className="approval-list-header">
            <h2>Queue items</h2>

            <select
              value={statusFilter}
              onChange={(event) => {
                setStatusFilter(event.target.value)
                setSelectedItem(null)
                setDraftBody('')
                setHistory([])
                setSuccess('')
                setError('')
              }}
            >
              <option value="">All statuses</option>

              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status.charAt(0).toUpperCase() + status.slice(1)}
                </option>
              ))}
            </select>
          </div>

          {loading ? (
            <div className="approval-empty">
              Loading queue...
            </div>
          ) : items.length === 0 ? (
            <div className="approval-empty approval-empty-state">
              <div className="approval-empty-icon" aria-hidden="true">
                {statusFilter === 'pending' ? '✓' : '✉'}
              </div>

              <span className="approval-empty-eyebrow">
                {statusFilter === 'pending' ? 'INBOX ZERO' : 'QUEUE STATUS'}
              </span>

              <h3>
                {statusFilter === 'pending'
                  ? 'All caught up!'
                  : `No ${statusFilter || 'queue'} emails`}
              </h3>

              <p>
                {statusFilter === 'pending'
                  ? 'New AI-generated drafts will appear here when they are ready for your review.'
                  : 'There are no emails in this status right now. Check your Inbox for the latest messages.'}
              </p>

              <button
                type="button"
                className="approval-empty-action"
                onClick={() => {
                  document.querySelector('.sidebar a[href="#inbox"]')?.click()
                }}
              >
                Open Inbox
                <span aria-hidden="true">→</span>
              </button>
            </div>
          ) : (
            <div className="approval-items">
              {items.map((item) => (
                <button
                  key={item.id}
                  className={`approval-item ${
                    selectedItem?.id === item.id
                      ? 'approval-item-active'
                      : ''
                  }`}
                  onClick={() => selectItem(item)}
                >
                  <div className="approval-item-top">
                    <span className="approval-item-subject">
                      {item.subject || 'No subject'}
                    </span>

                    <span
                      className={`approval-status status-${item.status}`}
                    >
                      {item.status}
                    </span>
                  </div>

                  <span className="approval-item-recipient">
                    {item.recipient || 'Unknown recipient'}
                  </span>

                  <span className="approval-item-date">
                    {formatDate(item.created_at)}
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="approval-detail-panel">
          {!selectedItem ? (
            <div className="approval-detail-empty">
              <div className="approval-detail-icon">✉</div>

              <h2>Select an email</h2>

              <p>
                Choose an item from the queue to review its AI-generated reply.
              </p>
            </div>
          ) : (
            <div className="approval-detail">
              <div className="approval-detail-header">
                <div>
                  <span className="approval-eyebrow">
                    EMAIL REVIEW
                  </span>

                  <h2>
                    {selectedItem.subject || 'No subject'}
                  </h2>
                </div>

                <span
                  className={`approval-status status-${selectedItem.status}`}
                >
                  {selectedItem.status}
                </span>
              </div>

              <div className="approval-email-info">
                <div>
                  <span>Recipient</span>
                  <strong>
                    {selectedItem.recipient || 'Unknown'}
                  </strong>
                </div>

                <div>
                  <span>Created</span>
                  <strong>
                    {formatDate(selectedItem.created_at)}
                  </strong>
                </div>

                <div>
                  <span>Gmail message ID</span>
                  <strong>
                    {selectedItem.gmail_message_id}
                  </strong>
                </div>
              </div>

              <div className="approval-draft-section">
                <div className="approval-section-heading">
                  <h3>Suggested reply</h3>

                  <span>
                    {selectedItem.status === 'pending'
                      ? 'Editable'
                      : 'Read only'}
                  </span>
                </div>

                <textarea
                  value={draftBody}
                  onChange={(event) => setDraftBody(event.target.value)}
                  readOnly={selectedItem.status !== 'pending'}
                  placeholder="No reply content available."
                />
              </div>

              {selectedItem.status === 'pending' && (
                <div className="approval-actions">
                  <button
                    className="approval-save-button"
                    onClick={handleSaveDraft}
                    disabled={saving}
                  >
                    Save changes
                  </button>

                  <button
                    className="approval-reject-button"
                    onClick={handleReject}
                    disabled={saving}
                  >
                    Reject
                  </button>

                  <button
                    className="approval-approve-button"
                    onClick={handleApprove}
                    disabled={saving}
                  >
                    {saving ? 'Sending...' : 'Approve & Send'}
                  </button>
                </div>
              )}

              <div className="approval-history-section">
                <h3>Activity history</h3>

                {history.length === 0 ? (
                  <p className="approval-history-empty">
                    No history available.
                  </p>
                ) : (
                  <div className="approval-history-list">
                    {history.map((entry) => {
                      const details = getHistoryDetails(entry.details)

                      return (
                        <div
                          className="approval-history-entry"
                          key={entry.id}
                        >
                          <div className="approval-history-dot" />

                          <div>
                            <strong>
                              {HISTORY_ACTION_LABELS[entry.action] ||
                                entry.action.replaceAll('_', ' ')}
                            </strong>

                            <span>
                              {formatDate(entry.created_at)}
                            </span>

                            {details.message && (
                              <p className="history-message">
                                {details.message}
                              </p>
                            )}

                            {details.error && (
                              <p className="history-error">
                                Error: {details.error}
                              </p>
                            )}

                            {details.gmail_sent_message_id && (
                              <p className="history-meta">
                                Gmail Message ID: {details.gmail_sent_message_id}
                              </p>
                            )}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

export default ApprovalQueue