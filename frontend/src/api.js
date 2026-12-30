const API_BASE_URL = 'http://127.0.0.1:8000'

const TOKEN_KEY = 'pulse_support_token'


async function apiRequest(endpoint, options = {}) {
  const token = sessionStorage.getItem(TOKEN_KEY)

  const headers = {
    ...options.headers,
  }

  if (options.body) {
    headers['Content-Type'] = 'application/json'
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response

  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    })
  } catch {
    throw new Error(
      'Unable to connect to the server. Make sure the backend is running.'
    )
  }

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    if (Array.isArray(data.detail)) {
      const message = data.detail
        .map((error) => error.msg)
        .join('. ')

      throw new Error(message || 'Request failed.')
    }

    throw new Error(data.detail || 'Something went wrong.')
  }

  return data
}




// Analyze an uploaded PDF, TXT, or DOCX document.
export async function analyzeDocument(file, question) {
  const token = sessionStorage.getItem(TOKEN_KEY)

  if (!token) {
    throw new Error('You are not authenticated. Please sign in again.')
  }

  const formData = new FormData()
  formData.append('file', file)
  formData.append('question', question)

  let response

  try {
    response = await fetch(`${API_BASE_URL}/documents/analyze`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    })
  } catch (error) {
    throw new Error(
      'Unable to connect to the server. Make sure the backend is running.',
      { cause: error }
    )
  }

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    if (Array.isArray(data.detail)) {
      const message = data.detail
        .map((item) => item.msg)
        .join('. ')

      throw new Error(message || 'Document analysis failed.')
    }

    throw new Error(data.detail || 'Document analysis failed.')
  }

  return data
}


// Register a new user
export async function registerUser(email, password) {
  const data = await apiRequest('/auth/register', {
    method: 'POST',
    body: JSON.stringify({
      email,
      password,
    }),
  })

  sessionStorage.setItem(TOKEN_KEY, data.access_token)

  return data
}


// Login an existing user
export async function loginUser(email, password) {
  const data = await apiRequest('/auth/login', {
    method: 'POST',
    body: JSON.stringify({
      email,
      password,
    }),
  })

  sessionStorage.setItem(TOKEN_KEY, data.access_token)

  return data
}


// Get the currently authenticated user
export async function getCurrentUser() {
  return apiRequest('/auth/me', {
    method: 'GET',
  })
}


// Get dashboard statistics
export async function getDashboardStats(period = 7) {
  return apiRequest(`/conversations/stats?period=${period}`, {
    method: 'GET',
  })
}


// Get conversations with pagination and search
// Get conversations with pagination, search, and date filtering
export async function getConversations(
  limit = 20,
  offset = 0,
  search = '',
  dateFilter = 'all'
) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  if (search.trim()) {
    params.set('search', search.trim())
  }

  if (dateFilter !== 'all') {
    params.set('date_filter', dateFilter)
  }

  return apiRequest(`/conversations?${params.toString()}`, {
    method: 'GET',
  })
}

// Get a conversation with all its messages
export async function getConversation(conversationId) {
  return apiRequest(
    `/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: 'GET',
    }
  )
}


// Rename a conversation
export async function renameConversation(conversationId, title) {
  return apiRequest(
    `/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: 'PATCH',
      body: JSON.stringify({
        title,
      }),
    }
  )
}


// Delete a conversation
export async function deleteConversation(conversationId) {
  return apiRequest(
    `/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: 'DELETE',
    }
  )
}


// Send a message to the AI support agent
export async function sendMessage(message, conversationId = null) {
  const body = {
    message,
  }

  if (conversationId) {
    body.conversation_id = conversationId
  }

  return apiRequest('/chat', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}


// Send a message and receive the AI response progressively
export async function sendMessageStream(
  message,
  conversationId = null,
  onChunk,
  signal
) {
  const token = sessionStorage.getItem(TOKEN_KEY)

  if (!token) {
    throw new Error('You are not authenticated. Please sign in again.')
  }

  const body = {
    message,
  }

  if (conversationId) {
    body.conversation_id = conversationId
  }

  let response

  try {
    response = await fetch(`${API_BASE_URL}/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
        Accept: 'text/event-stream',
      },
      body: JSON.stringify(body),
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') {
      throw error
    }

    throw new Error(
      'Unable to connect to the server. Make sure the backend is running.',
      { cause: error }
    )
  }

  if (!response.ok) {
    const data = await response.json().catch(() => ({}))

    if (Array.isArray(data.detail)) {
      const message = data.detail
        .map((error) => error.msg)
        .join('. ')

      throw new Error(message || 'Request failed.')
    }

    throw new Error(data.detail || 'Something went wrong.')
  }

  if (!response.body) {
    throw new Error('Streaming is not supported by this browser.')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()

  let buffer = ''
  let conversationResult = null
  let streamCompleted = false

  function processEvent(eventText) {
    let eventName = 'message'
    const dataLines = []

    for (const line of eventText.split(/\r?\n/)) {
      if (line.startsWith('event:')) {
        eventName = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart())
      }
    }

    if (dataLines.length === 0) {
      return
    }

    const payload = JSON.parse(dataLines.join('\n'))

    if (eventName === 'token') {
      onChunk?.(payload.text || '')
    }

    if (eventName === 'done') {
      conversationResult = payload.conversation_id
      streamCompleted = true
    }

    if (eventName === 'error') {
      throw new Error(
        payload.detail || 'An error occurred while generating the response.'
      )
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read()

      if (done) {
        break
      }

      buffer += decoder.decode(value, {
        stream: true,
      })

      const events = buffer.split(/\r?\n\r?\n/)

      buffer = events.pop() || ''

      for (const eventText of events) {
        processEvent(eventText)
      }
    }

    buffer += decoder.decode()

    if (buffer.trim()) {
      processEvent(buffer)
    }

    if (!streamCompleted || !conversationResult) {
      throw new Error(
        'The AI response stream ended unexpectedly.'
      )
    }

    return {
      conversation_id: conversationResult,
      status: 'success',
    }
  } finally {
    reader.releaseLock()
  }
}


// Edit a previous user message and regenerate the AI response
export async function regenerateMessage(
  conversationId,
  messageId,
  message
) {
  return apiRequest(
    `/chat/${encodeURIComponent(conversationId)}/messages/${messageId}/regenerate`,
    {
      method: 'POST',
      body: JSON.stringify({
        message,
      }),
    }
  )
}


// ==============================
// Gmail API
// ==============================


// Get Gmail connection status
export async function getGmailStatus() {
  return apiRequest('/gmail/status', {
    method: 'GET',
  })
}


// Get Google authorization URL
export async function getGmailAuthorizationUrl() {
  return apiRequest('/gmail/connect/url', {
    method: 'GET',
  })
}


// Start Gmail OAuth connection
export async function connectGmail() {
  const data = await getGmailAuthorizationUrl()

  if (!data.authorization_url) {
    throw new Error('Google authorization URL was not returned.')
  }

  return data
}


// Get Gmail messages
export async function getGmailEmails(
  query = '',
  maxResults = 20,
  pageToken = null
) {
  const params = new URLSearchParams({
    max_results: String(maxResults),
  })

  if (query.trim()) {
    params.set('q', query.trim())
  }

  if (pageToken) {
    params.set('page_token', pageToken)
  }

  return apiRequest(`/gmail/emails?${params.toString()}`, {
    method: 'GET',
  })
}


// Get a single Gmail message
export async function getGmailEmail(messageId) {
  return apiRequest(
    `/gmail/emails/${encodeURIComponent(messageId)}`,
    {
      method: 'GET',
    }
  )
}


// Analyze a Gmail message using AI
export async function analyzeGmailEmail(messageId) {
  return apiRequest(
    `/gmail/emails/${encodeURIComponent(messageId)}/analyze`,
    {
      method: 'POST',
    }
  )
}


// Send an email through Gmail
export async function sendGmailEmail(
  recipient,
  subject,
  body,
  htmlBody = null
) {
  return apiRequest('/gmail/send', {
    method: 'POST',
    body: JSON.stringify({
      recipient,
      subject,
      body,
      html_body: htmlBody,
    }),
  })
}


// Disconnect Gmail account
export async function disconnectGmail() {
  return apiRequest('/gmail/disconnect', {
    method: 'DELETE',
  })
}


// ==============================
// EMAIL AUTOMATION API
// ==============================


// Get all email automation rules
export async function getEmailAutomationRules() {
  return apiRequest('/email-automation/rules', {
    method: 'GET',
  })
}


// Create or update an email automation rule
export async function saveEmailAutomationRule(
  emailAddress,
  mode
) {
  return apiRequest('/email-automation/rules', {
    method: 'PUT',
    body: JSON.stringify({
      email_address: emailAddress,
      mode,
    }),
  })
}


// Delete an email automation rule
export async function deleteEmailAutomationRule(emailAddress) {
  return apiRequest(
    `/email-automation/rules/${encodeURIComponent(emailAddress)}`,
    {
      method: 'DELETE',
    }
  )
}


// ==============================
// APPROVAL QUEUE API
// ==============================


// Get approval queue items
export async function getApprovalQueue(
  status = null,
  limit = 20,
  offset = 0
) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  if (status) {
    params.set('status', status)
  }

  return apiRequest(`/approval-queue?${params.toString()}`, {
    method: 'GET',
  })
}


// Create an approval queue draft
export async function createApprovalQueueDraft({
  recipient,
  subject,
  body,
}) {
  return apiRequest('/approval-queue', {
    method: 'POST',
    body: JSON.stringify({
      recipient,
      subject,
      body,
    }),
  })
}


// Get one approval queue item
export async function getApprovalQueueItem(itemId) {
  return apiRequest(
    `/approval-queue/${encodeURIComponent(itemId)}`,
    {
      method: 'GET',
    }
  )
}


// Update an approval queue draft
export async function updateApprovalQueueDraft(itemId, updates) {
  return apiRequest(
    `/approval-queue/${encodeURIComponent(itemId)}`,
    {
      method: 'PATCH',
      body: JSON.stringify(updates),
    }
  )
}


// Approve an item
export async function approveApprovalQueueItem(itemId) {
  return apiRequest(
    `/approval-queue/${encodeURIComponent(itemId)}/approve`,
    {
      method: 'POST',
    }
  )
}


// Reject an item
export async function rejectApprovalQueueItem(itemId) {
  return apiRequest(
    `/approval-queue/${encodeURIComponent(itemId)}/reject`,
    {
      method: 'POST',
    }
  )
}


// Get approval queue item history
export async function getApprovalQueueHistory(itemId) {
  return apiRequest(
    `/approval-queue/${encodeURIComponent(itemId)}/history`,
    {
      method: 'GET',
    }
  )
}


// ==============================
// CUSTOMERS API
// ==============================


// Get customers with search and pagination
export async function getCustomers(
  search = '',
  limit = 20,
  offset = 0
) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  if (search.trim()) {
    params.set('search', search.trim())
  }

  return apiRequest(`/customers?${params.toString()}`, {
    method: 'GET',
  })
}


// Get a customer profile and email history
export async function getCustomer(customerEmail) {
  return apiRequest(
    `/customers/${encodeURIComponent(customerEmail)}`,
    {
      method: 'GET',
    }
  )
}


// ==============================
// Authentication utilities
// ==============================


// Get the stored authentication token
export function getAuthToken() {
  return sessionStorage.getItem(TOKEN_KEY)
}


// Logout
export function logoutUser() {
  sessionStorage.removeItem(TOKEN_KEY)
}