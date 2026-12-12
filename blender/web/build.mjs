import {build} from 'vite';
const filename=process.argv.includes('--preview')?'trial.js':'wuling.js';
await build({configFile:false,base:'./',build:{emptyOutDir:false,outDir:'film/runtime',lib:{
 entry:'src/live/main.js',name:'Wuling',formats:['iife'],fileName:()=> filename
},target:'es2022',minify:true,sourcemap:false}});
