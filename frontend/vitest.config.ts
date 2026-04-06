import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  test: {
    environment: 'happy-dom',
    setupFiles: ['./tests/setup.ts'],
    include: ['src/**/__tests__/*.test.{ts,js}', 'tests/**/*.test.{ts,js}'],
    globals: true,
  },
})