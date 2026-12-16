interface EmptyStateProps {
  message: string
}

export function EmptyState({ message }: EmptyStateProps) {
  return (
    <div className="rounded-card border border-dashed border-control-line p-6 text-center text-ink-muted">
      <p>{message}</p>
    </div>
  )
}
