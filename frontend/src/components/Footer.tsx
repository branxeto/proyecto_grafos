/* Pie de página obligatorio (atribuciones). */
export default function Footer() {
  return (
    <footer className="ro-footer" style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)' }}>
      <div className="ro-footer-in">
        <svg
          className="ro-mark"
          viewBox="0 0 48 48"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path
            d="M9 37C17 45 23 33 29 35S43 27 39 13"
            strokeOpacity=".35"
            strokeDasharray="2.2 3.6"
          />
          <circle cx="9" cy="37" r="4.2" fill="currentColor" stroke="none" />
          <path d="M12.4 33.6 32.6 13.4" />
          <path d="M25.2 12.6h7.9v7.9" />
          <circle cx="39" cy="9" r="3.4" />
        </svg>
        <p>
          Proyecto académico UDP · Sin afiliación con The Walt Disney Company · Datos:{' '}
          <a href="https://themeparks.wiki" target="_blank" rel="noopener">
            themeparks.wiki
          </a>{' '}
          · Mapa derivado de{' '}
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">
            © OpenStreetMap contributors
          </a>{' '}
          (ODbL)
        </p>
      </div>
    </footer>
  );
}
