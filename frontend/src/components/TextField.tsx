import type { KeyboardEvent, ReactNode } from 'react'

interface TextFieldProps {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  placeholder?: string
  type?: string
  hint?: string
  /** Material Symbols glyph rendered inside the field. */
  icon?: string
  multiline?: boolean
  rows?: number
  /** Element rendered at the trailing edge (for example a visibility toggle). */
  trailing?: ReactNode
  autoComplete?: string
  required?: boolean
  disabled?: boolean
  onEnter?: () => void
}

export function TextField({
  id,
  label,
  value,
  onChange,
  placeholder,
  type = 'text',
  hint,
  icon,
  multiline = false,
  rows = 8,
  trailing,
  autoComplete,
  required = false,
  disabled = false,
  onEnter,
}: TextFieldProps) {
  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (onEnter && event.key === 'Enter') onEnter()
  }

  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>
        {label}
      </label>
      <div className={trailing ? 'input-wrap has-trailing' : 'input-wrap'}>
        {icon ? (
          <span className="material-symbols-outlined" aria-hidden="true">
            {icon}
          </span>
        ) : null}
        {multiline ? (
          <textarea
            id={id}
            className="textarea"
            value={value}
            rows={rows}
            placeholder={placeholder}
            disabled={disabled}
            onChange={(event) => onChange(event.target.value)}
          />
        ) : (
          <input
            id={id}
            className="input"
            type={type}
            value={value}
            placeholder={placeholder}
            autoComplete={autoComplete}
            required={required}
            disabled={disabled}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={onEnter ? handleKeyDown : undefined}
          />
        )}
        {trailing ? <span className="input-trailing">{trailing}</span> : null}
      </div>
      {hint ? <span className="field-hint">{hint}</span> : null}
    </div>
  )
}
