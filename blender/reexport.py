"""Bake an edited .blend to a new Metal cache without rebuilding the scene."""
import sys, argparse
from pathlib import Path
import bpy

here=Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here/'metal')]
from export import bake
import water

ap=argparse.ArgumentParser()
ap.add_argument('--metal',type=Path,required=True)
ap.add_argument('--review',type=Path)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.context.scene
s.frame_set(1)
# Wind is already evaluated analytically by the renderer. Remove these
# generated delta curves only in memory. This script never saves the file.
for ob in s.objects:
    if ob.get('forest_wind'):
        ob.modifiers['林地'].node_group.nodes['岭上风力'].outputs[0].default_value=0.
    if ob.get('wind_rig'):
        ob.animation_data_clear()
        ob.delta_rotation_euler=(0.,0.,0.)
if s.frame_start!=1 or s.frame_end!=5952 or s.render.fps!=24:
    raise ValueError('Re-export expects the 248-second narration timeline')
s.frame_set(1)
bake(args.metal,s,False,args.review)
