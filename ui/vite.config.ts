import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// The browser only talks to this origin. Dev and preview servers forward API
// traffic to the FastAPI backend (ch17 API, host port 19017 by default).
const apiTarget = process.env.API_PROXY_TARGET ?? 'http://localhost:19017';

const apiRoutes = ['/v1', '/health', '/openapi.json', '/docs'];

const proxy = Object.fromEntries(
  apiRoutes.map((route) => [route, { target: apiTarget, changeOrigin: true, ws: false }]),
);

export default defineConfig({
  plugins: [react()],
  server: { port: 18017, proxy },
  preview: { port: 18017, proxy },
  test: {
    environment: 'jsdom',
    setupFiles: ['src/test/setup.ts'],
    include: ['src/**/*.test.ts', 'src/**/*.test.tsx'],
  },
});
