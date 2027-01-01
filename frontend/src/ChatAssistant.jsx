import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  getConversation,
  sendMessageStream,
  regenerateMessage,
  analyzeDocument,
} from './api.js'

function MarkdownCode({ className, children }) {
  const [copied, setCopied] = useState(false)
  const isBlock = Boolean(className) || String(children).includes('\n')

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(String(children).replace(/\n$/, ''))
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  if (!isBlock) {
    return (
      <code
        style={{
          background: '#ececf5',
          color: '#5543d1',
          padding: '2px 5px',
          borderRadius: '4px',
          fontSize: '0.92em',
        }}
      >
        {children}
      </code>
    )
  }

  return (
    <div
      style={{
        margin: '12px 0',
        border: '1px solid #e4e4ee',
        borderRadius: '9px',
        overflow: 'hidden',
        background: '#202033',
        maxWidth: '100%',
      }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '7px 12px',
          background: '#292940',
          color: '#c7c7d8',
          fontSize: '11px',
        }}
      >
        <span>{className?.replace('language-', '') || 'Code'}</span>

        <button
          type="button"
          onClick={copyCode}
          style={{
            border: '1px solid #55556d',
            borderRadius: '5px',
            padding: '4px 9px',
            background: 'transparent',
            color: '#fff',
            cursor: 'pointer',
            fontSize: '11px',
          }}
        >
          {copied ? 'Copied!' : 'Copy'}
        </button>
      </div>

      <pre
        style={{
          margin: 0,
          padding: '14px',
          overflowX: 'auto',
          color: '#ededf5',
          fontSize: '12px',
          lineHeight: '1.6',
        }}
      >
        <code className={className}>{children}</code>
      </pre>
    </div>
  )
}

export default function ChatAssistant({
  onConversationUpdated,
  initialConversationId = null,
  onClearConversation,
}) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [editingMessageId, setEditingMessageId] = useState(null)
  const [editInput, setEditInput] = useState('')
  const [streamingMessageId, setStreamingMessageId] = useState(null)
  const [selectedDocument, setSelectedDocument] = useState(null)
  const documentInputRef = useRef(null)

  const messagesContainerRef = useRef(null)
  const inputRef = useRef(null)
  const editInputRef = useRef(null)

  const activeControllerRef = useRef(null)
  const activeRequestRef = useRef(false)

  useEffect(() => {
    let cancelled = false

    async function loadConversation() {
      if (!initialConversationId) {
        setMessages([])
        setConversationId(null)
        setError('')
        setLoading(false)
        setEditingMessageId(null)
        setEditInput('')
        setStreamingMessageId(null)
        return
      }

      setLoading(true)
      setError('')
      setMessages([])
      setEditingMessageId(null)
      setEditInput('')

      try {
        const conversation = await getConversation(initialConversationId)

        if (cancelled) return

        setConversationId(conversation.id)
        setMessages(conversation.messages || [])
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Failed to load conversation.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadConversation()

    return () => {
      cancelled = true
    }
  }, [initialConversationId])

  // Abort an active request when the component unmounts.
  useEffect(() => {
    return () => {
      activeControllerRef.current?.abort()
    }
  }, [])

  // Scroll only the messages container.
  useEffect(() => {
    const container = messagesContainerRef.current

    if (!container) return

    container.scrollTo({
      top: container.scrollHeight,
      behavior: 'smooth',
    })
  }, [messages, loading])

  async function refreshConversation(id) {
    const conversation = await getConversation(id)

    setConversationId(conversation.id)
    setMessages(conversation.messages || [])

    return conversation
  }

  function stopGeneration() {
    if (!activeControllerRef.current) return

    activeControllerRef.current.abort()
    activeControllerRef.current = null
  }

  async function handleSend(event) {
    event.preventDefault()

    const message = input.trim()

    if (
      !message ||
      activeRequestRef.current ||
      loading ||
      editingMessageId !== null
    ) {
      return
    }

    const temporaryUserId = `temporary-user-${Date.now()}`
    const temporaryAssistantId = `temporary-assistant-${Date.now()}`

    const controller = new AbortController()

    activeControllerRef.current = controller
    activeRequestRef.current = true

    setInput('')
    setError('')
    setLoading(true)
    setStreamingMessageId(temporaryAssistantId)

    setMessages((previous) => [
      ...previous,
      {
        id: temporaryUserId,
        role: 'user',
        content: message,
      },
      {
        id: temporaryAssistantId,
        role: 'assistant',
        content: '',
      },
    ])

    try {
      const response = await sendMessageStream(
        message,
        conversationId,
        (chunk) => {
          if (controller.signal.aborted) return

          setMessages((previous) =>
            previous.map((item) =>
              item.id === temporaryAssistantId
                ? {
                    ...item,
                    content: item.content + chunk,
                  }
                : item
            )
          )
        },
        controller.signal
      )

      if (controller.signal.aborted) return

      await refreshConversation(response.conversation_id)

      if (onConversationUpdated) {
        await onConversationUpdated()
      }
    } catch (err) {
      const wasAborted =
        controller.signal.aborted ||
        err.name === 'AbortError'

      setMessages((previous) =>
        previous.filter(
          (item) =>
            item.id !== temporaryUserId &&
            item.id !== temporaryAssistantId
        )
      )

      setInput(message)

      if (wasAborted) {
        setError('Generation stopped. You can send your message again.')
      } else {
        setError(err.message || 'Failed to get AI response.')
      }
    } finally {
      if (activeControllerRef.current === controller) {
        activeControllerRef.current = null
      }

      activeRequestRef.current = false
      setLoading(false)
      setStreamingMessageId(null)

      inputRef.current?.focus({ preventScroll: true })
    }
  }


  async function handleDocumentAnalyze(event) {
    event.preventDefault()

    const question = input.trim()

    if (!selectedDocument) {
      setError('Please select a document first.')
      return
    }

    if (!question) {
      setError('Please enter a question about the document.')
      inputRef.current?.focus()
      return
    }

    if (activeRequestRef.current || loading) {
      return
    }

    activeRequestRef.current = true
    setLoading(true)
    setError('')

    const documentName = selectedDocument.name
    const fileToAnalyze = selectedDocument

    setMessages((previous) => [
      ...previous,
      {
        id: `document-user-${Date.now()}`,
        role: 'user',
        content: `Document: ${documentName}\n\nQuestion: ${question}`,
      },
    ])

    setInput('')

    try {
      const result = await analyzeDocument(fileToAnalyze, question)

      const answer =
        result.answer ||
        result.analysis ||
        result.summary ||
        'The document was processed, but no answer was returned.'

      setMessages((previous) => [
        ...previous,
        {
          id: `document-assistant-${Date.now()}`,
          role: 'assistant',
          content: answer,
        },
      ])


      if (onConversationUpdated) {
        await onConversationUpdated()
      }
    } catch (err) {
      setError(err.message || 'Document analysis failed.')
      setInput(question)
    } finally {
      activeRequestRef.current = false
      setLoading(false)
      inputRef.current?.focus({ preventScroll: true })
    }
  }

  function handleDocumentSelection(event) {
    const file = event.target.files?.[0]

    if (!file) return

    const allowedExtensions = ['.pdf', '.txt', '.docx']
    const fileName = file.name.toLowerCase()
    const isAllowed = allowedExtensions.some((extension) =>
      fileName.endsWith(extension)
    )

    if (!isAllowed) {
      setError('Only PDF, TXT, and DOCX files are supported.')
      event.target.value = ''
      setSelectedDocument(null)
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      setError('The document must be 10 MB or smaller.')
      event.target.value = ''
      setSelectedDocument(null)
      return
    }

    setError('')
    setSelectedDocument(file)
  }

  function startEditing(message) {
    if (loading || !Number.isInteger(message.id)) return

    setEditingMessageId(message.id)
    setEditInput(message.content)
    setError('')

    requestAnimationFrame(() => {
      editInputRef.current?.focus({ preventScroll: true })
    })
  }

  function cancelEditing() {
    setEditingMessageId(null)
    setEditInput('')
    setError('')
  }

  async function handleRegenerate(event) {
    event.preventDefault()

    const newMessage = editInput.trim()

    if (
      !newMessage ||
      activeRequestRef.current ||
      loading ||
      editingMessageId === null ||
      !conversationId
    ) {
      return
    }

    activeRequestRef.current = true
    setLoading(true)
    setError('')

    try {
      await regenerateMessage(
        conversationId,
        editingMessageId,
        newMessage
      )

      await refreshConversation(conversationId)

      setEditingMessageId(null)
      setEditInput('')

      if (onConversationUpdated) {
        await onConversationUpdated()
      }
    } catch (err) {
      setError(err.message || 'Failed to regenerate AI response.')
    } finally {
      activeRequestRef.current = false
      setLoading(false)
    }
  }

  function startNewConversation() {
    if (activeRequestRef.current || loading) return

    setMessages([])
    setConversationId(null)
    setInput('')
    setError('')
    setEditingMessageId(null)
    setEditInput('')
    setStreamingMessageId(null)

    if (onClearConversation) {
      onClearConversation()
    }

    inputRef.current?.focus({ preventScroll: true })
  }

  return (
    <section style={{ maxWidth: '1000px', margin: '0 auto' }}>
      <style>
        {`
          @keyframes pulseMessageAppear {
            from {
              opacity: 0;
              transform: translateY(9px);
            }
            to {
              opacity: 1;
              transform: translateY(0);
            }
          }

          @keyframes pulseTyping {
            0%, 60%, 100% {
              transform: translateY(0);
              opacity: 0.45;
            }
            30% {
              transform: translateY(-5px);
              opacity: 1;
            }
          }

          @keyframes pulseStreamingCursor {
            0%, 50% {
              opacity: 1;
            }
            51%, 100% {
              opacity: 0;
            }
          }

          .pulse-message {
            animation: pulseMessageAppear 0.25s ease-out;
          }

          .pulse-markdown > :first-child {
            margin-top: 0;
          }

          .pulse-markdown > :last-child {
            margin-bottom: 0;
          }

          .pulse-markdown p {
            margin: 0 0 10px;
          }

          .pulse-markdown ul,
          .pulse-markdown ol {
            padding-left: 22px;
            margin: 8px 0 12px;
          }

          .pulse-markdown li {
            margin: 4px 0;
          }

          .pulse-markdown h1,
          .pulse-markdown h2,
          .pulse-markdown h3,
          .pulse-markdown h4 {
            color: #292940;
            line-height: 1.35;
            margin: 16px 0 8px;
          }

          .pulse-markdown table {
            border-collapse: collapse;
            display: block;
            max-width: 100%;
            overflow-x: auto;
            margin: 12px 0;
            font-size: 12px;
          }

          .pulse-markdown th,
          .pulse-markdown td {
            border: 1px solid #e3e4ee;
            padding: 8px 10px;
            text-align: left;
          }

          .pulse-markdown th {
            background: #f0efff;
            color: #5543d1;
          }

          .pulse-markdown blockquote {
            border-left: 3px solid #8b7ce9;
            margin: 12px 0;
            padding: 4px 0 4px 12px;
            color: #66677a;
          }

          .pulse-typing-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #8b7ce9;
            animation: pulseTyping 1.2s infinite ease-in-out;
          }

          .pulse-typing-dot:nth-child(2) {
            animation-delay: 0.15s;
          }

          .pulse-typing-dot:nth-child(3) {
            animation-delay: 0.3s;
          }

          .pulse-streaming-cursor {
            display: inline-block;
            width: 2px;
            height: 15px;
            margin-left: 3px;
            vertical-align: middle;
            background: #8b7ce9;
            animation: pulseStreamingCursor 0.8s infinite;
          }

          .pulse-chat-input:focus,
          .pulse-edit-input:focus {
            border-color: #8b7ce9 !important;
            box-shadow: 0 0 0 3px rgba(109, 92, 232, 0.09);
          }

          .pulse-edit-button {
            border: none;
            background: transparent;
            color: #8b7ce9;
            font-size: 11px;
            cursor: pointer;
            padding: 4px 0;
          }

          .pulse-edit-button:hover {
            color: #5543d1;
            text-decoration: underline;
          }

          .pulse-action-button {
            border: none;
            border-radius: 7px;
            padding: 8px 13px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
          }

          .pulse-action-button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
          }

          .pulse-stop-button {
            border: 1px solid #f0cbd0;
            background: #fff0f1;
            color: #d45b6b;
            border-radius: 8px;
            padding: 9px 14px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
          }

          .pulse-stop-button:hover {
            background: #ffe1e4;
          }

          @media (prefers-reduced-motion: reduce) {
            .pulse-message,
            .pulse-typing-dot,
            .pulse-streaming-cursor {
              animation: none !important;
            }
          }
        `}
      </style>

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '15px',
          marginBottom: '24px',
          flexWrap: 'wrap',
        }}
      >
        <div>
          <div className="welcome-date">PULSE SUPPORT AI</div>

          <h1 style={{ fontSize: '26px', marginTop: '8px' }}>
            AI Assistant
          </h1>

          <p style={{ color: '#85879a', fontSize: '13px', marginTop: '7px' }}>
            Chat with your AI-powered support assistant.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
          {loading && streamingMessageId && (
            <button
              type="button"
              className="pulse-stop-button"
              onClick={stopGeneration}
            >
              ■ Stop generation
            </button>
          )}

          <button
            className="new-conversation"
            onClick={startNewConversation}
            disabled={loading}
          >
            + New conversation
          </button>
        </div>
      </div>

      <div
        style={{
          background: '#fff',
          border: '1px solid #eeeef4',
          borderRadius: '14px',
          minHeight: '480px',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            padding: '18px 22px',
            borderBottom: '1px solid #eeeef4',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
          }}
        >
          <div
            style={{
              width: '38px',
              height: '38px',
              borderRadius: '12px',
              background: '#f0efff',
              color: '#6d5ce8',
              display: 'grid',
              placeItems: 'center',
              fontSize: '20px',
            }}
          >
            ✦
          </div>

          <div>
            <strong style={{ fontSize: '13px', color: '#292940' }}>
              Pulse AI
            </strong>

            <div style={{ fontSize: '11px', color: '#85879a', marginTop: '3px' }}>
              Powered by Gemini
            </div>
          </div>

          <div
            style={{
              marginLeft: 'auto',
              display: 'flex',
              alignItems: 'center',
              gap: '7px',
              fontSize: '11px',
              color: loading ? '#c28a42' : '#269b72',
            }}
          >
            <span>●</span>
            {loading
              ? streamingMessageId
                ? 'Streaming response'
                : 'Generating response'
              : 'Connected'}
          </div>
        </div>

        <div
          ref={messagesContainerRef}
          style={{
            flex: 1,
            padding: '24px',
            display: 'flex',
            flexDirection: 'column',
            gap: '18px',
            minHeight: '350px',
            maxHeight: '600px',
            overflowY: 'auto',
            overscrollBehavior: 'contain',
            scrollBehavior: 'smooth',
          }}
        >
          {loading && messages.length === 0 && (
            <div
              style={{
                margin: 'auto',
                textAlign: 'center',
                color: '#85879a',
                fontSize: '13px',
                padding: '35px 10px',
              }}
            >
              Loading conversation...
            </div>
          )}

          {!loading && messages.length === 0 && (
            <div
              style={{
                margin: 'auto',
                textAlign: 'center',
                maxWidth: '420px',
                padding: '35px 10px',
              }}
            >
              <div style={{ fontSize: '38px', marginBottom: '15px' }}>
                ✦
              </div>

              <h2 style={{ fontSize: '19px', color: '#292940' }}>
                How can I help you today?
              </h2>

              <p
                style={{
                  color: '#85879a',
                  fontSize: '13px',
                  lineHeight: '1.7',
                  marginTop: '10px',
                }}
              >
                Ask a question and Pulse AI will help you find an answer.
              </p>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(2, minmax(0, 1fr))',
                  gap: '10px',
                  marginTop: '24px',
                  textAlign: 'left',
                }}
              >
                {[
                  {
                    icon: '✉',
                    title: 'Write a customer reply',
                    description: 'Draft a professional response to a customer.',
                    prompt: 'Help me write a professional and friendly reply to a customer who is unhappy with our service.',
                  },
                  {
                    icon: '▤',
                    title: 'Summarize a conversation',
                    description: 'Extract the key points from a support conversation.',
                    prompt: 'Help me summarize a customer support conversation and identify its main issues and next steps.',
                  },
                  {
                    icon: '✦',
                    title: 'Solve a support issue',
                    description: 'Find a helpful solution to a customer problem.',
                    prompt: 'Help me investigate a customer support issue and suggest a clear step-by-step solution.',
                  },
                  {
                    icon: '↗',
                    title: 'Create a follow-up',
                    description: 'Prepare a polite customer follow-up message.',
                    prompt: 'Write a polite and professional follow-up message asking a customer whether their issue has been resolved.',
                  },
                ].map((suggestion) => (
                  <button
                    key={suggestion.title}
                    type="button"
                    onClick={() => {
                      setInput(suggestion.prompt)
                      inputRef.current?.focus({ preventScroll: true })
                    }}
                    style={{
                      padding: '13px',
                      border: '1px solid #e9e8f3',
                      borderRadius: '10px',
                      background: '#fff',
                      textAlign: 'left',
                      cursor: 'pointer',
                      transition: 'border-color 0.2s, background 0.2s, transform 0.2s',
                    }}
                    onMouseEnter={(event) => {
                      event.currentTarget.style.borderColor = '#8b7ce9'
                      event.currentTarget.style.background = '#faf9ff'
                      event.currentTarget.style.transform = 'translateY(-2px)'
                    }}
                    onMouseLeave={(event) => {
                      event.currentTarget.style.borderColor = '#e9e8f3'
                      event.currentTarget.style.background = '#fff'
                      event.currentTarget.style.transform = 'translateY(0)'
                    }}
                  >
                    <div
                      style={{
                        color: '#6d5ce8',
                        fontSize: '17px',
                        marginBottom: '7px',
                      }}
                    >
                      {suggestion.icon}
                    </div>

                    <strong
                      style={{
                        display: 'block',
                        color: '#292940',
                        fontSize: '12px',
                        marginBottom: '5px',
                      }}
                    >
                      {suggestion.title}
                    </strong>

                    <span
                      style={{
                        display: 'block',
                        color: '#85879a',
                        fontSize: '11px',
                        lineHeight: '1.5',
                      }}
                    >
                      {suggestion.description}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => {
            const isUser = message.role === 'user'
            const isEditing = editingMessageId === message.id
            const isStreaming = message.id === streamingMessageId

            return (
              <div
                key={message.id || index}
                className="pulse-message"
                style={{
                  alignSelf: isUser ? 'flex-end' : 'flex-start',
                  maxWidth: isUser ? '78%' : '88%',
                  width: isEditing ? '100%' : 'auto',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: isUser ? 'flex-end' : 'flex-start',
                }}
              >
                <span
                  style={{
                    fontSize: '11px',
                    fontWeight: '600',
                    letterSpacing: '0.2px',
                    color: isUser ? '#8b7ce9' : '#85879a',
                    marginBottom: '7px',
                  }}
                >
                  {isUser ? 'You' : 'Pulse AI'}
                </span>

                {isEditing ? (
                  <form
                    onSubmit={handleRegenerate}
                    style={{
                      width: '100%',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '10px',
                    }}
                  >
                    <textarea
                      ref={editInputRef}
                      className="pulse-edit-input"
                      value={editInput}
                      onChange={(event) => setEditInput(event.target.value)}
                      maxLength={2000}
                      rows={3}
                      disabled={loading}
                      style={{
                        width: '100%',
                        boxSizing: 'border-box',
                        resize: 'vertical',
                        minHeight: '75px',
                        padding: '12px',
                        border: '1px solid #e5e5ee',
                        borderRadius: '9px',
                        outline: 'none',
                        fontFamily: 'inherit',
                        fontSize: '13px',
                        lineHeight: '1.6',
                      }}
                    />

                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'flex-end',
                        gap: '8px',
                      }}
                    >
                      <button
                        type="button"
                        className="pulse-action-button"
                        onClick={cancelEditing}
                        disabled={loading}
                        style={{
                          background: '#f1f1f6',
                          color: '#66677a',
                        }}
                      >
                        Cancel
                      </button>

                      <button
                        type="submit"
                        className="pulse-action-button"
                        disabled={loading || !editInput.trim()}
                        style={{
                          background: '#6d5ce8',
                          color: '#fff',
                        }}
                      >
                        {loading ? 'Regenerating...' : 'Save & Regenerate'}
                      </button>
                    </div>
                  </form>
                ) : (
                  <>
                    <div
                      style={{
                        padding: isUser ? '13px 17px' : '16px 18px',
                        borderRadius: isUser
                          ? '16px 16px 4px 16px'
                          : '16px 16px 16px 4px',
                        background: isUser
                          ? 'linear-gradient(135deg, #7565eb 0%, #6250d8 100%)'
                          : '#ffffff',
                        border: isUser
                          ? '1px solid rgba(109, 92, 232, 0.15)'
                          : '1px solid #e9eaf2',
                        boxShadow: isUser
                          ? '0 4px 14px rgba(109, 92, 232, 0.14)'
                          : '0 3px 12px rgba(38, 39, 64, 0.045)',
                        color: isUser ? '#fff' : '#45465c',
                        fontSize: '13px',
                        lineHeight: '1.7',
                        whiteSpace: 'pre-wrap',
                        overflowWrap: 'anywhere',
                        minWidth: !isUser && isStreaming ? '45px' : undefined,
                      }}
                    >
                      {isUser ? (
                        message.content
                      ) : (
                        <div className="pulse-markdown">
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm]}
                            components={{
                              code: MarkdownCode,
                              a: ({ ...props }) => (
                                <a
                                  {...props}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  style={{ color: '#6d5ce8' }}
                                />
                              ),
                            }}
                          >
                            {message.content}
                          </ReactMarkdown>
                        </div>
                      )}

                      {isStreaming && (
                        <span
                          className="pulse-streaming-cursor"
                          aria-hidden="true"
                        />
                      )}

                      {!isUser && isStreaming && !message.content && (
                        <span
                          style={{
                            color: '#85879a',
                            fontSize: '12px',
                          }}
                        >
                          Thinking...
                        </span>
                      )}
                    </div>

                    {isUser && Number.isInteger(message.id) && (
                      <button
                        type="button"
                        className="pulse-edit-button"
                        onClick={() => startEditing(message)}
                        disabled={loading}
                      >
                        ✎ Edit
                      </button>
                    )}
                  </>
                )}
              </div>
            )
          })}

          {loading && !streamingMessageId && messages.length > 0 && (
            <div
              className="pulse-message"
              style={{
                alignSelf: 'flex-start',
                display: 'flex',
                flexDirection: 'column',
                gap: '7px',
              }}
            >
              <span style={{ fontSize: '11px', color: '#85879a' }}>
                Pulse AI
              </span>

              <div
                role="status"
                aria-label="Pulse AI is generating a response"
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '16px 18px',
                  background: '#ffffff',
                  border: '1px solid #e9eaf2',
                  boxShadow: '0 3px 12px rgba(38, 39, 64, 0.045)',
                  borderRadius: '16px 16px 16px 4px',
                }}
              >
                <span className="pulse-typing-dot" />
                <span className="pulse-typing-dot" />
                <span className="pulse-typing-dot" />
              </div>

              <span style={{ fontSize: '11px', color: '#85879a' }}>
                Pulse AI is thinking...
              </span>
            </div>
          )}

          {error && (
            <div
              role="alert"
              style={{
                padding: '12px 15px',
                borderRadius: '9px',
                background: '#fff0f1',
                color: '#d45b6b',
                fontSize: '12px',
              }}
            >
              {error}
            </div>
          )}
        </div>

        <form
          onSubmit={handleSend}
          style={{
            padding: '18px',
            borderTop: '1px solid #eeeef4',
            display: 'flex',
            gap: '12px',
            alignItems: 'flex-end',
          }}
        >
          <input
            ref={documentInputRef}
            type="file"
            accept=".pdf,.txt,.docx"
            onChange={handleDocumentSelection}
            style={{ display: 'none' }}
          />

          <button
            type="button"
            onClick={() => documentInputRef.current?.click()}
            disabled={loading || editingMessageId !== null}
            title="Attach PDF, TXT, or DOCX document"
            style={{
              height: '48px',
              padding: '0 14px',
              border: '1px solid #e5e5ee',
              borderRadius: '10px',
              background: '#fff',
              color: '#6d5ce8',
              fontWeight: '600',
              cursor: loading ? 'not-allowed' : 'pointer',
              whiteSpace: 'nowrap',
            }}
          >
            + Attach
          </button>

          <textarea
            ref={inputRef}
            className="pulse-chat-input"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                handleSend(event)
              }
            }}
            placeholder="Type your message..."
            disabled={loading || editingMessageId !== null}
            rows={2}
            maxLength={2000}
            style={{
              flex: 1,
              resize: 'vertical',
              minHeight: '48px',
              maxHeight: '140px',
              padding: '13px 15px',
              border: '1px solid #e5e5ee',
              borderRadius: '10px',
              outline: 'none',
              fontFamily: 'inherit',
              fontSize: '13px',
              color: '#292940',
              transition: 'border-color 0.2s, box-shadow 0.2s',
            }}
          />

          {selectedDocument && (
            <div
              style={{
                position: 'absolute',
                marginTop: '-30px',
                marginLeft: '4px',
                fontSize: '11px',
                color: '#6d5ce8',
              }}
            >
              Selected: {selectedDocument.name}
              <button
                type="button"
                onClick={() => {
                  setSelectedDocument(null)
                  if (documentInputRef.current) {
                    documentInputRef.current.value = ''
                  }
                }}
                disabled={loading}
                style={{
                  marginLeft: '8px',
                  border: 'none',
                  background: 'transparent',
                  color: '#d45b6b',
                  cursor: 'pointer',
                }}
              >
                Remove
              </button>
            </div>
          )}

          {selectedDocument ? (
            <button
              type="button"
              onClick={handleDocumentAnalyze}
              disabled={loading || !input.trim()}
              style={{
                height: '48px',
                padding: '0 18px',
                border: 'none',
                borderRadius: '10px',
                background: '#6d5ce8',
                color: '#fff',
                fontWeight: '600',
                cursor: loading || !input.trim()
                  ? 'not-allowed'
                  : 'pointer',
                opacity: loading || !input.trim() ? 0.6 : 1,
                whiteSpace: 'nowrap',
              }}
            >
              {loading ? 'Analyzing...' : 'Analyze document'}
            </button>
          ) : null}

          {loading && streamingMessageId ? (
            <button
              type="button"
              className="pulse-stop-button"
              onClick={stopGeneration}
              style={{ height: '48px', whiteSpace: 'nowrap' }}
            >
              ■ Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={
                loading ||
                !input.trim() ||
                editingMessageId !== null
              }
              style={{
                height: '48px',
                padding: '0 22px',
                border: 'none',
                borderRadius: '10px',
                background: '#6d5ce8',
                color: '#fff',
                fontWeight: '600',
                cursor:
                  loading || !input.trim() ? 'not-allowed' : 'pointer',
                opacity: loading || !input.trim() ? 0.6 : 1,
                transition: 'opacity 0.2s',
              }}
            >
              {loading ? 'Sending...' : 'Send ↑'}
            </button>
          )}
        </form>
      </div>

      {conversationId && (
        <p
          style={{
            marginTop: '12px',
            fontSize: '11px',
            color: '#85879a',
            overflowWrap: 'anywhere',
          }}
        >
          Conversation ID: {conversationId}
        </p>
      )}
    </section>
  )
}
