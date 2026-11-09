import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

/* Fuentes autoalojadas (sin Google Fonts): Antonio 400 · Manrope 400/500/600. */
import '@fontsource/antonio/400.css';
import '@fontsource/manrope/400.css';
import '@fontsource/manrope/500.css';
import '@fontsource/manrope/600.css';

import './styles/tokens.css';
import './styles/components.css';
import './styles/ajustes.css';

import App from './App';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
