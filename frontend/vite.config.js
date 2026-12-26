import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tungi from './tungi.js';

export default defineConfig({
  plugins: [react()],
  css: { postcss: { plugins: [tungi()] } },
});
