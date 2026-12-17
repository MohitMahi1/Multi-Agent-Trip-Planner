import axios from 'axios'

const FALLBACK_BASE_URL = 'http://127.0.0.1:8000'

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || FALLBACK_BASE_URL
).replace(/\/+$/, '')

// The backend runs several agents in sequence, so a request can take a while.
export const REQUEST_TIMEOUT_MS = 120000

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

const client = axios.create({
  baseURL: API_BASE_URL,
  timeout: REQUEST_TIMEOUT_MS,
  headers: { Accept: 'application/json' },
})

function serverMessage(data) {
  if (data && typeof data === 'object' && typeof data.error === 'string') {
    return data.error.trim()
  }
  return ''
}

function toApiError(error) {
  if (axios.isCancel(error) || error?.code === 'ERR_CANCELED') {
    return new ApiError('canceled', 'The request was cancelled.')
  }

  if (error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT') {
    return new ApiError(
      'timeout',
      'The planning service took too long to answer. Please try again.',
    )
  }

  const response = error?.response

  if (!response) {
    return new ApiError(
      'network',
      'Could not reach the planning service. Make sure the backend is running.',
    )
  }

  const detail = serverMessage(response.data)

  if (response.status === 400 || response.status === 422) {
    return new ApiError(
      'invalid',
      detail || 'The planning service rejected the request. Check your trip details.',
      response.status,
    )
  }

  if (response.status >= 500) {
    return new ApiError(
      'server',
      detail || 'The planning service had a problem. Please try again.',
      response.status,
    )
  }

  return new ApiError(
    'http',
    detail || `The planning service returned an unexpected status (${response.status}).`,
    response.status,
  )
}

function asText(value) {
  return typeof value === 'string' ? value.trim() : ''
}

// Maps the raw backend response to the shape used by the frontend.
// Backend fields: success, thread_id, answer, flight_results,
// hotel_results, weather_results, itinerary, llm_calls.
function parseTravelResponse(data) {
  if (data == null || typeof data !== 'object' || Array.isArray(data)) {
    throw new ApiError(
      'unexpected',
      'The planning service returned a response in an unexpected format.',
    )
  }

  if (data.success === false) {
    throw new ApiError(
      'server',
      serverMessage(data) || 'The planning service could not create your plan.',
    )
  }

  const plan = {
    threadId: asText(data.thread_id),
    answer: asText(data.answer),
    flightResults: asText(data.flight_results),
    hotelResults: asText(data.hotel_results),
    weatherResults: asText(data.weather_results),
    itinerary: asText(data.itinerary),
    llmCalls: Number.isFinite(data.llm_calls) ? data.llm_calls : 0,
  }

  if (!plan.answer && !plan.itinerary) {
    throw new ApiError(
      'empty',
      'The planning service returned an empty plan. Please try again.',
    )
  }

  return plan
}

// Checks that the FastAPI backend is up (GET /health).
export async function checkHealth({ signal } = {}) {
  try {
    const response = await client.get('/health', { signal, timeout: 10000 })
    return response.data?.status === 'ok'
  } catch (error) {
    throw toApiError(error)
  }
}

// When a request gets no response, check if the backend is running at all.
// This keeps "backend down" separate from other network problems.
async function checkBackendDown(error, signal) {
  try {
    const healthy = await checkHealth({ signal })
    return healthy ? error : offlineError()
  } catch (healthError) {
    if (healthError?.code === 'canceled' || signal?.aborted) {
      return new ApiError('canceled', 'The request was cancelled.')
    }
    return offlineError()
  }
}

function offlineError() {
  return new ApiError(
    'offline',
    'The planning service is not running. Start the backend and try again.',
  )
}

// Sends the trip request (POST /api/travel) and returns the parsed plan.
export async function planTrip(message, { threadId, signal } = {}) {
  const text = typeof message === 'string' ? message.trim() : ''

  if (!text) {
    throw new ApiError(
      'invalid',
      'Enter your trip details before sending the request.',
    )
  }

  const payload = { message: text }
  if (threadId) {
    payload.thread_id = threadId
  }

  let response
  try {
    response = await client.post('/api/travel', payload, { signal })
  } catch (error) {
    const apiError = toApiError(error)
    if (apiError.code === 'network') {
      throw await checkBackendDown(apiError, signal)
    }
    throw apiError
  }

  return parseTravelResponse(response.data)
}
