import ripples from './ripples.wgsl?raw';
import rain from './rain.wgsl?raw';
import library from './palette.wgsl?raw';

// The shared studio library uses only typed parameters, local values and
// ordinary vector arithmetic. Here both drivers get the same colour model.
const raw=ripples+'\n'+rain+'\n'+library;
const typed = /(\w+):\s*(\w+)/g;
export const palette = raw;
export const glPalette = raw
  .replace(/fn\s+(\w+)\(([^)]*)\)\s*->\s*(\w+)\s*\{/g,
    (_,name,args,type)=>type+' '+name+'('+args.replace(typed,'$2 $1')+'){')
  .replace(/\b(?:var|let) (\w+): (\w+) =/g,'$2 $1 =')
  .replace(/\bvec(\d)f\b/g,'vec$1').replace(/\bf32\b/g,'float').replace(/\bi32\b/g,'int')
  .replaceAll('u.eye.w','time').replaceAll('u.eye','eye')
  .replaceAll('u.weather','weather').replaceAll('u.soles','soles')
  .replaceAll('u.light','light').replaceAll('u.sun','sun');
