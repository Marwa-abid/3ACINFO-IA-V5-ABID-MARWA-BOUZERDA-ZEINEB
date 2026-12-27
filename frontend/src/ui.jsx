export const mad = (v) => `${Math.round(v || 0).toLocaleString('fr-FR')} MAD`;

export const Plane = ({ className = '' }) => (
  <svg className={className} viewBox="0 0 120 60" aria-hidden="true">
    <defs>
      <linearGradient id="mz-wing" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor="#ffffff" />
        <stop offset="100%" stopColor="#bae6fd" />
      </linearGradient>
    </defs>
    <path
      fill="url(#mz-wing)"
      stroke="#0284c7"
      strokeWidth="2.2"
      strokeLinejoin="round"
      d="M8 32q0-8 14-8h24L62 4h10l-8 20h30q20 2 20 9t-20 8H64l8 16H62L46 41H24L12 38 4 18h10l10 12z"
    />
    <path
      stroke="#38bdf8"
      strokeWidth="3.5"
      strokeLinecap="round"
      strokeDasharray="2 8"
      d="M46 32h44"
    />
  </svg>
);

export const BrandMark = ({ className = 'logo' }) => (
  <img className={className} src="/design/logo.svg" alt="" />
);

export const State = ({ q, empty }) => {
  if (q.error) return <p className="err" role="alert">{q.error}</p>;
  if (q.loading) {
    return (
      <div className="loading-row" role="status" aria-label="Chargement">
        <Plane className="loader" />
        <span>Chargement en cours…</span>
      </div>
    );
  }
  if (q.data?.length === 0) return <p className="empty-state">{empty}</p>;
  return null;
};
