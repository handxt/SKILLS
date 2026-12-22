"""Tangan anatomis: telapak + 5 jari (3 ruas) dengan proporsi nyata, dan data sendi untuk rig jari.
Semua ukuran relatif terhadap Lh = panjang tangan (pergelangan -> ujung jari tengah, jari lurus).
Dewasa Lh ~ 0.108 x tinggi badan (1.75 m -> 0.19 m).
Bingkai tangan: u = arah jari, n = normal telapak (arah jari menggenggam), s = ke sisi jempol.
T-pose sisi kiri: u=+X, n=-Y (telapak ke bawah), s=+Z (jempol ke depan)."""
import numpy as np

FINGERS = ("thumb", "index", "middle", "ring", "pinky")
# u,s = posisi sendi pangkal (knuckle); f = panjang relatif jari tengah; r = radius pangkal; b = pangkal metacarpal
DEF = {"index":  dict(u=.470, s=.175, f=.90, r=.047, b=.105),
       "middle": dict(u=.485, s=.060, f=1.00, r=.050, b=.036),
       "ring":   dict(u=.465, s=-.058, f=.92, r=.046, b=-.036),
       "pinky":  dict(u=.430, s=-.165, f=.74, r=.039, b=-.105)}
SEG = np.array([.475, .29, .235]) * .515            # panjang ruas jari tengah / Lh
THUMB_LEN = (.235, .17, .13); THUMB_R = (.062, .056, .050, .042)
# pose: curl per jari (mcp, pip, dip) derajat ke arah telapak, spread (derajat, + ke jempol)
POSES = {
 "open":    dict(c=dict(index=(0, 0, 0), middle=(0, 0, 0), ring=(0, 0, 0), pinky=(0, 0, 0)),
                 spread=dict(index=7, middle=0, ring=-5, pinky=-12),
                 thumb=dict(yaw=(48, 38, 30), pitch=(0, 0, 0))),
 "relaxed": dict(c=dict(index=(14, 22, 10), middle=(18, 28, 14), ring=(22, 31, 14), pinky=(26, 33, 14)),
                 spread=dict(index=7, middle=0, ring=-4, pinky=-10),
                 thumb=dict(yaw=(30, 20, 12), pitch=(18, 22, 26))),
 "grip":    dict(c=dict(index=(55, 75, 40), middle=(58, 78, 42), ring=(62, 80, 44), pinky=(66, 82, 46)),
                 spread=dict(index=2, middle=0, ring=-1, pinky=-3),
                 thumb=dict(yaw=(15, 5, -5), pitch=(30, 40, 45))),
 "fist":    dict(c=dict(index=(85, 100, 62), middle=(88, 102, 64), ring=(90, 104, 64), pinky=(92, 104, 64)),
                 spread=dict(index=0, middle=0, ring=0, pinky=0),
                 thumb=dict(yaw=(8, -12, -30), pitch=(35, 55, 62))),
 "point":   dict(c=dict(index=(0, 5, 0), middle=(88, 102, 64), ring=(90, 104, 64), pinky=(92, 104, 64)),
                 spread=dict(index=0, middle=0, ring=0, pinky=0),
                 thumb=dict(yaw=(8, -12, -30), pitch=(35, 55, 62))),
}

def _unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

def layout(wrist, direction=(1, 0, 0), palm=(0, -1, 0), length=.19, pose="relaxed",
           style="realistic", thick=1.0, finger_len=1.0, spread=1.0):
    """Hitung sendi & radius sisi KIRI (+X). Mengembalikan dict joints/radii/frame."""
    u = _unit(direction); n = np.asarray(palm, float); n = _unit(n - u * (n @ u))
    s = np.cross(n, u)                                     # ke sisi jempol (sisi kiri)
    P = POSES[pose] if isinstance(pose, str) else pose
    cart = style in ("cartoon", "mitten")
    fl = finger_len * (.88 if cart else 1.0); th = thick * (1.22 if cart else 1.0)
    L = float(length); wrist = np.asarray(wrist, float)
    joints, radii = {}, {}
    for f, d in DEF.items():
        sc = .55 if style == "mitten" else 1.0
        sp = np.radians(P["spread"][f] * spread)
        base = u * np.cos(sp) + s * np.sin(sp)
        mcp = wrist + L * (u * d["u"] + s * d["s"] * sc)
        ang, pts = 0., [mcp]
        for k in range(3):
            ang += np.radians(P["c"][f][k])
            pts.append(pts[-1] + L * d["f"] * fl * SEG[k] * (base * np.cos(ang) + n * np.sin(ang)))
        r0 = d["r"] * th * (1.9 if style == "mitten" else 1.0)
        joints[f] = pts; radii[f] = [L * r0, L * r0 * .90, L * r0 * .80, L * r0 * .70]
    tp = P["thumb"]; cmc = wrist + L * (u * .085 + s * .105 + n * .01)
    pts = [cmc]
    for k in range(3):
        y, p = np.radians(tp["yaw"][k]), np.radians(tp["pitch"][k])
        dv = (u * np.cos(y) + s * np.sin(y)) * np.cos(p) + n * np.sin(p)
        pts.append(pts[-1] + L * THUMB_LEN[k] * fl * _unit(dv))
    joints["thumb"] = pts; radii["thumb"] = [L * r * th for r in THUMB_R]
    return dict(joints=joints, radii=radii, wrist=wrist, u=u, n=n, s=s, length=L, style=style, pose=pose)

def mirror(lay):
    """Salin layout sisi kiri ke sisi kanan (cermin X)."""
    m = np.array([-1., 1, 1]); f = lambda a: np.asarray(a) * m
    return dict(lay, joints={k: [f(p) for p in v] for k, v in lay["joints"].items()},
                wrist=f(lay["wrist"]), u=f(lay["u"]), n=f(lay["n"]), s=f(lay["s"]))

def add_geometry(part, lay, mat=None, glove=1.0, cuff=None, mirror_x=False):
    """Tambahkan telapak + jari ke Part. glove>1 menebalkan (sarung tangan).
    cuff=(panjang, radius) dalam satuan Lh: manset di pergelangan."""
    L, w, u = lay["length"], lay["wrist"], lay["u"]; g = glove
    m = np.array([-1., 1, 1]) if mirror_x else np.ones(3)
    kb = .016 * L; kf = .006 * L
    add = lambda kind, *a, k=kb: part.add(kind, *[x * m if isinstance(x, np.ndarray) else x for x in a], k=k, mat=mat)
    rp = L * .072 * g * (1.15 if lay["style"] in ("cartoon", "mitten") else 1.0)
    # pergelangan + telapak: capsule metacarpal berdampingan menyatu jadi telapak pipih lebar
    for s_ in (.06, -.06): add("capsule", w - u * .05 * L + lay["s"] * s_ * L, w + u * .09 * L + lay["s"] * s_ * L, rp * .95, rp)
    for f, d in DEF.items():
        base = w + L * (u * .08 + lay["s"] * d["b"]); mcp = lay["joints"][f][0]
        add("capsule", base, mcp, rp, rp * .95)
    add("sphere", w + L * (u * .15 + lay["s"] * .10 + lay["n"] * .035), rp * 1.20)            # pangkal jempol (thenar)
    for f in FINGERS:
        pts, rad = lay["joints"][f], lay["radii"][f]
        for k in range(3):
            add("capsule", pts[k], pts[k + 1], rad[k] * g, rad[k + 1] * g, k=kf if k else kb * .6)
    if cuff:
        ln, rc = cuff
        add("capsule", w - u * ln * L, w + u * .02 * L, rc * L * 1.0, rc * L * .78, k=.01 * L)

def check(lay, res):
    """Peringatan jika jari terlalu tipis / saling menempel untuk resolusi voxel `res`."""
    warn = []
    for f in FINGERS:
        rt = min(lay["radii"][f])
        if rt < res * 1.0: warn.append(f"jari {f}: radius ujung {rt*1000:.1f}mm < res {res*1000:.1f}mm (tebal minimal 2x res) -> perkecil res tangan")
    names = ("index", "middle", "ring", "pinky")
    for a, b in zip(names, names[1:]):
        pa, pb = lay["joints"][a], lay["joints"][b]
        gap = min(np.linalg.norm(x - y) - ra - rb for x, y, ra, rb in zip(pa[1:], pb[1:], lay["radii"][a][1:], lay["radii"][b][1:]))
        if gap < res * .8: warn.append(f"jari {a}/{b} hanya {gap*1000:.1f}mm -> menyatu; perkecil res atau tambah `spread`")
    return warn
