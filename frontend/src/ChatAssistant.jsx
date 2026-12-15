import { useEffect, useState } from 'react'
import { getConversation, sendMessage } from './api.js'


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

  useEffect(() => {
    let cancelled = false

    async function loadConversation() {
      if (!initialConversationId) {
        setMessages([])
        setConversationId(null)
        setError('')
        return
      }

      setLoading(true)
      setError('')
      setMessages([])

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

  async function handleSend(event) {
    event.preventDefault()

    const message = input.trim()

    if (!message || loading) return

    setInput('')
    setError('')

    setMessages((previous) => [
      ...previous,
      {
        role: 'user',
        content: message,
      },
    ])

    setLoading(true)

    try {
      const response = await sendMessage(message, conversationId)

      setConversationId(response.conversation_id)

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: response.answer,
        },
      ])

      if (onConversationUpdated) {
        onConversationUpdated()
      }
    } catch (err) {
      setError(err.message || 'Failed to get AI response.')
    } finally {
      setLoading(false)
    }
  }

  function startNewConversation() {
    if (loading) return

    setMessages([])
    setConversationId(null)
    setInput('')
    setError('')

    if (onClearConversation) {
      onClearConversation()
    }
  }

  return (
    <section style={{ maxWidth: '1000px', margin: '0 auto' }}>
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

        <button
          className="new-conversation"
          onClick={startNewConversation}
          disabled={loading}
        >
          + New conversation
        </button>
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
              fontSize: '11px',
              color: '#269b72',
            }}
          >
            ● Connected
          </div>
        </div>

        <div
          style={{
            flex: 1,
            padding: '24px',
            display: 'flex',
            flexDirection: 'column',
            gap: '18px',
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
            </div>
          )}

          {messages.map((message, index) => {
            const isUser = message.role === 'user'

            return (
              <div
                key={message.id || index}
                style={{
                  alignSelf: isUser ? 'flex-end' : 'flex-start',
                  maxWidth: '80%',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: isUser ? 'flex-end' : 'flex-start',
                }}
              >
                <span
                  style={{
                    fontSize: '11px',
                    color: '#85879a',
                    marginBottom: '6px',
                  }}
                >
                  {isUser ? 'You' : 'Pulse AI'}
                </span>

                <div
                  style={{
                    padding: '13px 16px',
                    borderRadius: '12px',
                    background: isUser ? '#6d5ce8' : '#f7f8fc',
                    color: isUser ? '#fff' : '#45465c',
                    fontSize: '13px',
                    lineHeight: '1.7',
                    whiteSpace: 'pre-wrap',
                    overflowWrap: 'anywhere',
                  }}
                >
                  {message.content}
                </div>
              </div>
            )
          })}

          {loading && messages.length > 0 && (
            <div
              style={{
                alignSelf: 'flex-start',
                padding: '13px 16px',
                background: '#f7f8fc',
                borderRadius: '12px',
                color: '#85879a',
                fontSize: '13px',
              }}
            >
              Pulse AI is thinking...
            </div>
          )}

          {error && (
            <div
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
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                handleSend(event)
              }
            }}
            placeholder="Type your message..."
            disabled={loading}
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
            }}
          />

          <button
            type="submit"
            disabled={loading || !input.trim()}
            style={{
              height: '48px',
              padding: '0 22px',
              border: 'none',
              borderRadius: '10px',
              background: '#6d5ce8',
              color: '#fff',
              fontWeight: '600',
              cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
              opacity: loading || !input.trim() ? 0.6 : 1,
            }}
          >
            {loading ? 'Sending...' : 'Send ↑'}
          </button>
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