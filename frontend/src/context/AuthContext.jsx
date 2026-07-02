import { useCallback, useEffect, useMemo, useState } from 'react'
import { apiClient } from '../api/client'
import { AuthContext } from './auth-context'

const SESSION_KEY = 'skill-gap-auth'
const SESSION_TIMEOUT_MS = 10 * 60 * 1000

function loadSession() {
  const raw = localStorage.getItem(SESSION_KEY)
  if (!raw) return { token: '', role: '' }
  try {
    const session = JSON.parse(raw)
    if (Date.now() - session.lastActivity > SESSION_TIMEOUT_MS) {
      localStorage.removeItem(SESSION_KEY)
      return { token: '', role: '' }
    }
    return { token: session.token || '', role: session.role || '' }
  } catch {
    localStorage.removeItem(SESSION_KEY)
    return { token: '', role: '' }
  }
}

export function AuthProvider({ children }) {
  const session = loadSession()
  const [token, setToken] = useState(session.token)
  const [role, setRole] = useState(session.role)
  const [currentResumeId, setCurrentResumeId] = useState('')

  const saveSession = useCallback((nextToken = token, nextRole = role) => {
    if (!nextToken) {
      localStorage.removeItem(SESSION_KEY)
      return
    }
    localStorage.setItem(SESSION_KEY, JSON.stringify({
      token: nextToken,
      role: nextRole,
      lastActivity: Date.now(),
    }))
  }, [token, role])

  const logout = useCallback(() => {
    setToken('')
    setRole('')
    setCurrentResumeId('')
    localStorage.removeItem(SESSION_KEY)
  }, [])

  const touchSession = useCallback(() => {
    if (!token) return
    const raw = localStorage.getItem(SESSION_KEY)
    if (!raw) return logout()
    try {
      const session = JSON.parse(raw)
      if (Date.now() - session.lastActivity > SESSION_TIMEOUT_MS) {
        logout()
        return
      }
      saveSession(token, role)
    } catch {
      logout()
    }
  }, [logout, role, saveSession, token])

  useEffect(() => {
    if (!token) return undefined
    saveSession(token, role)
    const events = ['click', 'keydown', 'mousemove', 'scroll', 'touchstart']
    events.forEach((event) => window.addEventListener(event, touchSession, { passive: true }))
    const interval = window.setInterval(touchSession, 30000)
    return () => {
      events.forEach((event) => window.removeEventListener(event, touchSession))
      window.clearInterval(interval)
    }
  }, [role, saveSession, token, touchSession])

  const login = useCallback(async (email, password) => {
    const { data } = await apiClient.post('/api/auth/login', { email, password })
    setToken(data.access_token)
    setRole(data.role)
    saveSession(data.access_token, data.role)
    return data.role
  }, [saveSession])

  const authHeader = useCallback(() => {
    touchSession()
    return token ? { Authorization: `Bearer ${token}` } : {}
  }, [token, touchSession])

  const value = useMemo(() => ({
    token,
    role,
    currentResumeId,
    setCurrentResumeId,
    login,
    logout,
    authHeader,
  }), [token, role, currentResumeId, login, logout, authHeader])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
