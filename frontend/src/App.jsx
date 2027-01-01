import { useCallback, useEffect, useState } from 'react'
import './App.css'

import {
  getConversations,
  getConversation,
  deleteConversation,
  renameConversation,
  getDashboardStats,
} from './api.js'
 
import ChatAssistant from './ChatAssistant.jsx'
import GmailInbox from './components/gmail/GmailInbox.jsx'
import ApprovalQueue from './components/ApprovalQueue.jsx'
import Customers from './components/Customers.jsx'
import Settings from './components/settings/Settings.jsx'

const PAGE_SIZE = 20

function formatDate(dateString) {
  if (!dateString) return 'Unknown'

  const date = new Date(dateString)

  if (Number.isNaN(date.getTime())) return 'Unknown'

  return date.toLocaleString()
}

function getConversationTitle(conversation) {
  const title = conversation?.title?.trim()

  if (title) return title

  const id = conversation?.id

  return id ? `Conversation ${id.slice(0, 8)}` : 'Untitled conversation'
}

function Icon({ name, size = 20 }) {
  const paths = {
    grid: <>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
    </>,

    chat: <>
      <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8A8.5 8.5 0 0 1 8.7 3.9a8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z" />
    </>,

    inbox: <>
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M3 13h5l2 3h4l2-3h5" />
    </>,

    users: <>
      <path d="M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
      <circle cx="10" cy="7" r="4" />
      <path d="M20 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
    </>,

    bot: <>
      <rect x="3" y="7" width="18" height="14" rx="3" />
      <path d="M12 3v4M8 13h.01M16 13h.01M9 17h6" />
    </>,

    chart: <>
      <path d="M3 3v18h18" />
      <path d="m19 9-5 5-4-4-5 5" />
    </>,

    settings: <>
      <circle cx="12" cy="12" r="3" />
      <path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.6-1.4-2.4 1.4-1.1a8 8 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.6 1.4 2.4-1.4 1.1a8 8 0 0 1 0 2Z" />
    </>,

    search: <>
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-4-4" />
    </>,

    check: <>
      <path d="m5 12 4 4L19 6" />
    </>,

    clock: <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>,

    more: <>
      <circle cx="5" cy="12" r="1" />
      <circle cx="12" cy="12" r="1" />
      <circle cx="19" cy="12" r="1" />
    </>,
  }

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  )
}

function Sidebar({ total, activePage, onNavigate, user }) {
  const email = user?.email || 'Account'
  const initials = email.split('@')[0].slice(0, 2).toUpperCase()
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">
          <span>✦</span>
        </div>

        <span>
          pulse<span className="brand-light">support</span>
        </span>
      </div>

      <div className="workspace">
  <div className="workspace-avatar">{initials}</div>

  <div className="workspace-info">
    <strong title={email}>{email}</strong>
    <span>Personal account</span>
  </div>

  <span className="workspace-arrow">⌄</span>
</div>

      <div className="nav-section">
        <span className="nav-label">WORKSPACE</span>

        <a
          href="#dashboard"
          className={`nav-item ${activePage === 'dashboard' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('dashboard')
          }}
        >
          <Icon name="grid" />
          <span>Dashboard</span>
        </a>

        <a
          href="#conversations"
          className={`nav-item ${activePage === 'conversations' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('conversations')
          }}
        >
          <Icon name="chat" />
          <span>Conversations</span>
          <span className="nav-count">{total ?? 0}</span>
        </a>

        <a
          href="#inbox"
          className={`nav-item ${activePage === 'inbox' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('inbox')
          }}
        >
          <Icon name="inbox" />
          <span>Inbox</span>
        </a>

        <a
          href="#approval-queue"
          className={`nav-item ${activePage === 'approval-queue' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('approval-queue')
          }}
        >
          <Icon name="check" />
          <span>Approval Queue</span>
        </a>

        <a
          href="#customers"
          className={`nav-item ${activePage === 'customers' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('customers')
          }}
        >
          <Icon name="users" />
          <span>Customers</span>
        </a>
      </div>

      <div className="nav-section">
        <span className="nav-label">INTELLIGENCE</span>

        <a
          href="#ai-assistant"
          className={`nav-item ${activePage === 'ai-assistant' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('ai-assistant')
          }}
        >
          <Icon name="bot" />
          <span>AI Assistant</span>
          <span className="ai-badge">AI</span>
        </a>

        <a
          href="#analytics"
          className={`nav-item ${activePage === 'analytics' ? 'active' : ''}`}
          onClick={(event) => {
            event.preventDefault()
            onNavigate('analytics')
          }}
        >
          <Icon name="chart" />
          <span>Analytics</span>
        </a>
      </div>

      <div className="sidebar-bottom">
        <a
  href="#settings"
  className={`nav-item ${activePage === 'settings' ? 'active' : ''}`}
  onClick={(event) => {
    event.preventDefault()
    onNavigate('settings')
  }}
>
  <Icon name="settings" />
  <span>Settings</span>
</a>

        <div className="sidebar-divider" />

        <div className="profile">
  <div className="profile-avatar">{initials}</div>

  <div className="profile-info">
    <strong title={email}>{email}</strong>
    <span>Signed in</span>
  </div>

  <Icon name="more" size={18} />
</div>
      </div>
    </aside>
  )
}

function StatCard({ stat }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span className="stat-label">{stat.label}</span>

        <div className={`stat-icon ${stat.color}`}>
          <Icon name={stat.icon} size={19} />
        </div>
      </div>

      <div className="stat-value">{stat.value}</div>

      <div className="stat-footer">
        <span className="stat-change">{stat.change}</span>
        <span className="stat-note">{stat.note}</span>
      </div>
    </div>
  )
}

function ActivityChart({ activity = [], selectedPeriod = 7 }) {
  const labelInterval = selectedPeriod === 7 ? 1 : selectedPeriod === 30 ? 5 : 10

  const maxCount = Math.max(
    1,
    ...activity.map((item) => item.conversations || 0)
  )

  const totalActivity = activity.reduce(
    (sum, item) => sum + (item.conversations || 0),
    0
  )

  return (
    <div className="chart-card">
      <div className="card-heading">
        <div>
          <h3>Conversation activity</h3>
          <p>New conversations over the last 7 days</p>
        </div>

        <button className="period-button" disabled>
          Last 7 days <span>⌄</span>
        </button>
      </div>

      <div className="chart-summary">
        <strong>{totalActivity.toLocaleString()}</strong>
        <span className="chart-comparison">
          Conversations created
        </span>
      </div>

      <div className="chart">
        <div className="chart-y-axis">
          <span>{maxCount}</span>
          <span>{Math.round(maxCount * 0.75)}</span>
          <span>{Math.round(maxCount * 0.5)}</span>
          <span>{Math.round(maxCount * 0.25)}</span>
          <span>0</span>
        </div>

        <div className="chart-main">
          <div className="chart-grid">
            {[1, 2, 3, 4, 5].map((line) => (
              <div key={line} />
            ))}
          </div>

          <div className="chart-bars">
            {activity.map((item) => {
              const count = item.conversations || 0

              const height = count === 0
                ? 0
                : Math.max(4, (count / maxCount) * 100)

              return (
                <div
                  key={item.date}
                  className="chart-bar"
                  title={`${item.date}: ${count} conversations`}
                  style={{ height: `${height}%` }}
                />
              )
            })}
          </div>

          <div className="chart-x-axis">
            {activity.map((item, index) => (
              <span key={item.date}>
                {index % labelInterval === 0
                  ? new Date(`${item.date}T00:00:00`).toLocaleDateString(
                      'en-US',
                      { month: 'short', day: 'numeric' }
                    )
                  : ''}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

function RecentConversations({
  conversations,
  loading,
  error,
  onRetry,
  onSelect,
  onDelete,
  onRename,
  deletingConversationId,
  search,
  onSearchChange,
  total,
  currentPage,
  totalPages,
  onPageChange,
}) {
  const [editingConversationId, setEditingConversationId] = useState(null)
  const [editTitle, setEditTitle] = useState('')
  const [savingRename, setSavingRename] = useState(false)
  const [renameError, setRenameError] = useState('')

  const firstItem = total === 0 ? 0 : (currentPage * PAGE_SIZE) + 1
  const lastItem = Math.min((currentPage + 1) * PAGE_SIZE, total)

  function startRename(conversation) {
    setEditingConversationId(conversation.id)
    setEditTitle(getConversationTitle(conversation))
    setRenameError('')
  }

  function cancelRename() {
    setEditingConversationId(null)
    setEditTitle('')
    setRenameError('')
  }

  async function saveRename(conversationId) {
    const title = editTitle.trim()

    if (!title) {
      setRenameError('Conversation title cannot be empty.')
      return
    }

    if (title.length > 60) {
      setRenameError('Title cannot exceed 60 characters.')
      return
    }

    setSavingRename(true)
    setRenameError('')

    try {
      await onRename(conversationId, title)
      cancelRename()
    } catch (err) {
      setRenameError(err.message || 'Failed to rename conversation.')
    } finally {
      setSavingRename(false)
    }
  }

  return (
    <div className="conversations-card" id="conversations">
      <div className="card-heading" style={{ flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h3>Recent conversations</h3>
          <p>Your latest conversations from the database</p>
        </div>

        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '14px',
          flexWrap: 'wrap',
        }}>
          <span className="view-all">{total} found</span>

          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '9px',
            background: '#f8f8fc',
            border: '1px solid #e9e9f1',
            borderRadius: '9px',
            padding: '0 12px',
            minWidth: '230px',
          }}>
            <Icon name="search" size={17} />

            <input
              type="search"
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder="Search conversations..."
              aria-label="Search conversations"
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
                onClick={() => onSearchChange('')}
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
      </div>

      {renameError && (
        <div
          role="alert"
          style={{
            margin: '0 20px 15px',
            padding: '10px 13px',
            borderRadius: '8px',
            background: '#fff5f5',
            color: '#c34f5d',
            fontSize: '12px',
          }}
        >
          {renameError}
        </div>
      )}

      {loading && (
        <div style={{
          padding: '35px 10px',
          textAlign: 'center',
          color: '#85879a',
          fontSize: '12px',
        }}>
          Loading conversations...
        </div>
      )}

      {!loading && error && (
        <div style={{ padding: '30px 10px', textAlign: 'center' }}>
          <p style={{
            color: '#d45b6b',
            fontSize: '12px',
            marginBottom: '14px',
          }}>
            {error}
          </p>

          <button className="new-conversation" onClick={onRetry}>
            Try again
          </button>
        </div>
      )}

      {!loading && !error && conversations.length === 0 && (
        <div style={{
          padding: '35px 10px',
          textAlign: 'center',
          color: '#85879a',
          fontSize: '12px',
        }}>
          {search.trim()
            ? `No conversations found for "${search}".`
            : 'No conversations yet. Start a conversation through the AI Assistant.'}
        </div>
      )}

      {!loading && !error && conversations.length > 0 && (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>CONVERSATION</th>
                <th>ID</th>
                <th>MESSAGES</th>
                <th>CREATED</th>
                <th>LAST UPDATED</th>
                <th>ACTIONS</th>
              </tr>
            </thead>

            <tbody>
              {conversations.map((conversation) => {
                const isDeleting =
                  deletingConversationId === conversation.id

                const isEditing =
                  editingConversationId === conversation.id

                return (
                  <tr
                    key={conversation.id}
                    onClick={() => {
                      if (!isEditing) onSelect(conversation.id)
                    }}
                    onKeyDown={(event) => {
                      if (
                        !isEditing &&
                        (event.key === 'Enter' || event.key === ' ')
                      ) {
                        event.preventDefault()
                        onSelect(conversation.id)
                      }
                    }}
                    tabIndex={0}
                    aria-label={`Open conversation ${conversation.id}`}
                    style={{
                      cursor: isEditing ? 'default' : 'pointer',
                    }}
                  >
                    <td>
                      <div className="customer-cell">
                        <div className="customer-avatar purple">
                          PS
                        </div>

                        <div style={{
                          minWidth: 0,
                          flex: 1,
                        }}>
                          {isEditing ? (
                            <input
                              type="text"
                              value={editTitle}
                              maxLength={60}
                              autoFocus
                              disabled={savingRename}
                              onClick={(event) => event.stopPropagation()}
                              onChange={(event) => {
                                setEditTitle(event.target.value)
                                setRenameError('')
                              }}
                              onKeyDown={(event) => {
                                if (event.key === 'Enter') {
                                  event.preventDefault()
                                  event.stopPropagation()
                                  saveRename(conversation.id)
                                }

                                if (event.key === 'Escape') {
                                  event.stopPropagation()
                                  cancelRename()
                                }
                              }}
                              aria-label="New conversation title"
                              style={{
                                width: '100%',
                                maxWidth: '260px',
                                boxSizing: 'border-box',
                                padding: '8px 9px',
                                border: '1px solid #c9c3fa',
                                borderRadius: '7px',
                                outline: 'none',
                                fontSize: '12px',
                                color: '#292940',
                              }}
                            />
                          ) : (
                            <strong title={getConversationTitle(conversation)}>
                              {getConversationTitle(conversation)}
                            </strong>
                          )}

                          <span>
                            {isEditing
                              ? `${editTitle.length}/60 characters`
                              : 'Click to view conversation'}
                          </span>
                        </div>
                      </div>
                    </td>

                    <td>
                      <div className="subject-cell">
                        <strong title={conversation.id}>
                          {conversation.id.slice(0, 12)}...
                        </strong>
                        <span>Conversation ID</span>
                      </div>
                    </td>

                    <td>
                      <span className="status open">
                        <span className="status-dot" />
                        {conversation.total_messages}
                      </span>
                    </td>

                    <td className="time-cell">
                      {formatDate(conversation.created_at)}
                    </td>

                    <td className="time-cell">
                      {formatDate(conversation.updated_at)}
                    </td>

                    <td>
                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '7px',
                        flexWrap: 'wrap',
                      }}>
                        {isEditing ? (
                          <>
                            <button
                              type="button"
                              disabled={savingRename}
                              onClick={(event) => {
                                event.stopPropagation()
                                saveRename(conversation.id)
                              }}
                              style={{
                                border: '1px solid #d5d0fa',
                                background: '#f2f0ff',
                                color: '#6d5ce8',
                                borderRadius: '7px',
                                padding: '7px 10px',
                                fontSize: '11px',
                                fontWeight: 600,
                                cursor: savingRename ? 'not-allowed' : 'pointer',
                                opacity: savingRename ? 0.6 : 1,
                              }}
                            >
                              {savingRename ? 'Saving...' : 'Save'}
                            </button>

                            <button
                              type="button"
                              disabled={savingRename}
                              onClick={(event) => {
                                event.stopPropagation()
                                cancelRename()
                              }}
                              style={{
                                border: '1px solid #e9e9f1',
                                background: '#fff',
                                color: '#656579',
                                borderRadius: '7px',
                                padding: '7px 10px',
                                fontSize: '11px',
                                fontWeight: 600,
                                cursor: savingRename ? 'not-allowed' : 'pointer',
                              }}
                            >
                              Cancel
                            </button>
                          </>
                        ) : (
                          <>
                            <button
                              type="button"
                              disabled={isDeleting || savingRename}
                              onClick={(event) => {
                                event.stopPropagation()
                                startRename(conversation)
                              }}
                              style={{
                                border: '1px solid #d5d0fa',
                                background: '#f7f5ff',
                                color: '#6d5ce8',
                                borderRadius: '7px',
                                padding: '7px 10px',
                                fontSize: '11px',
                                fontWeight: 600,
                                cursor: 'pointer',
                              }}
                              aria-label={`Rename conversation ${conversation.id}`}
                            >
                              Rename
                            </button>

                            <button
                              type="button"
                              disabled={isDeleting || savingRename}
                              onClick={(event) => {
                                event.stopPropagation()
                                onDelete(conversation.id)
                              }}
                              style={{
                                border: '1px solid #f0cbd0',
                                background: isDeleting ? '#f7f7fa' : '#fff5f5',
                                color: '#c34f5d',
                                borderRadius: '7px',
                                padding: '7px 11px',
                                fontSize: '11px',
                                fontWeight: 600,
                                cursor: isDeleting ? 'not-allowed' : 'pointer',
                                opacity: isDeleting ? 0.6 : 1,
                              }}
                              aria-label={`Delete conversation ${conversation.id}`}
                            >
                              {isDeleting ? 'Deleting...' : 'Delete'}
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {!loading && !error && total > 0 && (
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '14px',
          padding: '18px 20px',
          borderTop: '1px solid #eeeef4',
        }}>
          <span style={{
            fontSize: '12px',
            color: '#85879a',
          }}>
            Showing {firstItem}–{lastItem} of {total} conversations
          </span>

          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
          }}>
            <button
              type="button"
              onClick={() => onPageChange(currentPage - 1)}
              disabled={currentPage === 0}
              style={{
                padding: '8px 13px',
                border: '1px solid #e9e9f1',
                borderRadius: '7px',
                background: currentPage === 0 ? '#f7f7fa' : '#fff',
                color: currentPage === 0 ? '#b7b7c4' : '#45465c',
                cursor: currentPage === 0 ? 'not-allowed' : 'pointer',
                fontSize: '12px',
                fontWeight: 600,
              }}
            >
              ← Previous
            </button>

            <span style={{
              fontSize: '12px',
              color: '#45465c',
              whiteSpace: 'nowrap',
            }}>
              Page {currentPage + 1} of {totalPages}
            </span>

            <button
              type="button"
              onClick={() => onPageChange(currentPage + 1)}
              disabled={currentPage >= totalPages - 1}
              style={{
                padding: '8px 13px',
                border: '1px solid #e9e9f1',
                borderRadius: '7px',
                background: currentPage >= totalPages - 1 ? '#f7f7fa' : '#fff',
                color: currentPage >= totalPages - 1 ? '#b7b7c4' : '#45465c',
                cursor: currentPage >= totalPages - 1 ? 'not-allowed' : 'pointer',
                fontSize: '12px',
                fontWeight: 600,
              }}
            >
              Next →
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

function ConversationDetails({
  conversation,
  loading,
  error,
  onBack,
  onRetry,
  onContinue,
}) {
  if (loading) {
    return (
      <div
        className="conversations-card"
        style={{
          padding: '45px 20px',
          textAlign: 'center',
        }}
      >
        <p>Loading conversation...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div
        className="conversations-card"
        style={{ padding: '30px 20px' }}
      >
        <p style={{ color: '#d45b6b' }}>{error}</p>

        <button className="new-conversation" onClick={onRetry}>
          Try again
        </button>

        <button
          className="period-button"
          onClick={onBack}
          style={{ marginLeft: '10px' }}
        >
          Back to conversations
        </button>
      </div>
    )
  }

  if (!conversation) return null

  return (
    <section>
      <div style={{
        marginBottom: '20px',
        display: 'flex',
        gap: '10px',
        flexWrap: 'wrap',
      }}>
        <button
          className="period-button"
          onClick={onBack}
          style={{ cursor: 'pointer' }}
        >
          ← Back to conversations
        </button>

        <button
          className="new-conversation"
          onClick={() => onContinue(conversation.id)}
        >
          Continue in AI Assistant →
        </button>
      </div>

      <div
        className="conversations-card"
        style={{ padding: '24px' }}
      >
        <div className="card-heading">
          <div>
            <h3>{getConversationTitle(conversation)}</h3>

            <p style={{
              overflowWrap: 'anywhere',
              marginTop: '8px',
            }}>
              ID: {conversation.id}
            </p>
          </div>

          <span className="status open">
            <span className="status-dot" />
            {conversation.total_messages} messages
          </span>
        </div>

        <div style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: '24px',
          padding: '16px 0',
          borderBottom: '1px solid #eeeef4',
          color: '#85879a',
          fontSize: '12px',
        }}>
          <div>
            <strong style={{
              display: 'block',
              color: '#292940',
              marginBottom: '5px',
            }}>
              Created
            </strong>

            {formatDate(conversation.created_at)}
          </div>

          <div>
            <strong style={{
              display: 'block',
              color: '#292940',
              marginBottom: '5px',
            }}>
              Last updated
            </strong>

            {formatDate(conversation.updated_at)}
          </div>
        </div>

        <div style={{ paddingTop: '22px' }}>
          <h3 style={{
            fontSize: '15px',
            marginBottom: '18px',
          }}>
            Messages
          </h3>

          {(!conversation.messages || conversation.messages.length === 0) && (
            <p style={{
              color: '#85879a',
              fontSize: '13px',
            }}>
              This conversation has no messages.
            </p>
          )}

          <div style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '16px',
          }}>
            {(conversation.messages || []).map((message, index) => {
              const isUser = message.role === 'user'
              const isAssistant = message.role === 'assistant'

              const roleLabel = isUser
                ? 'Customer'
                : isAssistant
                  ? 'AI Assistant'
                  : message.role

              return (
                <div
                  key={`${message.role}-${index}`}
                  style={{
                    alignSelf: isUser ? 'flex-start' : 'stretch',
                    maxWidth: isUser ? '85%' : '100%',
                    padding: '15px 17px',
                    borderRadius: '12px',
                    background: isUser ? '#f0efff' : '#f7f8fc',
                    border: '1px solid #eeeef4',
                  }}
                >
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    marginBottom: '9px',
                  }}>
                    <strong style={{
                      fontSize: '12px',
                      color: isUser ? '#6d5ce8' : '#292940',
                    }}>
                      {roleLabel}
                    </strong>
                  </div>

                  <div style={{
                    fontSize: '13px',
                    lineHeight: '1.7',
                    color: '#45465c',
                    whiteSpace: 'pre-wrap',
                    overflowWrap: 'anywhere',
                  }}>
                    {message.content}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </section>
  )
}

function AnalyticsPage({
  dashboardStats,
  statsLoading,
  statsError,
  onRefresh,
  selectedPeriod,
  onPeriodChange,
}) {
    const formatNumber = (value) => {
    if (typeof value !== 'number') {
      return value ?? 0
    }

    return value.toLocaleString('en-US', {
      maximumFractionDigits: 2,
    })
  }

  const responseShare = Math.min(
    100,
    Math.max(0, Number(dashboardStats?.ai_response_share) || 0)
  )


  const metrics = [
    {
      label: 'Total AI Responses',
      value: dashboardStats?.total_ai_responses ?? 0,
      change: 'All time',
      note: 'Assistant messages',
      icon: 'message',
      color: 'purple',
    },
    {
      label: 'Total User Messages',
      value: dashboardStats?.total_user_messages ?? 0,
      change: 'All time',
      note: 'Messages from users',
      icon: 'users',
      color: 'blue',
    },
    {
      label: 'Average Messages',
      value: dashboardStats?.average_messages_per_conversation ?? 0,
      change: 'Average',
      note: 'Per conversation',
      icon: 'chart',
      color: 'green',
    },
    {
      label: 'AI Response Share',
      value: `${dashboardStats?.ai_response_share ?? 0}%`,
      change: 'Overall',
      note: 'AI share of messages',
      icon: 'activity',
      color: 'orange',
    },
  ]

  return (
    <>
      <section className="welcome-section">
        <div>
          <div className="welcome-date">WORKSPACE INSIGHTS</div>
          <h1>
            Analytics <span>✦</span>
          </h1>
          <p>
            Monitor conversations and AI activity across your workspace.
          </p>
        </div>

        <button className="new-conversation" onClick={() => onRefresh()}>
          <span>↻</span> Refresh data
        </button>
      </section>

      {statsError && (
        <div
          role="alert"
          style={{
            marginBottom: '16px',
            padding: '12px 16px',
            borderRadius: '8px',
            background: '#fff5f5',
            color: '#c34f5d',
            fontSize: '13px',
          }}
        >
          Statistics: {statsError}
          <button
            onClick={() => onRefresh()}
            style={{
              marginLeft: '12px',
              border: 'none',
              background: 'transparent',
              color: 'inherit',
              cursor: 'pointer',
              fontWeight: 600,
            }}
          >
            Retry
          </button>
        </div>
      )}

      <section className="stats-grid">
        {metrics.map((metric) => (
          <StatCard
            key={metric.label}
            stat={{
              ...metric,
              value: statsLoading
                ? '...'
                : formatNumber(metric.value),
            }}
          />
        ))}
      </section>

      <div
        style={{
          display: 'flex',
          justifyContent: 'flex-end',
          gap: '8px',
          marginBottom: '16px',
        }}
      >
        {[7, 30, 90].map((period) => (
          <button
            key={period}
            type="button"
            onClick={() => onPeriodChange(period)}
            disabled={statsLoading}
            style={{
              padding: '9px 17px',
              borderRadius: '9px',
              border: selectedPeriod === period
                ? '1px solid #7664e8'
                : '1px solid #e5e3dc',
              background: selectedPeriod === period
                ? '#7664e8'
                : '#ffffff',
              color: selectedPeriod === period ? '#ffffff' : '#55556b',
              cursor: statsLoading ? 'wait' : 'pointer',
              fontWeight: 600,
              opacity: statsLoading ? 0.7 : 1,
            }}
          >
            {period}D
          </button>
        ))}
      </div>

      <section className="overview-grid">
        <ActivityChart
          activity={dashboardStats?.activity || dashboardStats?.activity_last_7_days || []}
          selectedPeriod={selectedPeriod}
        />

        <div className="performance-card">
          <div className="card-heading">
            <div>
              <h3>AI performance</h3>
              <p>Conversation activity overview</p>
            </div>

            <div className="ai-status">
              <span />
              Live data
            </div>
          </div>

          <div className="performance-score">
                        <div
              className="score-circle"
              style={{
                background: `conic-gradient(
                  var(--accent-color) 0% ${responseShare}%,
                  #efeff0 ${responseShare}% 100%
                )`,
              }}
            >
              <div>
                <strong>
                  {statsLoading
                    ? '...'
                    : `${dashboardStats?.ai_response_share ?? 0}%`}
                </strong>
                <span>Response share</span>
              </div>
            </div>
          </div>

          <div className="performance-metrics">
            <div>
              <span className="metric-dot purple-dot" />
              <span>AI responses</span>
              <strong>
                {statsLoading
                  ? '...'
                  : formatNumber(dashboardStats?.total_ai_responses ?? 0)}
              </strong>
            </div>

            <div>
              <span className="metric-dot blue-dot" />
              <span>User messages</span>
              <strong>
                {statsLoading
                  ? '...'
                  : formatNumber(dashboardStats?.total_user_messages ?? 0)}
              </strong>
            </div>
          </div>

          <div className="performance-footer">
            <Icon name="check" size={16} />
            Based on stored conversation messages
          </div>
        </div>
      </section>

      <p
        style={{
          marginTop: '18px',
          color: '#85879a',
          fontSize: '12px',
          lineHeight: 1.6,
        }}
      >
        AI Response Share is the percentage of assistant messages among
        all user and assistant messages. It does not represent resolution
        rate or answer quality.
      </p>
    </>
  )
}

function App({ user }) {
  const [activePage, setActivePage] = useState('dashboard')

  useEffect(() => {
    const savedAccentColor =
      localStorage.getItem('pulse_accent_color') || '#6366f1'

    document.documentElement.style.setProperty(
      '--accent-color',
      savedAccentColor,
    )
  }, [])


  const [conversations, setConversations] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [dashboardStats, setDashboardStats] = useState(null)
  const [statsLoading, setStatsLoading] = useState(true)
  const [statsError, setStatsError] = useState('')
  const [selectedAnalyticsPeriod, setSelectedAnalyticsPeriod] = useState(7)

  const [search, setSearch] = useState('')
  const [dateFilter] = useState('all')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [currentPage, setCurrentPage] = useState(0)

  const [selectedConversation, setSelectedConversation] = useState(null)
  const [conversationLoading, setConversationLoading] = useState(false)
  const [conversationError, setConversationError] = useState('')

  const [assistantConversationId, setAssistantConversationId] = useState(null)

  const [deletingConversationId, setDeletingConversationId] = useState(null)
  const [deletionError, setDeletionError] = useState('')

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  const loadDashboardStats = useCallback(async (periodDays = selectedAnalyticsPeriod) => {
    setStatsLoading(true)
    setStatsError('')

    try {
      const data = await getDashboardStats(periodDays)
      setDashboardStats(data)
    } catch (err) {
      setStatsError(err.message || 'Failed to load dashboard statistics.')
    } finally {
      setStatsLoading(false)
    }
  }, [selectedAnalyticsPeriod])

  useEffect(() => {
    const timeout = setTimeout(() => {
      loadDashboardStats()
    }, 0)

    return () => clearTimeout(timeout)
  }, [loadDashboardStats])

  useEffect(() => {
    const timeout = setTimeout(() => {
      setDebouncedSearch(search.trim())
      setCurrentPage(0)
    }, 350)

    return () => clearTimeout(timeout)
  }, [search])

  useEffect(() => {
    let isActive = true

    async function fetchConversations() {
      setLoading(true)
      setError('')

      try {
        const offset = currentPage * PAGE_SIZE

        const data = await getConversations(
          PAGE_SIZE,
          offset,
          debouncedSearch,
          dateFilter
        )

        if (isActive) {
          setConversations(data.conversations || [])
          setTotal(data.total || 0)
        }
      } catch (err) {
        if (isActive) {
          setError(err.message || 'Failed to load conversations.')
        }
      } finally {
        if (isActive) {
          setLoading(false)
        }
      }
    }

    fetchConversations()

    return () => {
      isActive = false
    }
  }, [debouncedSearch, currentPage, dateFilter])

  async function loadConversations() {
    setLoading(true)
    setError('')

    try {
      const offset = currentPage * PAGE_SIZE

      const data = await getConversations(
        PAGE_SIZE,
        offset,
        debouncedSearch,
        dateFilter
      )

      setConversations(data.conversations || [])
      setTotal(data.total || 0)

      await loadDashboardStats()
    } catch (err) {
      setError(err.message || 'Failed to load conversations.')
    } finally {
      setLoading(false)
    }
  }

  async function handleRenameConversation(conversationId, title) {
    const result = await renameConversation(conversationId, title)

    setConversations((current) =>
      current.map((conversation) =>
        conversation.id === conversationId
          ? { ...conversation, title: result.title }
          : conversation
      )
    )

    if (selectedConversation?.id === conversationId) {
      setSelectedConversation((current) =>
        current
          ? { ...current, title: result.title }
          : current
      )
    }

    return result
  }

  async function handleDeleteConversation(conversationId) {
    const confirmed = window.confirm(
      'Are you sure you want to delete this conversation? This action cannot be undone.'
    )

    if (!confirmed) return

    setDeletingConversationId(conversationId)
    setDeletionError('')

    try {
      await deleteConversation(conversationId)

      const updatedTotal = Math.max(0, total - 1)

      const updatedTotalPages = Math.max(
        1,
        Math.ceil(updatedTotal / PAGE_SIZE)
      )

      setTotal(updatedTotal)

      if (selectedConversation?.id === conversationId) {
        closeConversation()
      }

      await loadDashboardStats()

      if (currentPage >= updatedTotalPages) {
        setCurrentPage(updatedTotalPages - 1)
      } else {
        await loadConversations()
      }
    } catch (err) {
      setDeletionError(err.message || 'Failed to delete conversation.')
    } finally {
      setDeletingConversationId(null)
    }
  }

  async function openConversation(conversationId) {
    setSelectedConversation(null)
    setConversationLoading(true)
    setConversationError('')

    try {
      const data = await getConversation(conversationId)
      setSelectedConversation(data)
    } catch (err) {
      setConversationError(err.message || 'Failed to load conversation.')
    } finally {
      setConversationLoading(false)
    }
  }

  function closeConversation() {
    setSelectedConversation(null)
    setConversationError('')
    setConversationLoading(false)
  }

  function continueConversation(conversationId) {
    setAssistantConversationId(conversationId)
    setSelectedConversation(null)
    setConversationError('')
    setActivePage('ai-assistant')
  }

  function clearAssistantConversation() {
    setAssistantConversationId(null)
  }

  function changePage(newPage) {
    if (newPage < 0 || newPage >= totalPages) return
    setCurrentPage(newPage)
  }

  const stats = [
    {
      label: 'Total conversations',
      value: statsLoading
        ? '...'
        : (dashboardStats?.total_conversations ?? 0).toLocaleString(),
      change: 'Live',
      note: 'All conversations',
      icon: 'chat',
      color: 'purple',
    },
    {
      label: 'Total messages',
      value: statsLoading
        ? '...'
        : (dashboardStats?.total_messages ?? 0).toLocaleString(),
      change: 'Live',
      note: 'Across all conversations',
      icon: 'inbox',
      color: 'blue',
    },
    {
      label: 'Conversations today',
      value: statsLoading
        ? '...'
        : (dashboardStats?.conversations_today ?? 0).toLocaleString(),
      change: 'Today',
      note: 'Created today',
      icon: 'check',
      color: 'green',
    },
    {
      label: 'Active conversations',
      value: statsLoading
        ? '...'
        : (dashboardStats?.active_conversations ?? 0).toLocaleString(),
      change: 'Last 24h',
      note: 'Recently updated',
      icon: 'clock',
      color: 'orange',
    },
  ]

  const currentDate = new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).toUpperCase()

  return (
    <div className="app-layout">
      <Sidebar
  total={dashboardStats?.total_conversations ?? total}
  activePage={activePage}
  user={user}
  onNavigate={(page) => {
          if (page === 'ai-assistant' && assistantConversationId === null) {
            setAssistantConversationId(null)
          }

          if (page !== 'conversations') {
            closeConversation()
          }

          setActivePage(page)
        }}
      />

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-divider">/</span>

            <strong>
              {activePage === 'approval-queue'
                ? 'Approval Queue'
                : activePage === 'inbox'
                  ? 'Gmail Inbox'
                  : activePage === 'customers'
                    ? 'Customers'
                    : activePage === 'analytics'
                      ? 'Analytics'
                      : activePage === 'ai-assistant'
                      ? 'AI Assistant'
                      : selectedConversation
                        ? getConversationTitle(selectedConversation)
                        : activePage === 'conversations'
                          ? 'Conversations'
                          : 'Dashboard'}
            </strong>
          </div>

          <div className="topbar-actions">
            <div className="topbar-avatar">E</div>
          </div>
        </header>

        <div className={`dashboard-content page-${activePage}`} id="dashboard">

          {activePage === 'approval-queue' ? (
            <ApprovalQueue />

          ) : activePage === 'inbox' ? (
            <GmailInbox />

          ) : activePage === 'customers' ? (
            <Customers />

          ) : activePage === 'analytics' ? (
            <AnalyticsPage
              dashboardStats={dashboardStats}
              statsLoading={statsLoading}
              statsError={statsError}
              onRefresh={loadDashboardStats}
              selectedPeriod={selectedAnalyticsPeriod}
              onPeriodChange={(period) => {
                setSelectedAnalyticsPeriod(period)
                loadDashboardStats(period)
              }}
            />
          
          ) : activePage === 'settings' ? (

          <Settings user={user} />

          ) : activePage === 'ai-assistant' ? (

            <ChatAssistant
              key={assistantConversationId || 'new-conversation'}
              initialConversationId={assistantConversationId}
              onClearConversation={clearAssistantConversation}
              onConversationUpdated={loadConversations}
            />

          ) : activePage === 'conversations' &&
            (selectedConversation || conversationLoading || conversationError) ? (

            <ConversationDetails
              conversation={selectedConversation}
              loading={conversationLoading}
              error={conversationError}
              onBack={closeConversation}
              onContinue={continueConversation}
              onRetry={() => {
                const conversationId = selectedConversation?.id

                if (conversationId) {
                  openConversation(conversationId)
                }
              }}
            />

                    ) : activePage === 'conversations' ? (
            <>
              <section className="welcome-section">
                <div>
                  <div className="welcome-date">WORKSPACE</div>
                  <h1>
                    Conversations <span>✦</span>
                  </h1>
                  <p>
                    Browse and manage all customer conversations.
                  </p>
                </div>

                <button
                  className="new-conversation"
                  onClick={loadConversations}
                >
                  <span>↻</span> Refresh data
                </button>
              </section>

              {deletionError && (
                <div
                  role="alert"
                  style={{
                    marginBottom: '16px',
                    padding: '12px 16px',
                    borderRadius: '8px',
                    background: '#fff5f5',
                    color: '#c34f5d',
                    fontSize: '13px',
                  }}
                >
                  {deletionError}
                  <button
                    onClick={() => setDeletionError('')}
                    style={{
                      marginLeft: '12px',
                      border: 'none',
                      background: 'transparent',
                      color: 'inherit',
                      cursor: 'pointer',
                    }}
                  >
                    Dismiss
                  </button>
                </div>
              )}

              <section className="recent-section">
                <RecentConversations
                  conversations={conversations}
                  loading={loading}
                  error={error}
                  onRetry={loadConversations}
                  onSelect={openConversation}
                  onDelete={handleDeleteConversation}
                  onRename={handleRenameConversation}
                  deletingConversationId={deletingConversationId}
                  search={search}
                  onSearchChange={setSearch}
                  total={total}
                  currentPage={currentPage}
                  totalPages={totalPages}
                  onPageChange={changePage}
                />
              </section>

              <footer className="dashboard-footer">
                <span>© 2026 Pulse Support</span>
                <span>Built for better customer experiences.</span>
              </footer>
            </>
          ) : (

            <>
              <section className="welcome-section">
                <div>
                  <div className="welcome-date">{currentDate}</div>

                  <h1>
                    Good evening, Admin <span>✦</span>
                  </h1>

                  <p>
                    Here's what's happening with your support team today.
                  </p>
                </div>

                <button
                  className="new-conversation"
                  onClick={() => {
                    loadConversations()
                    loadDashboardStats()
                  }}
                >
                  <span>↻</span> Refresh data
                </button>
              </section>

              {deletionError && (
                <div
                  role="alert"
                  style={{
                    marginBottom: '16px',
                    padding: '12px 16px',
                    borderRadius: '8px',
                    background: '#fff5f5',
                    color: '#c34f5d',
                    fontSize: '13px',
                  }}
                >
                  {deletionError}

                  <button
                    onClick={() => setDeletionError('')}
                    style={{
                      marginLeft: '12px',
                      border: 'none',
                      background: 'transparent',
                      color: 'inherit',
                      cursor: 'pointer',
                    }}
                  >
                    Dismiss
                  </button>
                </div>
              )}

              {statsError && (
                <div
                  role="alert"
                  style={{
                    marginBottom: '16px',
                    padding: '12px 16px',
                    borderRadius: '8px',
                    background: '#fff5f5',
                    color: '#c34f5d',
                    fontSize: '13px',
                  }}
                >
                  Statistics: {statsError}

                  <button
                    onClick={loadDashboardStats}
                    style={{
                      marginLeft: '12px',
                      border: 'none',
                      background: 'transparent',
                      color: 'inherit',
                      cursor: 'pointer',
                      fontWeight: 600,
                    }}
                  >
                    Retry
                  </button>
                </div>
              )}

              <section className="stats-grid">
                {stats.map((stat) => (
                  <StatCard key={stat.label} stat={stat} />
                ))}
              </section>

              <section className="overview-grid">
                <ActivityChart
                  activity={dashboardStats?.activity_last_7_days || []}
                />

                <div className="performance-card">
                  <div className="card-heading">
                    <div>
                      <h3>AI performance</h3>
                      <p>Conversation activity overview</p>
                    </div>

                    <div className="ai-status">
                      <span />
                      Live data
                    </div>
                  </div>

                  <div className="performance-score">
                    <div
                      className="score-circle"
                      style={{
                        background: `conic-gradient(
                          #7663e3 0% ${Math.min(
                            100,
                            Math.max(0, Number(dashboardStats?.ai_response_share) || 0)
                          )}%,
                          #efeff0 ${Math.min(
                            100,
                            Math.max(0, Number(dashboardStats?.ai_response_share) || 0)
                          )}% 100%
                        )`,
                      }}
                    >
                      <div>
                        <strong>
                          {statsLoading
                            ? '...'
                            : `${dashboardStats?.ai_response_share ?? 0}%`}
                        </strong>
                        <span>Response share</span>
                      </div>
                    </div>
                  </div>

                  <div className="performance-metrics">
                    <div>
                      <span className="metric-dot purple-dot" />
                      <span>AI responses</span>
                      <strong>
                        {statsLoading
                          ? '...'
                          : (dashboardStats?.total_ai_responses ?? 0).toLocaleString('en-US')}
                      </strong>
                    </div>

                    <div>
                      <span className="metric-dot blue-dot" />
                      <span>User messages</span>
                      <strong>
                        {statsLoading
                          ? '...'
                          : (dashboardStats?.total_user_messages ?? 0).toLocaleString('en-US')}
                      </strong>
                    </div>
                  </div>

                  <div className="performance-footer">
                    <Icon name="check" size={16} />
                    Based on stored conversation messages
                  </div>
                </div>
              </section>

              <section className="recent-section">
                <RecentConversations
                  conversations={conversations}
                  loading={loading}
                  error={error}
                  onRetry={loadConversations}
                  onSelect={openConversation}
                  onDelete={handleDeleteConversation}
                  onRename={handleRenameConversation}
                  deletingConversationId={deletingConversationId}
                  search={search}
                  onSearchChange={setSearch}
                  total={total}
                  currentPage={currentPage}
                  totalPages={totalPages}
                  onPageChange={changePage}
                />
              </section>

              <footer className="dashboard-footer">
                <span>© 2026 Pulse Support</span>
                <span>Built for better customer experiences.</span>
              </footer>
            </>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
