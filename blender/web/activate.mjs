// Install hashed scene chunks first. Switch to the new manifest last so
// another tab opening the player during an export still sees a complete cut.
import {constants,copyFileSync,existsSync,mkdirSync,readFileSync,renameSync,writeFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {createHash} from 'node:crypto'
import {gunzipSync} from 'node:zlib'
import {fileURLToPath} from 'node:url'

const [, ,source,edition,target]=process.argv
if(!source||!['real','petal'].includes(edition))
  throw Error('usage: node blender/web/activate.mjs <book directory> real|petal [publication folder]')
const input=resolve(source)
const out=resolve(target||fileURLToPath(new URL('../../film/scene/',import.meta.url)))
mkdirSync(out,{recursive:true})
const text=readFileSync(join(input,'manifest.js'),'utf8')
const table=JSON.parse(text.trim().replace(/^window\.WulingManifest=/,'').replace(/;$/,''))
const categories=['world','textures','geometry','tracks']
if(Object.keys(table).length!==4||categories.some(key=>!table[key]?.length))
  throw Error('Incomplete model, textures or motion data')
let count=0,bytes=0
function check(path,filename,length,digest){
  const line=readFileSync(path,'utf8').trim(),head='window.WulingData("'+filename+'","'
  if(!line.startsWith(head)||!line.endsWith('");'))throw Error(filename+' is not a scene pack')
  const data=Buffer.from(line.slice(head.length,-3),'base64')
  if(createHash('sha256').update(data).digest('hex').slice(0,14)!==digest||
    gunzipSync(data,{maxOutputLength:4194304}).length!==length)
    throw Error(filename+' has a bad checksum or length')
  return line.length+1
}
for(const key of categories){
  for(const [i,[name,len]] of table[key].entries()){
    const digest=name.match(new RegExp('^'+key+'-'+i+'-([a-f0-9]{14})\\.js$'))?.[1]
    if(!digest||!Number.isSafeInteger(len)||len<1||len>4194304)throw Error('Bad pack name or size')
    const from=join(input,name),to=join(out,name)
    bytes+=check(from,name,len,digest)
    if(!existsSync(to)){
      const part=to+'.'+process.pid+'.partial'
      copyFileSync(from,part,constants.COPYFILE_FICLONE)
      renameSync(part,to)
    }else if(from!==to)check(to,name,len,digest)
    count++
  }
}
const last=join(out,edition==='petal'?'spring.js':'manifest.js')
writeFileSync(last+'.'+process.pid,text)
renameSync(last+'.'+process.pid,last)
console.log(edition,count,'packs verified,',Math.round(bytes/1e6),'MB',last)
