/** Mark of the platform in the header. To change it, replace this drawing and
 * app/icon.svg, which the browser tab uses. */
export function Logo() {
  return (
    <svg viewBox="0 0 32 32" width="36" height="36" aria-hidden="true">
      <rect width="32" height="32" rx="7" className="brand-ground" />
      <path d="M16 3v7M16 22v7M10 10h12v12H10zM12.5 12.5l7 7" className="brand-line" />
    </svg>
  );
}
