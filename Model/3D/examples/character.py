"""Karakter game modular, bind pose T-pose, tangan 5 jari, rig + root motion.
   python examples/character.py output [target_tris]
Pola yang harus ditiru: base_body() -> pakaian shell -> humanoid() -> animate() -> audit() -> render."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from mesh3d import Model
from humanoid import base_body

m = Model("hero")

# ---------- 1. Badan ber-volume + tangan berjari (T-pose tegak, dewasa 7.5 kepala) ----------
b, joints, info = base_body(m, height=1.75, heads=7.5, pose="T", hands="relaxed")
chin, h = info["chin"], info["head_h"]

# ---------- 2. Wajah & rambut (menempel kaku di tulang kepala) ----------
f = m.part("face", res=.0025, smooth=1, detail=1.2, rigid="head", mat="eye_white")
f.add("ellipsoid", (.036, 1.640, .082), (.013, .015, .008), mirror=True, k=0)
f.add("ellipsoid", (.036, 1.640, .088), (.0075, .011, .005), mat="eye_dark", mirror=True, k=0)
f.add("capsule", (.018, 1.675, .088), (.056, 1.672, .078), .0035, .003, mat="hair_brown", mirror=True, k=0)   # alis
f.add("capsule", (-.012, 1.585, .088), (.012, 1.585, .088), .003, mat="lips", k=.002)

def cap(p):
    p.add("ellipsoid", (0, chin + .60 * h, -.012), (.097, .108, .113), k=.008)
    p.add("ellipsoid", (0, chin + .50 * h, .075), (.085, .080, .06), sub=True, k=.012)       # buka wajah
hair = m.part("hair_short", slot="hair", res=.0055, rigid="head", mat="hair_brown", detail=1.1)
cap(hair)
for x, tip, y in [(-.05, -.07, 1.69), (-.018, -.04, 1.70), (.02, 0, 1.705), (.055, .06, 1.69)]:
    hair.add("capsule", (x, 1.755, .045), (tip, y, .092), .02, .004, k=.008)                # poni menyapu, tak rata
hair.rough(.0012, 90)
pony = m.part("hair_ponytail", slot="hair", default=False, res=.0055, rigid="head", mat="hair_black")
cap(pony)
pony.add("capsule", (0, 1.72, -.09), (.01, 1.64, -.14), .032, .026, k=.015)
pony.add("capsule", (.01, 1.64, -.14), (.02, 1.50, -.12), .026, .006, k=.015)

# ---------- 3. Pakaian: kulit tipis di atas badan (shell) ----------
tee = m.part("tshirt", slot="top", res=.0055, shell=b, offset=.012, mat="cloth_blue")
tee.region("rbox", (0, 1.24, 0), (.20, .28, .17), .03)
tee.region("capsule", (.15, 1.423, 0), (.40, 1.423, 0), .085, .062, mirror=True)         # lengan pendek
tee.region("sphere", (0, 1.52, .015), .075, sub=True)
tee.folds((0, 1.0, .1), (0, 1, 0), .09, .003)

jk = m.part("jacket", slot="top", default=False, res=.0055, shell=b, offset=.020, mat="leather")
jk.region("rbox", (0, 1.22, 0), (.21, .30, .18), .03)
jk.region("capsule", (.15, 1.423, 0), (.62, 1.423, 0), .09, .052, mirror=True)           # lengan panjang
jk.region("sphere", (0, 1.53, .02), .08, sub=True)
jk.add("capsule", (0, 1.50, .125), (0, .98, .135), .004, mat="steel", k=.002)            # resleting

pants = m.part("pants", slot="bottom", res=.0055, shell=b, offset=.008, mat="denim")
pants.region("rbox", (0, .91, -.01), (.23, .20, .20), .03)       # sampai bokong (belakang)
pants.region("capsule", (.088, .93, 0), (.09, .50, .008), .14, .10, mirror=True)
pants.region("capsule", (.09, .50, .008), (.086, .12, -.004), .10, .08, mirror=True)  # region >= badan + offset
pants.folds((.09, .52, .05), (0, 1, 0), .09, .003, mirror=True)

shoes = m.part("shoes", res=.0055, mat="leather", detail=.9)
shoes.add("ellipsoid", (.088, .047, .068), (.054, .046, .140), mirror=True, k=.01)
shoes.add("capsule", (.088, .06, -.004), (.088, .13, -.004), .047, .04, mirror=True, k=.02)
shoes.add("rbox", (.088, .012, .06), (.056, .014, .14), .008, mat="rubber", mirror=True, k=.004)
shoes.add("rbox", (0, -.03, .05), (.4, .03, .4), .001, sub=True, k=0)

# ---------- 4. Warna (gratis triangle) ----------
m.paint(b, (.045, 1.60, .085), .03, (1, .68, .66), .6, mirror=True)       # pipi
m.paint(shoes, (.09, .0, .09), .15, (.55, .48, .4), .8, mirror=True)      # debu sepatu

# ---------- 5. Rig + animasi (rig menyesuaikan bind pose T otomatis) ----------
m.humanoid(joints)
m.animate()

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "output"
    m.build(sys.argv[2] if len(sys.argv) > 2 else "pc_game")
    print(m.validate())
    m.audit("realistic")                       # WAJIB: tidak boleh ada peringatan GEPENG / tangan
    m.check_motion()                           # WAJIB: slide kaki kecil, tidak menembus lantai
    print(len(m.export(out, ("glb", "obj"))), "file tersimpan")
    m.render(os.path.join(out, "preview.png"))
    m.render(os.path.join(out, "preview_varian.png"), wear=("jacket", "hair_ponytail"))
    m.render(os.path.join(out, "closeup_tangan.png"), size=420, zoom=(joints["wrist"], .13), views=(0, -90))
    m.render(os.path.join(out, "closeup_kepala.png"), size=420, zoom=((0, 1.62, 0), .16), views=(0, -35, -90))
    for a, v in (("idle", 0), ("walk", -90), ("run", -90), ("attack", -50)):
        m.render(os.path.join(out, f"anim_{a}.png"), anim=a, size=300, view=v)
