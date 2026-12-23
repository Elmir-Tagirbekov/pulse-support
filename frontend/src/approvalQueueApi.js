const API_BASE_URL = 'http://127.0.0.1:8000'

const TOKEN_KEY = 'pulse_support_token'


async function approvalQueueRequest(endpoint, options = {}) {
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

  return approvalQueueRequest(
    `/approval-queue?${params.toString()}`,
    {
      method: 'GET',
    }
  )
}


// Get one approval queue item
export async function getApprovalQueueItem(itemId) {
  return approvalQueueRequest(
    `/approval-queue/${encodeURIComponent(itemId)}`,
    {
      method: 'GET',
    }
  )
}


// Update a pending draft
export async function updateApprovalQueueDraft(itemId, draftBody) {
  return approvalQueueRequest(
    `/approval-queue/${encodeURIComponent(itemId)}`,
    {
      method: 'PATCH',
      body: JSON.stringify({
        draft_body: draftBody,
      }),
    }
  )
}


// Approve a draft
export async function approveApprovalQueueItem(itemId) {
  return approvalQueueRequest(
    `/approval-queue/${encodeURIComponent(itemId)}/approve`,
    {
      method: 'POST',
    }
  )
}


// Reject a draft
export async function rejectApprovalQueueItem(itemId) {
  return approvalQueueRequest(
    `/approval-queue/${encodeURIComponent(itemId)}/reject`,
    {
      method: 'POST',
    }
  )
}


// Get approval history
export async function getApprovalQueueHistory(itemId) {
  return approvalQueueRequest(
    `/approval-queue/${encodeURIComponent(itemId)}/history`,
    {
      method: 'GET',
    }
  )
}

// Create a draft in the approval queue
export async function createApprovalQueueDraft({
  gmailMessageId,
  gmailThreadId = null,
  recipient,
  subject,
  draftBody,
}) {
  return approvalQueueRequest('/approval-queue', {
    method: 'POST',
    body: JSON.stringify({
      gmail_message_id: gmailMessageId,
      gmail_thread_id: gmailThreadId,
      recipient,
      subject,
      draft_body: draftBody,
    }),
  })
}