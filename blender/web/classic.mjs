// The light tour is a single local document. Inline ES modules don't need
// permission to fetch sibling files from a file:// origin.
import {build} from 'vite';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
const directory='film/classic';
mkdirSync(directory,{recursive:true});
const results=await build({configFile:false,base:'./',build:{write:false,lib:{
 entry:'src/main.js',formats:['es'],fileName:()=> 'world.js'
},target:'es2022',sourcemap:false,chunkSizeWarningLimit:12000,minify:true}});
const js=[results].flat().flatMap(r=>r.output).filter(o=>o.type==='chunk');
if(js.length!==1 || js[0].imports.length)throw Error('漫游脚本必须完整内联');
const style=readFileSync('src/ui/style.css','utf8');
const html=readFileSync('legacy/v1/index.html','utf8')
 .replace('<link rel="stylesheet" href="../../src/ui/style.css">',()=>'<style>'+style+'</style>')
 .replace(/<script>\s*\/\/ index.html opened[\s\S]*?<\/script>/,'')
 .replace('<script type="module" src="../../src/main.js"></script>',()=>
    '<script type="module">'+js[0].code.replaceAll('</script','<\\/script')+'</script>')
 .replaceAll('class="shelf', 'hidden class="shelf')
 .replace('<title>桃源 · 豁然开朗</title>','<title>桃源 · 轻量漫游</title>');
writeFileSync(directory+'/index.html',html);
