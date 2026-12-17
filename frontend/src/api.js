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
export async function getDashboardStats() {
  return apiRequest('/conversations/stats', {
    method: 'GET',
  })
}


// Get conversations with pagination and search
export async function getConversations(
  limit = 20,
  offset = 0,
  search = ''
) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  })

  if (search.trim()) {
    params.set('search', search.trim())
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


// Get the stored authentication token
export function getAuthToken() {
  return sessionStorage.getItem(TOKEN_KEY)
}


// Logout
export function logoutUser() {
  sessionStorage.removeItem(TOKEN_KEY)
}
