import type { ReactNode } from 'react'

type BadgeTone = 'neutral' | 'accent' | 'success' | 'error' | 'warning'

interface BadgeProps {
  children: ReactNode
  tone?: BadgeTone
  /** Material Symbols glyph rendered before the label. */
  icon?: string
}

/** A small status pill. */
export function Badge({ children, tone = 'neutral', icon }: BadgeProps) {
  return (
    <span className={`badge badge-${tone}`}>
      {icon ? (
        <span className="material-symbols-outlined" aria-hidden="true">
          {icon}
        </span>
      ) : null}
      {children}
    </span>
  )
}
