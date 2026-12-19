import type { ReactNode } from 'react'

interface ColumnSpec<T> {
  key: string
  label: string
  align?: 'left' | 'right'
  className?: string
  render: (row: T) => ReactNode
}

interface DataTableProps<T> {
  columns: ColumnSpec<T>[]
  rows: T[]
  rowKey: (row: T) => string
  onRowClick?: (row: T) => void
  emptyMessage?: string
}

/** A simple table built on the design system table styles. */
export function DataTable<T>({
  columns,
  rows,
  rowKey,
  onRowClick,
  emptyMessage = 'Nothing to show yet.',
}: DataTableProps<T>) {
  if (rows.length === 0) {
    return (
      <div className="data-table">
        <div className="panel-empty">{emptyMessage}</div>
      </div>
    )
  }

  const classes = ['data-table']
  if (onRowClick) classes.push('clickable')

  return (
    <div className={classes.join(' ')}>
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                className={[column.className, column.align === 'right' ? 'right' : '']
                  .filter(Boolean)
                  .join(' ')}
              >
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={rowKey(row)}
              onClick={onRowClick ? () => onRowClick(row) : undefined}
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={[column.className, column.align === 'right' ? 'right' : '']
                    .filter(Boolean)
                    .join(' ')}
                >
                  {column.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
