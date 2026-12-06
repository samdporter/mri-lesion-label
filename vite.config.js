import { defineConfig } from 'vite';

export default defineConfig(({ mode }) => ({
  base: mode === 'demo' ? './' : '/',
  build: { target: 'es2022' }
}));
