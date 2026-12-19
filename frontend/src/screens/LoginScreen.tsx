import { useState } from 'react'
import { TextField } from '../components/TextField'
import './screens.css'

/** Demo sign-in screen. There is no authentication backend. */
export function LoginScreen() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [remember, setRemember] = useState(false)

  const submit = () => {
    // Demo only: no credentials are sent anywhere and nothing is stored.
    window.location.hash = '#/dashboard'
  }

  return (
    <div className="app">
      <main className="auth">
        <form
          className="card card-elevated auth-card"
          onSubmit={(event) => {
            event.preventDefault()
            submit()
          }}
        >
          <div className="auth-head">
            <a className="brand" href="#/">
              <span className="brand-mark lg" aria-hidden="true">
                <span className="material-symbols-outlined">terminal</span>
              </span>
              <span className="brand-name">Roman Urdu Compiler</span>
            </a>
            <h1 className="text-headline-md">Welcome back</h1>
            <p className="text-body-sm text-muted">
              Sign in to open your saved Roman Urdu programs.
            </p>
          </div>

          <div className="auth-note">
            Demo screen only — there is no authentication backend and no password is stored.
          </div>

          <TextField
            id="login-email"
            label="Email"
            type="email"
            icon="mail"
            value={email}
            onChange={setEmail}
            placeholder="student@university.edu"
            autoComplete="email"
            required
          />

          <TextField
            id="login-password"
            label="Password"
            type={showPassword ? 'text' : 'password'}
            icon="lock"
            value={password}
            onChange={setPassword}
            placeholder="••••••••"
            autoComplete="current-password"
            required
            onEnter={submit}
            trailing={
              <button
                type="button"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                onClick={() => setShowPassword((value) => !value)}
              >
                <span className="material-symbols-outlined">
                  {showPassword ? 'visibility_off' : 'visibility'}
                </span>
              </button>
            }
          />

          <div className="spread">
            <label className="row text-body-sm text-muted">
              <input
                type="checkbox"
                checked={remember}
                onChange={(event) => setRemember(event.target.checked)}
              />
              Remember me
            </label>
            <a className="link" href="#/docs">
              Forgot password?
            </a>
          </div>

          <button type="submit" className="btn btn-primary btn-block">
            Sign in
          </button>

          <p className="auth-foot">
            No account yet?{' '}
            <a className="link" href="#/signup">
              Create a student account
            </a>
          </p>
          <p className="auth-foot">
            <a className="link" href="#/">
              ← Back to landing page
            </a>
          </p>
        </form>
      </main>
    </div>
  )
}
