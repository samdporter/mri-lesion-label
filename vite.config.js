import { defineConfig } from 'vite';

export default defineConfig(({ mode }) => ({
  base: mode === 'demo' ? (process.env.PAGES_BASE || './') : '/',
  build: { target: 'es2022' }
}));
