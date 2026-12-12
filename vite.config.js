import { defineConfig } from 'vite';
// Relative assets work on both a project subpath and the preview server.
export default defineConfig({
  base: './',
  appType: 'mpa',
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 2000,
    assetsInlineLimit: 0,
    rolldownOptions: {
      input: ['index.html', 'legacy/index.html', 'legacy/v1/index.html',
        'legacy/first/index.html', 'legacy/seasons/index.html'],
      output: {
        codeSplitting: { groups: [{ name: 'three', test: /[\\/]node_modules[\\/]three[\\/]/ }] },
      },
    },
  },
  server: {
    host: '127.0.0.1', port: 5178,
    fs: { deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**',
      '**/*.{mp4,mkv,mov,m4v,webm,avi,mpg,mpeg,m3u8,ogv,m4s,flv,blend,blend1}',
      '**/film/classic/**', '**/film/初版/**'] },
  },
});
