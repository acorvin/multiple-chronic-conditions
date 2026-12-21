import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

// Relative base so the built page works from any path. docs/ holds study documents,
// so the build goes to dist/.
export default defineConfig({
  base: './',
  plugins: [svelte()],
  // node_modules is shared with a sibling study, so the dev server may read one level up.
  server: { fs: { allow: ['..'] } },
  build: { outDir: 'dist', emptyOutDir: true },
});
