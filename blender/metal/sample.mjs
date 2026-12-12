// Discrete 24fps samples just inside each cut, and in the middle of every take.
import {readFileSync} from 'node:fs';
import {NARRATION} from '../../src/story/narration.js';
const script=readFileSync(new URL('../story.py',import.meta.url),'utf8');
const starts=[...script.matchAll(/^    (shot|follow)\(([\d.]+),/gm)]
  .map(([,fn,t])=>Math.round((fn==='shot'?+t:NARRATION[t].t0)*24)+1);
for(const [i,f] of starts.entries()){
  const end=(starts[i+1]??5953)-1;
  const middle=Math.round((f+end)/2);
  if(process.argv.includes('--middle')) console.log(middle);
  else console.log(f+4,middle,end-4);
}
