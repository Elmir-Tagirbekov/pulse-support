import { useEffect, useState } from 'react'
import App from './App'
import {
  registerUser,
  loginUser,
  getCurrentUser,
  getAuthToken,
  logoutUser,
} from './api'
import './Auth.css'

function AuthGate() {
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isRegister, setIsRegister] = useState(false)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    let isMounted = true

    async function checkAuthentication() {
      if (!getAuthToken()) {
        if (isMounted) {
          setIsLoading(false)
        }
        return
      }

      try {
        const currentUser = await getCurrentUser()

        if (isMounted) {
          setUser(currentUser)
        }
      } catch {
        logoutUser()
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    checkAuthentication()

    return () => {
      isMounted = false
    }
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()

    setError('')
    setIsSubmitting(true)

    try {
      const response = isRegister
        ? await registerUser(email.trim(), password)
        : await loginUser(email.trim(), password)

      setUser(response.user)
      setPassword('')
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleLogout() {
    logoutUser()
    setUser(null)
    setEmail('')
    setPassword('')
    setError('')
  }

  if (isLoading) {
    return (
      <div className="auth-loading">
        <div className="auth-spinner" />
        <p>Loading Pulse Support...</p>
      </div>
    )
  }

  if (user) {
    return (
      <div className="authenticated-app">
        <div className="auth-session-bar">
          <span>
            Signed in as <strong>{user.email}</strong>
          </span>

          <button onClick={handleLogout}>
            Log out
          </button>
        </div>

        <App />
      </div>
    )
  }

  return (
    <div className="auth-page">
      <div className="auth-card">

        <div className="auth-brand">
          <div className="auth-brand-icon">✦</div>

          <span>
            pulse<span>support</span>
          </span>
        </div>

        <div className="auth-heading">
          <h1>
            {isRegister ? 'Create your account' : 'Welcome back'}
          </h1>

          <p>
            {isRegister
              ? 'Get started with Pulse Support today.'
              : 'Sign in to continue to your workspace.'}
          </p>
        </div>

        <form onSubmit={handleSubmit}>

          <div className="auth-field">
            <label htmlFor="email">Email address</label>

            <input
              id="email"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />
          </div>

          <div className="auth-field">
            <label htmlFor="password">Password</label>

            <input
              id="password"
              type="password"
              placeholder={
                isRegister
                  ? 'At least 12 characters'
                  : 'Enter your password'
              }
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete={
                isRegister ? 'new-password' : 'current-password'
              }
              minLength={isRegister ? 12 : 1}
              maxLength={128}
              required
            />
          </div>

          {error && (
            <div className="auth-error" role="alert">
              {error}
            </div>
          )}

          <button
            className="auth-submit"
            type="submit"
            disabled={isSubmitting}
          >
            {isSubmitting
              ? 'Please wait...'
              : isRegister
                ? 'Create account'
                : 'Sign in'}
          </button>

        </form>

        <div className="auth-switch">
          {isRegister
            ? 'Already have an account?'
            : "Don't have an account?"}

          <button
            type="button"
            onClick={() => {
              setIsRegister(!isRegister)
              setError('')
              setPassword('')
            }}
          >
            {isRegister ? 'Sign in' : 'Create account'}
          </button>
        </div>

      </div>

      <div className="auth-footer">
        © 2026 Pulse Support. Built for better customer experiences.
      </div>
    </div>
  )
}

export default AuthGate