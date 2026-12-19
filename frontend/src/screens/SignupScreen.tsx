import { useState } from 'react'
import { TextField } from '../components/TextField'
import './screens.css'

/** Demo sign-up screen. There is no authentication backend. */
export function SignupScreen() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('student')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [showPassword, setShowPassword] = useState(false)

  const mismatch = confirm.length > 0 && confirm !== password

  const submit = () => {
    if (mismatch) return
    // Demo only: no account is created and nothing is stored.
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
            <h1 className="text-headline-md">Create your account</h1>
            <p className="text-body-sm text-muted">
              Save programs, revisit diagnostics and keep your examples in one place.
            </p>
          </div>

          <div className="auth-note">
            Demo screen only — submitting this form creates no account and stores no password.
          </div>

          <TextField
            id="signup-name"
            label="Full name"
            icon="person"
            value={name}
            onChange={setName}
            placeholder="Zainab Tariq"
            autoComplete="name"
            required
          />

          <TextField
            id="signup-email"
            label="University email"
            type="email"
            icon="mail"
            value={email}
            onChange={setEmail}
            placeholder="student@university.edu"
            autoComplete="email"
            required
          />

          <div className="field">
            <label className="field-label" htmlFor="signup-role">
              I am a
            </label>
            <select
              id="signup-role"
              className="select"
              value={role}
              onChange={(event) => setRole(event.target.value)}
            >
              <option value="student">Student</option>
              <option value="instructor">Instructor</option>
            </select>
          </div>

          <TextField
            id="signup-password"
            label="Password"
            type={showPassword ? 'text' : 'password'}
            icon="lock"
            value={password}
            onChange={setPassword}
            placeholder="At least 8 characters"
            autoComplete="new-password"
            required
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

          <TextField
            id="signup-confirm"
            label="Confirm password"
            type={showPassword ? 'text' : 'password'}
            icon="lock_reset"
            value={confirm}
            onChange={setConfirm}
            placeholder="Repeat your password"
            autoComplete="new-password"
            required
            hint={mismatch ? 'Passwords do not match.' : undefined}
          />

          <button type="submit" className="btn btn-primary btn-block" disabled={mismatch}>
            Create account
          </button>

          <p className="auth-foot">
            Already registered?{' '}
            <a className="link" href="#/login">
              Log in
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
