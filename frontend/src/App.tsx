/* Página completa = Main.dc.html: Hero (1) · Planificador (2) · Footer. */
import Footer from './components/Footer';
import Hero from './components/Hero';
import Planificador from './components/Planificador';

export default function App() {
  return (
    <main style={{ fontFamily: 'var(--font-body)', color: 'var(--cream)', background: 'var(--bg)' }}>
      <Hero />
      <Planificador />
      <Footer />
    </main>
  );
}
