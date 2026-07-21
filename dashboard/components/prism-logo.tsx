export function PrismLogo({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <defs>
        <linearGradient id="prism-g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#7c3aed" />
          <stop offset="35%" stopColor="#4f46e5" />
          <stop offset="70%" stopColor="#06b6d4" />
          <stop offset="100%" stopColor="#10b981" />
        </linearGradient>
      </defs>
      {/* A triangular prism refracting an input beam into a spectrum. */}
      <path d="M24 6 L42 38 L6 38 Z" fill="url(#prism-g)" opacity="0.9" />
      <path d="M24 6 L24 38 L6 38 Z" fill="#ffffff" opacity="0.08" />
      <line x1="0" y1="22" x2="16" y2="22" stroke="#94a3b8" strokeWidth="2" />
      <line x1="30" y1="30" x2="48" y2="26" stroke="#10b981" strokeWidth="2" />
      <line x1="30" y1="30" x2="48" y2="32" stroke="#06b6d4" strokeWidth="2" />
      <line x1="30" y1="30" x2="48" y2="38" stroke="#f59e0b" strokeWidth="2" />
    </svg>
  );
}
