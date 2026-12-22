# Format
| Format | Cocok untuk | Vertex color | Rig + animasi |
|---|---|---|---|
| GLB | web, Godot, Unity (glTFast), Blender | ya | ya |
| FBX / USD (lewat Blender) | Unity, Unreal, DCC | perlu dicek | perlu dicek setelah konversi |
| OBJ+MTL | hampir semua | tidak | tidak |
| STL | 3D print (mm, Z-up) | tidak | tidak |
| PLY | vertex color | ya | tidak |

FBX/USD: `blender -b -P scripts/blender_convert.py -- output/hero.glb fbx usdc`
Warna gradasi dan AO ada di vertex color: di engine, pakai shader yang membaca vertex color.
Unity Humanoid / Unreal retarget: petakan tulang di editor lalu cek, belum diuji otomatis.
Tekstur bake: Blender > Smart UV Project dulu. Deformasi halus: retopo.

Root motion: tulang `root` membawa translasi maju (GLB). `export(..., root_motion=False)` = in-place. Unity: Apply Root Motion; Godot: root motion track = `root`; Unreal: root bone `root`. Belum diuji otomatis di engine.
Bind pose file = pose model (mis. T-pose); animasi sudah menurunkan lengan sendiri.
