// The preview serves the same release folder as Pages, including audio ranges.
import {preview} from 'vite';
const port = Number(process.argv[2] || 4178);
const server = await preview({
  appType: 'mpa',
  preview: {host:'127.0.0.1', port, strictPort:true, headers:{'Cache-Control':'no-cache'}}
});
server.printUrls();
