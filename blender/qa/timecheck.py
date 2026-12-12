"""Read-only. Blender -b -t 1 --factory-startup -P blender/qa/timecheck.py [-- petal]"""
import sys,json,bpy
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'blender'))
import story
style='petal' in sys.argv
shots=story.shots(style,not style,True)
result=[]
for i,(sec,name,p,q,a,b,lens,aperture) in enumerate(shots):
    start=story.frame(sec)
    stop=story.frame(shots[i+1][0])-1 if i+1<len(shots) else 5952
    angle=94 if name=='池畔' and not style else story.SHUTTER.get(name,162.)
    if style:
        # petal_world.finish adjusts the main aperture after setting keys.
        if name in ('忆先世','甚异之','叹惋','问讯','具答之','黄发垂髫'):
            aperture=max(1.46,aperture*.61)
        elif name in ('桃蕊','余韵','枝头黄腹山雀','泽蛙','促织'):
            aperture=max(2.64,aperture*.71)
        elif name in ('逢林','捕鱼','桃源全景','豁然开朗','四山环抱'):
            aperture=aperture*.69
        else:aperture=max(1.68,aperture*.78)
    result.append([name,start,stop,lens,aperture,angle])
print('TAKES',json.dumps(result,ensure_ascii=False))
