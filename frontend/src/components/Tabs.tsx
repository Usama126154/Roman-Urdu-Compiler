import type { ReactNode } from 'react'

interface TabItem {
  id: string
  label: string
}

interface TabsProps {
  tabs: TabItem[]
  active: string
  onSelect: (id: string) => void
  children: ReactNode
  className?: string
}

/** A tab strip with a single visible panel. */
export function Tabs({ tabs, active, onSelect, children, className }: TabsProps) {
  const classes = ['tabs']
  if (className) classes.push(className)

  return (
    <div className={classes.join(' ')}>
      <div className="tablist" role="tablist">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            className="tab"
            aria-selected={tab.id === active}
            onClick={() => onSelect(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </div>
      <div className="tabpanel" role="tabpanel">
        {children}
      </div>
    </div>
  )
}
