"""Rig humanoid, skin weight, dan animasi prosedural (hanya numpy).

KONSEP KUNCI (baca sebelum mengubah):
1. BIND POSE BEBAS. Model boleh dibuat dalam T-pose tegak, pose-A, atau pose lain.
   Klip ditulis dalam ruang KANONIK: semua anggota gerak dianggap menggantung lurus ke
   bawah. Rig otomatis menghitung (a) Q = rotasi dari bind pose ke "menggantung" dan
   (b) A = frame sumbu tulang, sehingga flex siku/lutut/jari selalu memakai sumbu yang
   benar walau tulangnya horizontal (T-pose).
       R_lokal = Rel @ A @ R_kanonik @ A.T
2. ROOT MOTION. Humanoid punya tulang `root` di lantai (0,0,0). Klip lokomosi (walk/run)
   otomatis disinkronkan: kecepatan root dihitung dari kaki yang menapak (tanpa meluncur),
   dan tinggi root dikunci supaya kaki tidak melayang/menembus lantai.
Rotasi kanonik (derajat, x,y,z): x negatif = ayun ke depan, shin x positif = lutut menekuk,
z lengan kiri positif = menjauh dari badan (kanan: negatif), jari kiri z negatif = menggenggam,
jari kanan z positif = menggenggam."""
import numpy as np

FPS = 24
DOWN = np.array([0., -1., 0.])
ALIGN = ("upperarm", "forearm", "hand", "thigh", "shin")        # diluruskan ke bawah dari bind pose
FINGERS = ("thumb", "index", "middle", "ring", "pinky")
OUT = 10                                                        # sudut lengan menjauh saat menggantung

def _rot(e):
    x, y, z = np.radians(e)
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rx @ Ry @ Rz

def quat(e):
    """Euler derajat -> quaternion xyzw, urutan sama dengan _rot."""
    def q(axis, deg):
        a = np.radians(deg) / 2; v = np.zeros(4); v[axis] = np.sin(a); v[3] = np.cos(a); return v
    def mul(a, b):
        return np.r_[a[3]*b[:3] + b[3]*a[:3] + np.cross(a[:3], b[:3]), a[3]*b[3] - a[:3] @ b[:3]]
    return mul(mul(q(0, e[0]), q(1, e[1])), q(2, e[2]))

def mat_to_quat(R):
    t = R[0, 0] + R[1, 1] + R[2, 2]
    if t > 0:
        s = np.sqrt(t + 1) * 2; w = .25 * s
        x, y, z = (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = np.sqrt(1 + R[0, 0] - R[1, 1] - R[2, 2]) * 2; x = .25 * s
        w, y, z = (R[2, 1] - R[1, 2]) / s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = np.sqrt(1 + R[1, 1] - R[0, 0] - R[2, 2]) * 2; y = .25 * s
        w, x, z = (R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, (R[1, 2] + R[2, 1]) / s
    else:
        s = np.sqrt(1 + R[2, 2] - R[0, 0] - R[1, 1]) * 2; z = .25 * s
        w, x, y = (R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s
    q = np.array([x, y, z, w]); return q / np.linalg.norm(q)

def quat_to_mat(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
                     [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
                     [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]])

def arc(a, b):
    """Rotasi terpendek yang memutar vektor a ke arah b."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = float(a @ b)
    if c > 1 - 1e-9: return np.eye(3)
    if c < -1 + 1e-9:
        ax = np.cross(a, [1., 0, 0]); ax = ax if np.linalg.norm(ax) > 1e-6 else np.cross(a, [0, 0, 1.])
        ax /= np.linalg.norm(ax); return 2 * np.outer(ax, ax) - np.eye(3)
    v = np.cross(a, b); k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k * ((1 - c) / (v @ v))

# ---------- Klip ----------
# t = fase 0..1. Fungsi mengembalikan (rotasi_kanonik, offset_hips[, offset_root]).
def _s(t, shift=0.0): return np.sin(2 * np.pi * (t + shift))
def _ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def _arms(p, out=OUT):
    p["upperarm_L"] = [0, 0, out]; p["upperarm_R"] = [0, 0, -(out - 2)]    # sengaja tak simetris

def _grip(p, amt):
    """Genggam/lepas jari tambahan di atas bentuk bind (amt derajat per ruas; negatif = buka)."""
    for s, sign in (("L", -1), ("R", 1)):
        for f, k in (("index", .9), ("middle", 1.0), ("ring", 1.05), ("pinky", 1.1)):
            for j, w in ((1, .9), (2, 1.1), (3, .8)):
                p[f"{f}_{j}_{s}"] = [0, 0, sign * amt * k * w]

def idle(t):
    p = {}; _arms(p, 11)
    p["chest"] = [1.6 * _s(t), 0, 0]; p["spine"] = [0, 1.2 * _s(t, .2), .8 * _s(t, .1)]
    p["head"] = [1.2 * _s(t, -.15), 3 * _s(t, .35), 1.5]
    for s, o in (("L", 0), ("R", .08)):
        p[f"forearm_{s}"] = [-12 - 2 * _s(t, o), 0, 0]
    return p, (0, .004 * _s(t), 0)

def _stride(ph):
    """Ayunan paha -1..1 (+ = ke depan). Fase tapak (ph .25-.75) LINEAR supaya telapak bergerak mundur
    dengan kecepatan konstan = cocok dengan root motion tanpa meluncur; fase ayun di-ease."""
    q = (ph - .25) % 1.0
    return 1 - 4 * q if q < .5 else -np.cos(np.pi * (q - .5) / .5)

def _gait(t, leg, knee, arm, elbow, lean, bob):
    p = {}; _arms(p, 9)
    for s, o in (("L", 0.0), ("R", 0.5)):
        ph = t + o
        p[f"thigh_{s}"] = [-leg * _stride(ph), 0, 0]
        p[f"shin_{s}"] = [6 + knee * max(0, _s(ph, .22)) ** 1.5, 0, 0]
        p[f"foot_{s}"] = [-6 * _s(ph, .1), 0, 0]
        p[f"upperarm_{s}"][0] = arm * _s(ph)
        p[f"forearm_{s}"] = [-elbow - 10 * _s(ph, -.12), 0, 0]           # follow-through
    p["hips"] = [0, 5 * _s(t), 2 * _s(t, .25)]
    p["spine"] = [lean, -4 * _s(t), 0]; p["chest"] = [0, -4 * _s(t, -.05), 0]
    p["head"] = [-lean * .6, 3 * _s(t), 0]
    return p, (0, bob * (np.cos(4 * np.pi * t) * -1), 0)

def walk(t): return _gait(t, 25, 45, 20, 14, 4, .012)
def run(t):
    p, off = _gait(t, 46, 85, 45, 72, 14, .03); _grip(p, 35); return p, off

def jump(t):
    crouch = _ease(t / .25) - _ease((t - .25) / .12) + (_ease((t - .68) / .12) - _ease((t - .8) / .2))
    air = np.sin(np.pi * np.clip((t - .3) / .45, 0, 1))
    p = {}; _arms(p, 14)
    for s in "LR":
        p[f"thigh_{s}"] = [-45 * crouch - 18 * air, 0, 0]
        p[f"shin_{s}"] = [80 * crouch + 40 * air, 0, 0]
        p[f"foot_{s}"] = [-32 * crouch + 15 * air, 0, 0]
        p[f"upperarm_{s}"][0] = 30 * crouch - 70 * air
        p[f"forearm_{s}"] = [-20 - 25 * air, 0, 0]
    p["spine"] = [18 * crouch - 6 * air, 0, 0]; p["head"] = [-10 * crouch, 0, 0]
    return p, (0, -.07 * crouch, 0), (0, .28 * air, 0)

def attack(t):
    wind = _ease(t / .35) - _ease((t - .35) / .14)
    hit = _ease((t - .35) / .14) - _ease((t - .65) / .35)
    p = {}; _arms(p, 14)
    p["upperarm_R"] = [40 * wind - 95 * hit, 0, -(20 + 30 * wind)]
    p["forearm_R"] = [-70 * wind - 10 * hit - 12, 0, 0]
    p["upperarm_L"] = [-25 * wind + 25 * hit, 0, 14]; p["forearm_L"] = [-30, 0, 0]
    p["spine"] = [8 * hit, -20 * wind + 18 * hit, 0]; p["chest"] = [0, -15 * wind + 14 * hit, 0]
    p["head"] = [0, 22 * wind - 18 * hit, 0]
    p["thigh_L"] = [-18 * hit, 0, 0]; p["shin_L"] = [14 * hit, 0, 0]; p["thigh_R"] = [8 * hit, 0, 0]
    _grip(p, 40 * (wind + hit))
    return p, (0, -.02 * hit, 0)

def wave(t):
    up = _ease(t / .2) - _ease((t - .8) / .2)
    p = {}; _arms(p, 11)
    p["upperarm_R"] = [0, 0, -(12 + 104 * up)]
    p["forearm_R"] = [-10, 0, -up * (45 + 25 * _s(t * 3))]
    p["head"] = [0, -6 * up, 7 * up]; p["spine"] = [0, 0, 3 * up]; p["forearm_L"] = [-12, 0, 0]
    for f in ("index", "middle", "ring", "pinky"):                       # telapak terbuka saat melambai
        for j in (1, 2, 3): p[f"{f}_{j}_R"] = [0, 0, up * 14]
    return p, (0, 0, 0)

# nama -> dict(fn, dur, loco: root bergerak maju mengikuti kaki, ground: kaki dikunci ke lantai)
CLIPS = dict(idle=dict(fn=idle, dur=3.2, loco=False, ground=True),
             walk=dict(fn=walk, dur=1.15, loco=True, ground=True),
             run=dict(fn=run, dur=.68, loco=True, ground=True),
             jump=dict(fn=jump, dur=1.2, loco=False, ground=True),
             attack=dict(fn=attack, dur=.95, loco=False, ground=True),
             wave=dict(fn=wave, dur=2.0, loco=False, ground=True))

class Rig:
    def __init__(self):
        self.bones, self.clips, self.custom = [], {}, {}
        self.rest = {}

    def bone(self, name, parent, head, tail, radius=0.03):
        self.bones.append((name, parent, np.asarray(head, float), np.asarray(tail, float), radius))

    def add_clip(self, name, fn, dur, loco=False, ground=True):
        """Klip baru: fn(t 0..1) -> (rotasi_kanonik, offset_hips[, offset_root])."""
        self.custom[name] = dict(fn=fn, dur=dur, loco=loco, ground=ground)

    def humanoid(self, j, hands=None, root=True):
        """j = posisi sendi sisi kiri (+X) dan tengah; sisi kanan dicerminkan.
        Kunci: hips spine chest neck head head_top shoulder elbow wrist hand_tip
        hip knee ankle toe. hands = {"L": layout, "R": layout} dari Model.hand() -> tulang jari."""
        m = lambda k, x=1: np.asarray(j[k], float) * [x, 1, 1]
        r = j.get("radius", {})
        if root: self.bone("root", None, (0, 0, 0), (0, .08, 0), .02)
        top = "root" if root else None
        self.bone("hips", top, m("hips"), m("spine"), r.get("torso", .09))
        self.bone("spine", "hips", m("spine"), m("chest"), r.get("torso", .09))
        self.bone("chest", "spine", m("chest"), m("neck"), r.get("torso", .09))
        self.bone("neck", "chest", m("neck"), m("head"), r.get("neck", .04))
        self.bone("head", "neck", m("head"), m("head_top"), r.get("head", .17))
        for s, x in (("L", 1), ("R", -1)):
            arm, leg = r.get("arm", .035), r.get("leg", .055)
            neck_side = m("neck", x) * [0, 1, 1] + [.04 * x, -.03, 0]
            hand_end = m("hand_tip", x)
            lay = (hands or {}).get(s)
            if lay is not None: hand_end = np.asarray(lay["joints"]["middle"][0], float)
            self.bone(f"shoulder_{s}", "chest", neck_side, m("shoulder", x), arm)
            self.bone(f"upperarm_{s}", f"shoulder_{s}", m("shoulder", x), m("elbow", x), arm)
            self.bone(f"forearm_{s}", f"upperarm_{s}", m("elbow", x), m("wrist", x), arm)
            self.bone(f"hand_{s}", f"forearm_{s}", m("wrist", x), hand_end, arm)
            if lay is not None:
                for f in FINGERS:
                    pts, rad = lay["joints"][f], lay["radii"][f]
                    parent = f"hand_{s}"
                    for k in range(3):
                        nm = f"{f}_{k + 1}_{s}"
                        self.bone(nm, parent, pts[k], pts[k + 1], (rad[k] + rad[k + 1]) / 2); parent = nm
            self.bone(f"thigh_{s}", "hips", m("hip", x), m("knee", x), leg)
            self.bone(f"shin_{s}", f"thigh_{s}", m("knee", x), m("ankle", x), leg)
            self.bone(f"foot_{s}", f"shin_{s}", m("ankle", x), m("toe", x), leg)
        self.hips_name, self.root_name = "hips", top

    # ---------- Rest pose ----------
    def _frames(self):
        """Hitung A (frame sumbu tulang), Q (target menggantung), Rel (koreksi relatif ke parent)."""
        self.A, self.Q, self.Rel, self.rest = {}, {}, {}, {}
        for name, parent, head, tail, _ in self.bones:
            d = tail - head; d = d / max(np.linalg.norm(d), 1e-9)
            base = name[:-2] if name[-2:] in ("_L", "_R") else name
            is_finger = base.split("_")[0] in FINGERS
            self.A[name] = arc(DOWN, d) if (base in ALIGN or is_finger) else np.eye(3)
            Qp = self.Q[parent] if parent else np.eye(3)
            self.Q[name] = arc(d, DOWN) if base in ALIGN else Qp
            self.Rel[name] = Qp.T @ self.Q[name]
            if base in ("upperarm", "thigh"):
                self.rest[name] = round(float(np.degrees(np.arccos(np.clip(-d[1], -1, 1)))), 1)

    def _names(self):
        return {b[0] for b in self.bones}

    # ---------- Animasi ----------
    def animate(self, *names):
        if not self.bones or "hips" not in self._names(): return
        self._frames()
        have = self._names()
        self.hips_name = "hips"; self.root_name = "root" if "root" in have else self.bones[0][0]
        for name in (names or CLIPS):
            spec = self.custom.get(name) or CLIPS[name]
            n = int(round(spec["dur"] * FPS)); times = np.linspace(0, spec["dur"], n + 1)
            poses = [spec["fn"](t / spec["dur"]) for t in times]
            q = {b: np.zeros((n + 1, 4)) for b in have}
            for i, pz in enumerate(poses):
                for b in have:
                    R = self.Rel[b] @ self.A[b] @ _rot(pz[0].get(b, (0, 0, 0))) @ self.A[b].T
                    q[b][i] = mat_to_quat(R)
            for b in have:                                                # quaternion kontinu
                for i in range(1, n + 1):
                    if q[b][i] @ q[b][i - 1] < 0: q[b][i] = -q[b][i]
            c = dict(times=times, q=q, loco=spec["loco"], ground=spec["ground"], dur=spec["dur"],
                     hips_off=np.array([pz[1] for pz in poses], float),
                     root_pos=np.array([pz[2] if len(pz) > 2 else (0, 0, 0) for pz in poses], float))
            self.clips[name] = c
            if spec["ground"]: self._lock_ground(c)
            if spec["loco"]: self._sync_travel(c)

    def _soles(self):
        """Titik telapak (tumit dan ujung kaki di y=0) per kaki: (tulang, titik bind)."""
        pts = []
        for s in "LR":
            f = next((b for b in self.bones if b[0] == f"foot_{s}"), None)
            if f is None: continue
            pts += [(f[0], f[2] * [1, 0, 1]), (f[0], f[3] * [1, 0, 1])]
        return pts

    def _fk(self, c, i, travel=True):
        heads = {b[0]: b[2] for b in self.bones}; G, mats = {}, []
        rp = c["root_pos"][i] * (1 if travel else np.array([0, 1, 0]))
        for name, parent, head, _, _ in self.bones:
            L = np.eye(4); L[:3, :3] = quat_to_mat(c["q"][name][i])
            off = head - heads[parent] if parent else head.copy()
            if name == self.hips_name: off = off + c["hips_off"][i]
            if name == self.root_name: off = off + rp
            L[:3, 3] = off
            G[name] = G[parent] @ L if parent else L
            B = np.eye(4); B[:3, 3] = -head
            mats.append(G[name] @ B)
        return mats

    def _sole_y(self, c, i):
        names = [b[0] for b in self.bones]; mats = self._fk(c, i)
        pts = self._soles()
        if not pts: return None
        return np.array([(mats[names.index(b)][:3, :3] @ p + mats[names.index(b)][:3, 3])[1] for b, p in pts])

    def _lock_ground(self, c):
        """Naik/turunkan root supaya telapak terendah selalu tepat di lantai (tanpa IK)."""
        n = len(c["times"])
        low = []
        for i in range(n):
            y = self._sole_y(c, i)
            if y is None: return
            low.append(y.min() - c["root_pos"][i][1])         # tinggi terendah tanpa kontribusi root
        c["root_pos"][:, 1] -= np.array(low)

    def _contact(self, c, travel=False):
        """Per frame: titik telapak terendah (kontak lantai) -> (y, z) dan indeks tulang; tanpa travel root."""
        names = [b[0] for b in self.bones]; pts = self._soles(); n = len(c["times"])
        Y, Z = np.zeros((n, len(pts))), np.zeros((n, len(pts)))
        for i in range(n):
            mats = self._fk(c, i, travel)
            for k, (bn, p) in enumerate(pts):
                M = mats[names.index(bn)]; q = M[:3, :3] @ p + M[:3, 3]; Y[i, k], Z[i, k] = q[1], q[2]
        return Y, Z

    def _sync_travel(self, c):
        """Kecepatan root dari titik kontak kaki: kaki yang menapak diam di dunia => tidak meluncur."""
        n = len(c["times"]) - 1; dt = c["dur"] / n
        Y, Z = self._contact(c)
        Y, Z = Y[:n], Z[:n]
        vz = (np.roll(Z, -1, 0) - np.roll(Z, 1, 0)) / (2 * dt)
        on = Y < .015                                         # titik telapak yang menempel lantai
        speed = max(float(np.median(-vz[on])), 0) if on.any() else 0
        c["speed"] = speed
        c["root_pos"][:, 2] += speed * c["times"]

    def tracks(self, c, root_motion=True):
        """Translasi per tulang untuk export: {nama: (n,3)} (root dan hips)."""
        heads = {b[0]: b[2] for b in self.bones}; par = {b[0]: b[1] for b in self.bones}
        out = {}
        rp = c["root_pos"] * (1 if root_motion else np.array([0, 1, 0]))
        if self.root_name == "root":
            out["root"] = heads["root"] + rp
            out["hips"] = (heads["hips"] - heads["root"]) + c["hips_off"]
        else:
            out[self.root_name] = heads[self.root_name] + rp + c["hips_off"]
        return out

    def motion_report(self, clip):
        """Cek gerak: kecepatan root, geser kaki saat menapak, tembus/melayang dari lantai."""
        c = self.clips[clip]; n = len(c["times"])
        names = [b[0] for b in self.bones]; pts = self._soles()
        Y, Z = [], []
        for i in range(n):
            mats = self._fk(c, i)
            P = np.array([mats[names.index(b)][:3, :3] @ p + mats[names.index(b)][:3, 3] for b, p in pts])
            Y.append(P[:, 1]); Z.append(P[:, 2])
        Y, Z = np.array(Y), np.array(Z); dt = c["dur"] / (n - 1)
        rep = dict(duration=round(c["dur"], 2), travel_m=round(float(c["root_pos"][-1][2] - c["root_pos"][0][2]), 3),
                   speed_mps=round(float(c.get("speed", 0)), 3),
                   min_sole_y=round(float(Y.min()), 4), max_lowest_y=round(float(Y.min(1).max()), 4))
        if c["loco"] and c.get("speed", 0) > 0:
            on = Y < .015; v = np.abs(np.gradient(Z, dt, axis=0))
            rep["foot_slide_ratio"] = round(float(v[on].mean() / c["speed"]), 3) if on.any() else None
        return rep

    def weights(self, V, T, rigid=None):
        n = len(V); names = [b[0] for b in self.bones]
        if rigid:
            J = np.zeros((n, 4), np.uint16); W = np.zeros((n, 4), np.float32)
            J[:, 0] = names.index(rigid); W[:, 0] = 1
            return J, W
        D = []
        for name, _, h, t, r in self.bones:
            ab = t - h
            u = np.clip((V - h) @ ab / max(ab @ ab, 1e-12), 0, 1)
            d = np.maximum(np.linalg.norm(V - h - u[:, None] * ab, axis=1) - r, 0) + .006
            if name == "root": d = np.full(n, 1e3)
            if name.endswith("_L"): d = np.where(V[:, 0] < -.01, 1e3, d)     # jangan bocor ke sisi lain
            if name.endswith("_R"): d = np.where(V[:, 0] > .01, 1e3, d)
            D.append(d)
        w = np.stack(D, 1) ** -4.0
        w /= w.sum(1, keepdims=True)
        E = np.concatenate([T[:, [i, (i + 1) % 3]] for i in range(3)])
        E = np.concatenate([E, E[:, ::-1]])
        deg = np.maximum(np.bincount(E[:, 0], minlength=n), 1)[:, None]
        for _ in range(4):                                                    # haluskan sendi
            s = np.zeros_like(w); np.add.at(s, E[:, 0], w[E[:, 1]])
            w = .5 * w + .5 * s / deg
        J = np.argsort(-w, 1)[:, :4]
        W = np.take_along_axis(w, J, 1); W /= W.sum(1, keepdims=True)
        J[W == 0] = 0
        return J.astype(np.uint16), W.astype(np.float32)

    def pose(self, clip, i, V, N, J, W, travel=False):
        """Skinning di numpy, untuk mengecek animasi lewat render (travel=False: di tempat)."""
        mats = self._fk(self.clips[clip], i, travel)
        S = np.einsum("vk,vkij->vij", W, np.array(mats)[J])
        P = np.einsum("vij,vj->vi", S[:, :3, :3], V) + S[:, :3, 3]
        Nn = np.einsum("vij,vj->vi", S[:, :3, :3], N)
        return P, Nn / np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-12)
