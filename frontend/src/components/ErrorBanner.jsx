export default function ErrorBanner({ error, onRetry }) {
  if (!error) return null;
  const message = typeof error === "string" ? error : error.message || "Something went wrong.";
  return (
    <div className="notice error row" role="alert" style={{ justifyContent: "space-between" }}>
      <span>{message}</span>
      {onRetry ? (
        <button className="btn small" onClick={onRetry}>
          Retry
        </button>
      ) : null}
    </div>
  );
}
