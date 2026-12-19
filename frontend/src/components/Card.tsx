import type { ReactNode } from 'react'

interface CardProps {
  children: ReactNode
  className?: string
  elevation?: boolean
}

/** A surface container matching the design system card style. */
export function Card({ children, className, elevation = false }: CardProps) {
  const classes = ['card']
  if (elevation) classes.push('card-elevated')
  if (className) classes.push(className)
  return <div className={classes.join(' ')}>{children}</div>
}

interface MetricCardProps {
  label: string
  value: ReactNode
  icon: string
  tone?: 'accent' | 'subtle' | 'success'
  hint?: string
}

/** A dashboard metric card (label, icon and a large value). */
export function MetricCard({
  label,
  value,
  icon,
  tone = 'accent',
  hint,
}: MetricCardProps) {
  return (
    <div className="card card-elevated card-row">
      <div className="stack-sm">
        <span className="text-label-md text-muted">{label}</span>
        <span className="card-metric">{value}</span>
        {hint ? <span className="text-body-sm text-muted">{hint}</span> : null}
      </div>
      <span className={`card-icon ${tone}`} aria-hidden="true">
        <span className="material-symbols-outlined">{icon}</span>
      </span>
    </div>
  )
}
