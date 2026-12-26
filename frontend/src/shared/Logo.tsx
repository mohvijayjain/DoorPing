export function Logo({ size = 30 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 30 30" aria-hidden="true">
      <path d="M5 28V12a10 9 0 0 1 20 0v16Z" fill="#f5b82e" />
      <path d="M10 28V13a5 5 0 0 1 10 0v15Z" fill="#5c1230" />
      <circle cx="17.2" cy="20" r="1.4" fill="#f5b82e" />
    </svg>
  );
}
