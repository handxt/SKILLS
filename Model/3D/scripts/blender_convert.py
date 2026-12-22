"""blender -b -P blender_convert.py -- model.glb fbx usdc"""
import os, sys, bpy
src, *formats = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))
base = os.path.splitext(os.path.abspath(src))[0]
for f in formats:
    if f == "fbx": bpy.ops.export_scene.fbx(filepath=base + ".fbx", add_leaf_bones=False)
    elif f.startswith("usd"): bpy.ops.wm.usd_export(filepath=base + "." + f)
    else: raise SystemExit("format tidak didukung: " + f)
