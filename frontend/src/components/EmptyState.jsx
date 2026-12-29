export default function EmptyState({ title, message, children }) {
  return (
    <div className="empty" data-testid="empty-state">
      <h3>{title}</h3>
      {message ? <p>{message}</p> : null}
      {children ? <div className="actions">{children}</div> : null}
    </div>
  );
}
