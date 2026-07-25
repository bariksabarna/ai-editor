import React, { useEffect, useState } from 'react'
import { onAuthStateChanged, signInWithPopup, signOut } from 'firebase/auth'
import { auth, provider } from '../../firebase'

export default function AuthGate({ children }) {
  const [user, setUser] = useState(null)
  const [checkingAuth, setCheckingAuth] = useState(true)
  const [signingIn, setSigningIn] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, (currentUser) => {
  console.log('Authenticated user:', currentUser?.email)
  setUser(currentUser)
  setCheckingAuth(false)
})

    return () => unsubscribe()
  }, [])

  const handleGoogleSignIn = async () => {
    setSigningIn(true)
    setError('')

    try {
      await signInWithPopup(auth, provider)
    } catch (err) {
      console.error('Google sign-in failed:', err)
      setError(err.message || 'Google sign-in failed.')
    } finally {
      setSigningIn(false)
    }
  }

  const handleSignOut = async () => {
    try {
      await signOut(auth)
    } catch (err) {
      console.error('Sign-out failed:', err)
    }
  }

  if (checkingAuth) {
    return (
      <div className="loading-center">
        <div className="spinner"></div>
        <p>Checking authentication...</p>
      </div>
    )
  }

  if (!user) {
    return (
      <div className="app-layout">
        <main className="page">
          <div
            className="card-glass"
            style={{
              maxWidth: '440px',
              margin: '80px auto',
              textAlign: 'center',
              padding: '32px',
            }}
          >
            <div style={{ fontSize: '3rem', marginBottom: '16px' }}>
              🎬
            </div>

            <h1 className="font-bold text-xl mb-8">
              AI Editor
            </h1>

            <p className="text-muted mb-20">
              Sign in to access your personal AI video editing dashboard.
            </p>

            <button
              className="btn btn-primary"
              onClick={handleGoogleSignIn}
              disabled={signingIn}
              style={{ width: '100%' }}
            >
              {signingIn ? 'Signing in...' : 'Continue with Google'}
            </button>

            {error && (
              <p
                style={{
                  color: '#ff6b6b',
                  marginTop: '16px',
                  fontSize: '0.85rem',
                }}
              >
                {error}
              </p>
            )}
          </div>
        </main>
      </div>
    )
  }

  return (
    <>
      {children}
    </>
  )
}
