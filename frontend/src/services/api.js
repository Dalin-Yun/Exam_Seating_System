import axios from 'axios'

// Dynamically grabs the URL from your .env.development or .env.production files
// It falls back to localhost:8000 just in case the variable is missing
const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
console.log("Connecting to API at:", BASE_URL);

const api = axios.create({
  baseURL: BASE_URL,
  withCredentials: true, // sends/receives the Django session + csrftoken cookies
})

let csrfToken = null

/**
 * Fetches a fresh CSRF token from the backend. Must be called:
 * - once before the very first POST/PUT/DELETE request, and
 * - again right after login/logout, because Django *rotates* the CSRF
 * token whenever the session changes (a deliberate security feature) -
 * reusing a pre-login token for a post-login request will fail.
 */
export async function refreshCsrfToken() {
  const response = await api.get('/csrf/')
  csrfToken = response.data.csrfToken
  return csrfToken
}

// Automatically attach the CSRF token to every unsafe request.
api.interceptors.request.use(async (config) => {
  const method = (config.method || 'get').toLowerCase()
  if (['post', 'put', 'patch', 'delete'].includes(method)) {
    if (!csrfToken) {
      await refreshCsrfToken()
    }
    config.headers['X-CSRFToken'] = csrfToken
  }
  return config
})

/**
 * Django's views read request.POST, which only gets populated for
 * application/x-www-form-urlencoded or multipart/form-data bodies - NOT
 * for application/json (axios's default when you pass a plain object).
 * This helper converts a plain object into the encoding Django expects.
 */
export function asForm(dataObject) {
  const params = new URLSearchParams()
  Object.entries(dataObject).forEach(([key, value]) => {
    if (value !== undefined && value !== null) {
      params.append(key, value)
    }
  })
  return params
}

/**
 * Extracts a user-friendly error message from a failed axios call.
 * Usage: catch (err) { showError(apiErrorMessage(err)) }
 */
export function apiErrorMessage(error) {
  if (error.response && error.response.data && error.response.data.message) {
    return error.response.data.message
  }
  if (error.message === 'Network Error') {
    return 'Could not reach the server. Is the Django backend running?'
  }
  return 'Something went wrong. Please try again.'
}

export default api
