#!/usr/bin/env python3
"""只读抽检桃花源记的 MP4、M4A、SRT。使用 Python 3.9+、Node、ffprobe、ffmpeg。
在项目根执行，例
python3 blender/qa/check.py film --mix "$CACHE/mix" --ink --native
也可给出一组 mp4、srt 文件。目录默认只查主片和字幕稿。--shorts-only 单独检查两段竖屏试剪。
"""
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
import argparse, hashlib, json, math, os, re, struct, subprocess, sys

HERE=Path(__file__).resolve().parent
BAD=[]; WARN=[]
def fail(m): BAD.append(str(m)); print('  FAIL',m,flush=True)
def warn(m): WARN.append(str(m));print('  WARN',m,flush=True)
def need(ok,m):
    if not ok: raise ValueError(m)
def expected(title,actual,want):
    if actual==want:return
    if isinstance(actual,list) and isinstance(want,list):
        for i,(x,y) in enumerate(zip(actual,want),1):
            if x!=y:raise ValueError(f'{title} #{i}: {x!r} != {y!r}')
        raise ValueError(f'{title}: {len(actual)} != {len(want)}')
    raise ValueError(f'{title}: {actual!r} != {want!r}')
def run(*args,check_stderr=False):
    r=subprocess.run([str(a) for a in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    if r.returncode or (check_stderr and r.stderr):
        raise ValueError(f"{args[0]} {r.returncode} {r.stderr.decode(errors='replace')[:380]}")
    return r.stdout
def stamp(v):return int(math.floor(1000*float(v)+.5))
def srt(txt):
    rows=[]
    for i,block in enumerate(re.split(r'\n\s*\n',txt.strip().replace('\r','')),1):
        n,span,*words=block.splitlines()
        need(n==str(i) and len(words)>=1, f'SRT 序号或空白 #{i}')
        def stamp_ms(s):
            h,m,s,ms=map(int,re.fullmatch(r'(\d\d):([0-5]\d):([0-5]\d),(\d{3})',s).groups())
            return ((h*60+m)*60+s)*1000+ms
        a,b=map(stamp_ms,span.split(' --> '))
        need((rows[-1][1] if rows else 0)<=a<b<=248000,f'SRT 时间 #{i}')
        rows.append([a,b,''.join(words)])
    return rows
def sources():
    js="""import {CHAPTERS as C} from './src/story/chapters.js'
import {NARRATION as N,AUDIO as A} from './src/story/narration.js'
import {fileURLToPath} from 'node:url'
console.log(JSON.stringify([C.map(({name,orig})=>[name,orig]),N,fileURLToPath(A.src)]))"""
    C,N,reading=json.loads(run('node','--input-type=module','-e',js))
    need(len(C)==len(N)==28,'章节与旁白不一致')
    ms=[stamp(n['t0']) for n in N]+[248000]
    need(ms[0]==0 and ms==sorted(set(ms)),'章节顺序')
    chapter=[[ms[j],ms[j+1],name] for j,(name,orig) in enumerate(C)]
    web=(ROOT/'film/chapters.js').read_text()
    expected('网页章节',json.loads(re.search(r'const chapters = (\[.*?\]);',web,re.S)[1]),[[n['t0'],*c]for n,c in zip(N,C)])
    rows=srt((ROOT/'blender/lettering/reading.srt').read_text(encoding='utf-8-sig'))
    expected('网页逐句字幕',[[stamp(a),stamp(b),txt] for a,b,txt in json.loads(re.search(r'const captions = (\[.*?\]);',web,re.S)[1])],rows)
    need(len(rows)==40,'SRT 条数')
    sections=json.loads(re.search(r'const viewingSections = (\[.*?\]);',web,re.S)[1])
    menu=[[n['t0'],*c] for n,c in zip(N,C)]
    pasture=next(i for i,x in enumerate(menu) if x[1]=='平旷')
    menu[pasture][0]=next(start/1000 for start,end,txt in rows if txt.startswith('土地平旷'))
    menu.insert(pasture,[76,'田间归牧','间奏 · 牧童倒骑吹笛'])
    expected('网页的间奏与朗读定位',sections,menu)
    expected('SRT 原文',''.join(e[-1]for e in rows),''.join(t for _,t in C))
    # Derive timing independently from the text boundaries in the SRT.
    han=lambda t:sum(ch.isalpha() for ch in t)
    pos=0
    for k,((name,orig),n) in enumerate(zip(C,N)):
        marks=n['chars'];need(len(marks)==han(orig),name+' 逐字标记数量')
        line='';a=0
        while line!=orig:
            begin,end,words=rows[pos];pos+=1;line+=words
            need(orig.startswith(line),name+' 断句')
            b=a+han(words)
            expected(name+' 开始时间',begin,stamp(n['cue'][0] if a==0 else marks[a][0]))
            hold=stamp(n['cue'][1] if b==len(marks) else marks[b-1][1])+280
            expected(name+' 结束时间',end,min(hold,ms[k+1] if b==len(marks) else stamp(marks[b][0])))
            a=b
    ink=(ROOT/'film/ink.js').read_text()
    need((ROOT/'blender/lettering/player.js').read_text().strip() in ink,'网页书法引擎未同步')
    marks=read_marks(ink)
    need(len(marks)==47,'动画切换数')
    last=0;groups=defaultdict(str);count=0
    for idx,txt,start,end,spoken in marks:
        need(last<=start<spoken[0]<spoken[-1]<=end+1/24<=248+1/24 and spoken==sorted(spoken),txt+' 书法时间')
        need(len(spoken)==2*han(txt),txt+' 逐字数')
        need(rows[idx-1][0]-20<=stamp(spoken[0]) and stamp(spoken[-1])<=rows[idx-1][1]+20, txt+' 超出原句')
        last=end;groups[idx]+=txt;count+=len(spoken)//2
    expected('书法原文',[groups[i+1]for i in range(40)],[r[-1]for r in rows])
    need(count==320,'书法字数')
    print(f'  SOURCE 28 章 / 40 句 / 47 次入画 / {count} 字，逐句时间与标点相符')
    return chapter,rows,Path(reading)

def top_boxes(path):
    boxes=[];size=path.stat().st_size;i=0
    with path.open('rb') as f:
        while i<size:
            f.seek(i);n,t=struct.unpack('>I4s',f.read(8))
            if n==1:n=struct.unpack('>Q',f.read(8))[0]
            if not n:n=size-i
            need(n>=8 and i+n<=size,f'截断的 {t} atom')
            boxes.append(t);i+=n
    need(boxes.count(b'moov')==1 and b'mdat' in boxes,'moov/mdat')
    need(boxes.index(b'moov')<boxes.index(b'mdat'),'缺少 faststart')
def metadata(path):
    r=subprocess.run(['ffprobe','-v','error','-show_streams','-show_chapters','-show_format','-of','json',str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,check=True)
    if r.stderr:fail('ffprobe '+r.stderr.decode(errors='replace').strip()[:260])
    return json.loads(r.stdout)
def packets(path):
    # Demux only. Never decode the entire video or load mdat into memory.
    raw=run('ffprobe','-v','error','-show_entries','packet=stream_index,pts,dts,duration,size,pos,flags:packet_side_data=skip_samples,discard_padding','-of','json',path)
    d=defaultdict(list)
    for p in json.loads(raw)['packets']:d[p['stream_index']].append(p)
    return d
def stamp_packet(k,s):
    return round(k*Fraction(s['time_base'])*1000)
def data(f,p):
    f.seek(int(p['pos']));a=f.read(int(p['size']));need(len(a)==int(p['size']),'包截断');return a
def timed_text(f,pkt,s):
    out=[]
    for p in pkt:
        b=data(f,p)
        n=struct.unpack('>H',b[:2])[0]
        need(n<=len(b)-2,'截断的 mov_text')
        if n:
            out.append([stamp_packet(p['pts'],s),stamp_packet(p['pts']+p['duration'],s),b[2:2+n].decode('utf8').replace('\n','')])
    return out

def adigest(path,s,items):
    hz=int(s['sample_rate'])
    need(s['codec_name']=='aac' and s['profile']=='LC' and s['channels']==2 and s['time_base']==f'1/{hz}' and int(s['start_pts'])==0, 'AAC LC 立体声或起点异常')
    need(len(items)==int(s['nb_frames']),'AAC 包数量')
    checksum=hashlib.sha256()
    with path.open('rb') as f:
        total=0
        for i,p in enumerate(items):
            if i==0:
                skip=p.get('side_data_list',[{}])[0].get('skip_samples',0)
                need(p['pts']==-skip,'AAC 编码延迟')
                total=p['pts']
            need(p['pts']==p['dts']==total and p['duration']>0,f'AAC 时间中断，第 {i+1} 包')
            total+=p['duration']
            checksum.update(data(f,p))
    need(abs(total/hz-float(s['duration']))<.0011,'AAC 尾部时间')
    return checksum.hexdigest(),hz,skip,total,len(items)
@lru_cache(None)
def audref(path):
    info=metadata(path);a=next(x for x in info['streams'] if x['codec_type']=='audio')
    return adigest(path,a,packets(path)[a['index']])

def read_marks(ink):
    return json.loads(re.search(r'const lines = (\[.*?\])\s*window\.WulingInk',ink,re.S)[1])

@lru_cache(None)
def mask(frame):
    rgba=run('node',ROOT/'blender/lettering/overlay.mjs',frame,1)
    need(len(rgba)==1280*288*4,'字图片幅')
    ids=[i for i,alpha in enumerate(rgba[3::4]) if alpha>225 and rgba[4*i]>180 and 9*1280<=i<(288-9)*1280]
    need(len(ids)>130,'字幕字模稀疏')
    return ids
def decode(path,frame,filter):
    return run('ffmpeg','-v','error','-nostdin','-xerror','-threads','2','-ss',f'{max(0,(frame-1)/24-.001):.6f}','-i',path,'-map','0:v:0','-vf',filter,'-frames:v','1','-pix_fmt','gray','-threads','1','-f','rawvideo','-',check_stderr=True)
def lettering(path,clean,y):
    scores=[]
    marks=read_marks((ROOT/'film/ink.js').read_text())
    frames=[round((a+b)*12)+1 for idx,txt,a,b,spoken in marks]
    for frame in frames:
        ids=mask(frame)
        p=decode(path,frame,f'scale=1920:1080:flags=bilinear,crop=1280:288:320:{y},format=gray')
        need(len(p)==1280*288,'字幕区域无法读取')
        score=sum(2*p[i]-p[i-9*1280]-p[i+9*1280]for i in ids)/(2*len(ids))
        scores.append(round(score,1))
    print('  INK',len(scores),'段笔画亮度反差',min(scores),'至',max(scores),'最低帧',frames[scores.index(min(scores))],'净版' if clean else '入画版')
    if clean:need(max(scores)<25,'净版疑似已有硬字幕')
    else:need(min(scores)>25,'缺少书法字幕或位置不符')
def native(path,n,tracks):
    res=json.loads(run(os.environ.get('AVCHECK',HERE/'native'),path))
    need(res['playable'] and res['video']==[True] and abs(res['seconds']-n/24)<.001,'AVFoundation 时长或可播放标记')
    expected('AVFoundation 音轨',res['audio'],[True]+[False]*(tracks-1))
    if n==5952:
        expected('原生章节',res['chapters'],CH)
        expected('原生字幕开关',res['subtitles'],[False])
    print('  AVF',len(res['chapters']),'章',res['audioNames'],'首包解码',res['decodable'])
    if not all(res['decodable']):warn('AVFoundation 解码器不可用，须在普通宿主内用 native 复检')

def check_movie(path):
    base=path.stem
    if path.suffix.lower()=='.srt':
        expected('同名 SRT',srt(path.read_text(encoding='utf-8-sig')),CUES);print('  SRT 40 句逐毫秒一致');return
    reel=next((name for name in ('jiquan','xichun') if name in base),'main')
    main=reel=='main'
    width,height,n={'main':(1920,1080,5952),'jiquan':(1080,1920,288),'xichun':(1080,1920,432)}[reel]
    if main and '720p' in base:width,height=1280,720
    if args.proxy:width,height=(896,504) if main else (504,896)
    top_boxes(path)
    info=metadata(path)
    streams=defaultdict(list)
    for s in info['streams']:
        if s['codec_type']=='video' and s['disposition'].get('attached_pic'):
            need(s['codec_name']=='mjpeg' and s['width']*9==s['height']*16,'内嵌封面格式错误')
            print('  COVER',s['width'],s['height'],'JPEG')
            continue
        streams[s['codec_type']].append(s)
    expected('视频轨道数',len(streams['video']),1)
    v=streams['video'][0]
    expected('尺寸',[v['width'],v['height']],[width,height])
    expected('视频格式',[v['codec_name'],v['codec_tag_string'],v['pix_fmt']],['h264','avc1','yuv420p'])
    need(v.get('field_order','progressive')=='progressive' and v.get('sample_aspect_ratio','1:1') in ('1:1','N/A'),'隔行或像素比例异常')
    need(all(not x.get('rotation') for x in v.get('side_data_list',[])),'意外旋转')
    need(v['r_frame_rate']==v['avg_frame_rate']=='24/1' and int(v['nb_frames'])==n,'24 fps / 帧数')
    need(int(v['start_pts'])==0 and int(v['duration_ts'])*Fraction(v['time_base'])==n/24 and abs(float(info['format']['duration'])-n/24)<.001,'起点或总时长')
    if v.get('level',0)>42:warn('AVC level '+str(v['level']/10)+'，老设备兼容性请另测')
    if not (v.get('color_range')=='tv' and all(v.get(x)=='bt709' for x in ('color_space','color_primaries','color_transfer'))):warn('BT.709 色彩标记不全')
    pkt=packets(path);video=pkt[v['index']];step=Fraction(1,24)/Fraction(v['time_base'])
    need(len(video)==n and step.denominator==1,'视频包数或时间基错误')
    step=int(step)
    need(sorted(p['pts'] for p in video)==list(range(0,n*step,step)),'视频 PTS 不连续、缺失或重复')
    dts=video[0]['dts']
    need(all(p['dts']==dts+i*step and p['duration']==step and int(p['size'])>0 and 'C' not in p['flags'] for i,p in enumerate(video)), '视频 DTS 中断、包长不符或损坏')
    keys=[p['pts']//step for p in video if 'K' in p['flags']]
    need(keys and keys[0]==0,'首帧无法随机访问')
    gop=max(b-a for a,b in zip(keys,keys[1:]+[n]))
    if gop>48:warn(f'最长 GOP {gop} 帧')
    print(f'  VIDEO {width}×{height}, {n} 帧, {n/24:g}s @24, PTS/DTS 连续, GOP ≤{gop}')
    audio=streams['audio']
    expected('AAC 轨道数',len(audio),2 if main and not args.legacy else 1)
    for i,s in enumerate(audio):
        original=main and i==len(audio)-1
        if main:expected('音轨语言',s.get('tags',{}).get('language'),'zho')
        expected('默认音轨',s['disposition']['default'],int(i==0))
        digest=adigest(path,s,pkt[s['index']])
        hash_,rate,skip,total,blocks=digest
        need(rate==(44100 if original else 48000),'AAC 采样率异常')
        need((abs(total/rate-247.99)<.0011 if original else total==rate*(n//24)), 'AAC 长度异常')
        src=READING if original else args.ambient if main and args.ambient else args.mix/('ambient.m4a' if main else reel+'.m4a') if args.mix else None
        if src is None:warn(f'未提供音轨 {i} 参照 M4A，不能验证混音来源')
        else:expected(f'音轨 {i} 与 {src} 的 SHA256 / 时间戳 / 预滚',digest,audref(src))
        print(f"  AAC {i} {rate} Hz, {blocks} 包, 前置 {skip} 采样, {total/rate:.6f}s, {hash_[:16]}{' 与参照一致' if src else ''}")
    if main:
        expected('MP4 章节',[[stamp(c['start_time']),stamp(c['end_time']),c['tags']['title']] for c in info['chapters']],CH)
        expected('字幕数',len(streams['subtitle']),1)
        sub=streams['subtitle'][0]
        need(sub['codec_name']=='mov_text' and sub.get('tags',{}).get('language')=='zho' and not (sub['disposition']['default'] or sub['disposition']['forced']),'软字幕须为默认关闭的简中 mov_text')
        with path.open('rb') as f:expected('逐包 MP4 字幕',timed_text(f,pkt[sub['index']],sub),CUES)
        print('  TEXT 28 章节，40 句内封原文与 SRT 毫秒一致，默认关闭')
    else:
        need(not info['chapters'] and not streams['subtitle'],'竖版混入主片章节或字幕')
    if args.native:native(path,n,len(audio))
    if not args.no_decode:
        for f in [1,max(1,n//2),n]:
            need(len(decode(path,f,'scale=96:54:flags=fast_bilinear,format=gray'))==96*54,f'第 {f} 帧解码失败')
        for i in range(len(audio)):
            raw=run('ffmpeg','-v','error','-nostdin','-xerror','-ss',str(n/48),'-i',path,'-map',f'0:a:{i}','-t','0.25','-ac','1','-ar','8000','-f','s16le','-',check_stderr=True)
            need(len(raw)>=3900 and any(raw),'AAC 中段抽样无法解码或静音')
        print('  DECODE FFmpeg 首、中、末帧及 AAC 中段样本通过')
    if args.ink and main:
        lettering(path,args.legacy or args.proxy or 'clean' in base,742 if 'tingyu' in base else 792)
def cache(base):
    # Read the published timing functions without ever loading the multi-GB project.
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(ROOT/'blender'))
    import vertical
    def ints(name):return list(map(int,(base/(name+'.txt')).read_text().split()))
    cuts=ints('cuts')
    painted=2116 not in cuts
    rows=run(os.environ.get('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender'),'-b','--disable-autoexec','--factory-startup','-t','1','--python-exit-code','1','-P',HERE/'timecheck.py','--','petal' if painted else 'real').decode()
    main=json.loads(next(row[6:] for row in rows.splitlines() if row.startswith('TAKES ')))
    expected('主片切点',cuts,[row[1] for row in main])
    for m in CH:
        f=round(m[0]*24/1000)+1
        if m[0]==107470 and not painted:f=2571  # editorial lead-in to courtyard
        need(f in cuts, '未找到章节 '+m[2])
    def cameras(fn,rows):
        raw=list(struct.iter_unpack('<32f',(base/fn).read_bytes()))
        need(len(raw)==5952,fn+' 时间轴长度')
        for name,a,b,lens,aperture,angle in rows:
            for f in range(a,b+1):
                q=raw[f-1]
                need(all(math.isfinite(v)for v in q) and q[7]>.02 and abs(sum(x*x for x in q[4:7])-1)<.0002 and
                     abs(q[3]-lens)<.001 and abs(q[11]-aperture)<.001 and abs(q[27]-angle)<.001,
                     f'{fn} {name} F{f} 焦距、距离、快门、方向或光圈异常，疑有预览帧 {q[:12]}')
    portrait=[[name,a,b,lens,ap,angle]for name,a,b,*_,lens,ap,angle in vertical.lenses()]
    cameras('cameras.bin',main)
    cameras('portrait-cameras.bin',portrait)
    expected('独立机位入出点',ints('portrait-cuts'),sorted({v for _,a,b,*_ in portrait for v in (a,b+1)}))
    starts={'main':list(range(1,5953))}
    for reel,prefix,n in [('jiquan','鸡犬',288),('xichun','溪春',432)]:
        starts[reel]=ints(reel)
        expected(reel+' 独立帧序',starts[reel],[f for txt,a,b,*_ in portrait if txt.startswith(prefix) for f in range(a,b+1)])
        expected(reel+' 长度',len(starts[reel]),n)
    expected('牧归蹄音',ints('pasture'),list(range(1759,2017,11)))
    impacts=sorted((f,strength) for x,y,strength,f in struct.iter_unpack('<4f',(base/'impacts.bin').read_bytes()))
    expected('鱼与蛙入水',[int(f)for f,k in impacts if not 2694<=f<2858],[239,251,2143,2155,2240])
    expected('耕牛水花',[sum(1 for f,k in impacts if 2694<=f<2858 and (k>.32)==g) for g in [True,False]],[13,8])
    import ast
    def setting(rel,name):
        tree=ast.parse((ROOT/'blender'/rel).read_text())
        return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(getattr(x,'id','')==name for x in n.targets))
    expected('短笛换指',list(setting('herdboy.py','_PITCHES')),[(f,{74:6,76:5,79:3,81:2}[note]) for notes,end in setting('foley/reed.py','PHRASES') for f,note in notes])
    print(f'  CACHE {len(main)} 主镜 + {len(portrait)} 竖镜，逐帧相机、蹄落和水花时间通过')
    if args.mix and (args.mix/'sound-cues.json').exists():
        cue=json.loads((args.mix/'sound-cues.json').read_text())
        join=[]
        def match(reel,clip,frame,advance):
            t=starts[reel].index(frame)/24-advance
            delta=min([abs(p['at']-t) for p in cue if p['track']==reel and p['clip']==clip]+[100])
            need(delta<.00002,f'拟音 {reel} {clip} F{frame} 未在预期位置 {t:.5f}')
            join.append(delta)
        for r in ['main','xichun']:
            for name,f,d in [('breach',239,.12),('splash',251,.10),('plop',2240,.09),('birds',2551,.83),('cricket',4329,0)]:match(r,name,f,d)
        for r in ['main','jiquan']:
            for name,f,d in [('flutter',2631,.537),('flutter',2655,.683),('bark',2644,.059),('bark_b',4506,.11),('rooster',4568,.46/(1 if r=='main' else 1.124))]:match(r,name,f,d)
        for i,f in enumerate(ints('pasture')):
            match('main','peck',f,.009)
            match('main','hoof-'+str(i),f,.003)
        match('main','reed',setting('foley/reed.py','START'),0)
        for i,(f,k) in enumerate((p for p in impacts if 2694<=p[0]<2858 and p[1]>.32)):
            is_b=i%3!=1
            match('main','oar_b' if is_b else 'oar',f,(.144 if is_b else .192)/[.736,.848,.801,.68,.751,.878,.726][i%7])
        print(f'  CUES {len(join)} 处重点事件入点与帧表吻合，最大舍入差 {max(join)*1000:.4f}ms')
    if args.shots:
        clock=lambda n: f"{n//1440:02}:{(n%1440)/24:06.3f}"
        expected_rows=[]
        for j,(name,a,b,mm,ap,angle) in enumerate(main,1):expected_rows.append([f'{j:02}',name,clock(a-1),f'{a}–{b}',f'{mm:g} mm',f'f/{ap:g}',f'{angle:g}°'])
        pos=defaultdict(int)
        for j,(name,a,b,mm,ap,angle) in enumerate(portrait,1):
            expected_rows.append([f'竖 {j:02} · '+name,clock(pos[name[:2]]),f'{a}–{b}',f'{mm:g} mm',f'f/{ap:g}',f'{angle:g}°'])
            pos[name[:2]]+=b-a+1
        actual=[[s.strip()for s in row.strip('|').split('|')]for row in args.shots.read_text().splitlines() if row.startswith('|') and ' mm' in row]
        expected('镜头表',actual,expected_rows)
        print('  SHOTS 分镜表逐镜核对完成')

def stems(base):
    from array import array
    if args.ambient and (args.ambient.parent/'rain-cues.json').exists() and base:
        def clear(path):
            return run('ffmpeg','-nostdin','-v','error','-ss','84','-i',path,
                       '-t','48.12','-map','0:a:0','-c:a','pcm_s24le','-f','hash','-hash','sha256','-').decode().strip()
        expected('听雨晴天段',clear(args.ambient.parent/'effects.flac'),clear(base/'effects.flac'))
        print('  RAIN 84.00–132.12 秒晴天段与干声 FLAC 逐样本一致')
    @lru_cache(None)
    def windows(path):
        # Input seeking can skip up to an entire AAC packet. Decode through
        # the encoder delay once and keep only short, fixed-size windows.
        idx=[int(t*12.5)for t in times]
        marks='+'.join('between(n,'+str(a)+','+str(a+7)+')' for a in idx)
        chain=f"aformat=sample_fmts=fltp,pan=mono|c0=0.5*c0+0.5*c1,aresample=12000,asetnsamples=n=960,aselect='{marks}'"
        raw=run('ffmpeg','-nostdin','-v','error','-threads','1','-i',path,
            '-map','0:a:0','-af',chain,'-f','f32le','-',check_stderr=True)
        need(len(raw)==len(idx)*7680*4, str(path)+' 采样窗口长度')
        frames=array('f',raw)
        return {t:frames[7680*i:7680*(i+1)] for i,t in enumerate(times)}
    def compare(track,src,t,voice):
        mix=windows(track)[t]
        fx=windows(src)[t]
        src_=[a+b for a,b in zip(fx,windows(READING)[t])] if voice else fx
        signal=sum(x*x for x in src_)
        residual=sum((x-y)**2 for x,y in zip(mix,src_))
        need(signal>1e-10,f'{track} {t}s 参考静音')
        return 10*math.log10(signal/max(1e-14,residual))
    for reel,times in [('main',[7.12,44.25,78.08,110.2,167.6,220.31,241.45]),('jiquan',[.72,3.32,10.2]),('xichun',[1.43,11.9,16.32])]:
        if (args.shorts_only and reel=='main') or (args.main_only and reel!='main'):continue
        main=reel=='main'
        track=(args.ambient or base/'ambient.m4a') if main else base/(reel+'.m4a')
        stem=track.parent/('effects.flac' if main else reel+'.flac')
        a=metadata(stem)['streams'][0]
        need(a['codec_name']=='flac' and a['sample_rate']=='48000' and a['channels']==2 and int(a['duration_ts'])==48000*{'main':248,'jiquan':12,'xichun':18}[reel],str(stem)+' FLAC 时间轴')
        ratios=[round(compare(track,stem,t,main),1)for t in times]
        print('  STEM',reel,'参考合成与 AAC 残差信噪比 dB',ratios)
        need(min(ratios)>12,reel+' 混音与无损分轨时序、增益或版本不匹配')

def go(label,func,*a):
    print(label,flush=True)
    try:func(*a)
    except Exception as err:fail(f'{label}: {err}')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('files',nargs='*',type=Path)
    cli.add_argument('--root',type=Path,default=Path.cwd())
    cli.add_argument('--title',default='taohuayuan')
    cli.add_argument('--main-only',action='store_true')
    cli.add_argument('--shorts-only',action='store_true')
    cli.add_argument('--legacy',action='store_true',help='初版只有一条原录音')
    cli.add_argument('--proxy',action='store_true',help='旧 runtime 预览版')
    cli.add_argument('--mix',type=Path,help='有 ambient.m4a、jiquan.m4a、xichun.m4a 的目录')
    cli.add_argument('--ambient',type=Path,help='优先用于主片的混音 M4A，如听雨')
    cli.add_argument('--cache',type=Path,help='检查完整 Blender Metal 导出缓存')
    cli.add_argument('--shots',type=Path,help='将镜头表与缓存比对')
    cli.add_argument('--native',action='store_true',help='检查 macOS 本地解码和 QuickTime 章节')
    cli.add_argument('--ink',action='store_true',help='按 47 次入画分别抽查字模反差，区分烧录与净版')
    cli.add_argument('--stems',action='store_true',help='抽查分轨与混音')
    cli.add_argument('--no-decode',action='store_true')
    args=cli.parse_args()
    ROOT=args.root.resolve()
    files=[]
    for item in args.files:
        if not item.is_dir():files.append(item.resolve());continue
        if not args.shorts_only:
            srt_file=item/(args.title+'.srt')
            if srt_file.is_file():files.append(srt_file.resolve())
            files.append((item/(args.title+'.mp4')).resolve())
        if args.shorts_only:
            files.extend((item/(r+'-vertical.mp4')).resolve() for r in ('jiquan','xichun'))
    for k in ['cache','mix','ambient','shots']:
        if getattr(args,k):setattr(args,k,getattr(args,k).resolve())
    os.chdir(ROOT)
    CH,CUES,READING=sources()
    if args.stems and not args.mix and not (args.ambient and args.main_only):cli.error('--stems 需要 --mix，或 --ambient 和 --main-only')
    if args.stems:go('STEMS',stems,args.mix)
    if args.cache:go('CACHE '+str(args.cache),cache,args.cache)
    for path in files:go(str(path),check_movie,path)
    print(f'检查 {len(files)} 份文件，{len(BAD)} 项失败，{len(WARN)} 条提示。仅抽解媒体样本，未人工判定动作、听感、发音或逐帧内容。')
    sys.exit(1 if BAD else 0)
