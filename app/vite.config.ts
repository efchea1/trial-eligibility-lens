import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { staticSummary } from './static-summary.ts'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), staticSummary()],
})
