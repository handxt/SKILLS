"""mesh3d - engine modeling 3D berbasis SDF (hanya butuh numpy).
Konvensi: satuan meter, Y ke atas, karakter menghadap +Z, kaki di y=0."""
import heapq, json, os, struct, zlib
import numpy as np
from rig import Rig, quat
import hands as _hands

MATFILE = os.path.join(os.path.dirname(__file__), "..", "materials", "materials.json")
CFGFILE = os.path.join(os.path.dirname(__file__), "..", "config", "config.json")

def _v(a): return np.asarray(a, dtype=float)

# ---------- SDF ----------
def sphere(c, r):
    c = _v(c); return lambda p: np.linalg.norm(p - c, axis=-1) - r

def ellipsoid(c, radii):
    c, r = _v(c), _v(radii)
    def f(p):
        q = p - c
        k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    return f

def capsule(a, b, ra, rb=None):
    """Kapsul meruncing: radius ra di titik a, rb di titik b."""
    a, b = _v(a), _v(b); rb = ra if rb is None else rb; ab = b - a
    def f(p):
        t = np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    return f

def rbox(c, half, r=0.02):
    c, h = _v(c), _v(half)
    def f(p):
        q = np.abs(p - c) - h + r
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
    return f

def torus(c, R, r):
    """Cincin horizontal (bidang XZ): sabuk, kerah, gelang."""
    c = _v(c)
    def f(p):
        q = p - c
        return np.hypot(np.hypot(q[..., 0], q[..., 2]) - R, q[..., 1]) - r
    return f

PRIMS = dict(sphere=sphere, ellipsoid=ellipsoid, capsule=capsule, rbox=rbox, torus=torus)

def _smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)

def _mirror(f):
    return lambda p: f(p * np.array([-1.0, 1.0, 1.0]))

class Part:
    """Satu mesh mandiri (bisa dilepas/diganti). res = ukuran voxel.
    shell=body + region(...) = pakaian yang mengikuti bentuk badan.
    slot = kelompok ganti (top, bottom, hair); default=False = varian cadangan.
    detail = bobot jatah triangle; rigid = nama tulang (rambut, mata, helm)."""
    def __init__(self, name, res=0.012, smooth=2, shell=None, offset=0.012, mat="skin",
                 slot=None, default=True, detail=1.0, rigid=None):
        self.name, self.res, self.smooth = name, res, smooth
        self.shell, self.offset, self.mat = shell, offset, mat
        self.slot, self.default, self.detail, self.rigid = slot or name, default, detail, rigid
        self.ops, self.regions, self.deforms = [], [], []
        self.lo = np.full(3, np.inf); self.hi = -self.lo

    @staticmethod
    def _bounds(kind, args):
        pts = [_v(args[0])]
        if kind == "capsule": pts.append(_v(args[1])); rad = max(args[2:])
        elif kind == "sphere": rad = args[1]
        elif kind == "torus": rad = args[1] + args[2]
        else: rad = max(args[1])
        return pts, rad

    def add(self, kind, *args, mat=None, k=0.03, mirror=False, sub=False):
        f = PRIMS[kind](*args); pts, rad = self._bounds(kind, args)
        for g, sx in [(f, 1)] + ([(_mirror(f), -1)] if mirror else []):
            self.ops.append((g, mat or self.mat, k, sub))
            if not sub:
                for q in pts:
                    q = q * [sx, 1, 1]
                    self.lo = np.minimum(self.lo, q - rad); self.hi = np.maximum(self.hi, q + rad)
        return self

    def region(self, kind, *args, mirror=False, sub=False):
        """Area badan yang ditutupi pakaian shell."""
        f = PRIMS[kind](*args); pts, rad = self._bounds(kind, args)
        for g, sx in [(f, 1)] + ([(_mirror(f), -1)] if mirror else []):
            self.regions.append((g, sub))
            if not sub:
                for q in pts:
                    q = q * [sx, 1, 1]
                    self.lo = np.minimum(self.lo, q - rad); self.hi = np.maximum(self.hi, q + rad)
        return self

    def folds(self, center, axis, radius=0.07, amp=0.005, freq=170, mirror=False):
        """Lipatan kain di siku, lutut, pinggang. axis = arah tungkai."""
        for sx in ((1, -1) if mirror else (1,)):
            c, a = _v(center) * [sx, 1, 1], _v(axis) * [sx, 1, 1]
            a = a / np.linalg.norm(a)
            def f(p, c=c, a=a):
                q = p - c
                fall = np.clip(1 - np.linalg.norm(q, axis=-1) / radius, 0, 1)
                return amp * fall * np.sin(freq * (q @ a) + 60 * q[..., 0] + 45 * q[..., 2])
            self.deforms.append(f)
        return self

    def rough(self, amp=0.0015, scale=55):
        """Ketidakteraturan halus supaya permukaan tidak terlalu mulus."""
        self.deforms.append(lambda p: amp * noise(p, scale))
        return self

    def region_field(self, p):
        d = np.full(p.shape[:-1], 1e9)
        for f, sub in self.regions:
            d = np.maximum(d, -f(p)) if sub else np.minimum(d, f(p))
        return d

    def shell_field(self, p):
        return np.maximum(self.shell.field(p) - self.offset, self.region_field(p))

    def field(self, p):
        d = self.shell_field(p) if self.shell else np.full(p.shape[:-1], 1e9)
        for f, _, k, sub in self.ops:
            if sub: d = -_smin(-d, f(p), k)
            else: d = _smin(d, f(p), k)
        for f in self.deforms: d = d + f(p)
        return d

def noise(p, scale):
    """Noise halus deterministik, rentang kira-kira -1..1."""
    q = p * scale
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    return (np.sin(x + 1.7 * np.sin(.73 * z)) * np.sin(y * 1.13 + np.sin(.61 * x))
            * np.sin(z * .91 + np.sin(.83 * y)) * 1.6)

# ---------- Surface nets ----------
def surface_nets(part):
    res = part.res
    lo = part.lo - 3 * res
    n = np.ceil((part.hi + 3 * res - lo) / res).astype(int) + 1
    if np.prod(n) > 12e6:
        raise ValueError(f"Part '{part.name}': grid terlalu besar {n}, perbesar res")
    axes = [lo[i] + np.arange(n[i]) * res for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    f = part.field(grid)
    inside = f < 0
    acc = np.zeros(tuple(n - 1) + (3,)); cnt = np.zeros(tuple(n - 1))
    crossings = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        s0 = [slice(None)] * 3; s1 = [slice(None)] * 3
        s0[a] = slice(0, -1); s1[a] = slice(1, None)
        s0, s1 = tuple(s0), tuple(s1)
        idx = np.argwhere(inside[s0] != inside[s1])
        nxt = idx.copy(); nxt[:, a] += 1
        f0, f1 = f[tuple(idx.T)], f[tuple(nxt.T)]
        pos = lo + idx * res; pos[:, a] += f0 / (f0 - f1) * res
        cells = []
        for db, dc in [(-1, -1), (0, -1), (0, 0), (-1, 0)]:
            cell = idx.copy(); cell[:, b] += db; cell[:, c] += dc
            np.add.at(acc, tuple(cell.T), pos); np.add.at(cnt, tuple(cell.T), 1)
            cells.append(cell)
        crossings.append((cells, f0 < 0))
    used = cnt > 0
    ids = np.full(cnt.shape, -1); ids[used] = np.arange(used.sum())
    V = acc[used] / cnt[used][:, None]
    quads = []
    for cells, forward in crossings:
        q = np.stack([ids[tuple(c.T)] for c in cells], 1)
        q[~forward] = q[~forward][:, ::-1]
        quads.append(q)
    return V, np.concatenate(quads)

def taubin(V, Q, iters):
    E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)])
    E = np.concatenate([E, E[:, ::-1]])
    deg = np.bincount(E[:, 0], minlength=len(V))[:, None]
    for _ in range(iters):
        for lam in (0.5, -0.53):
            s = np.zeros_like(V); np.add.at(s, E[:, 0], V[E[:, 1]])
            V = V + lam * (s / np.maximum(deg, 1) - V)
    return V

def normals(V, T):
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for i in range(3): np.add.at(N, T[:, i], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

# ---------- Decimation (quadric edge collapse) ----------
def decimate(V, T, M, target):
    """Kurangi segitiga ke target. M = material per segitiga, batas warna dijaga."""
    P = [list(map(float, v)) for v in V]; F = T.tolist()
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    ln = np.linalg.norm(n, axis=1, keepdims=True); un = n / np.maximum(ln, 1e-12)
    Q = np.zeros((len(V), 4, 4))
    def plane(nr, pt, w):
        pl = np.append(nr, -nr @ pt); return np.outer(pl, pl) * w
    edges = {}
    for i, f in enumerate(F):
        K = plane(un[i], V[f[0]], ln[i, 0])
        for a, v in enumerate(f):
            Q[v] += K; edges.setdefault(tuple(sorted((v, f[(a + 1) % 3]))), []).append(i)
    for (a, b), fs in edges.items():
        if len(fs) == 2 and M[fs[0]] != M[fs[1]]:
            e = V[b] - V[a]
            for i in fs:
                c = np.cross(e, un[i]); l = np.linalg.norm(c)
                if l > 0:
                    K = plane(c / l, V[a], 20 * (e @ e)); Q[a] += K; Q[b] += K
    VF = [set() for _ in P]
    for i, f in enumerate(F):
        for v in f: VF[v].add(i)
    ver = [0] * len(P); alive = [True] * len(F); count = len(F); heap = []
    def push(a, b):
        K = Q[a] + Q[b]; pa, pb = np.array(P[a]), np.array(P[b]); best = None
        for c in (pa, pb, (pa + pb) / 2):
            h = np.append(c, 1); err = float(h @ K @ h)
            if best is None or err < best[0]: best = (err, c.tolist())
        heapq.heappush(heap, (best[0], a, b, ver[a], ver[b], best[1]))
    for a, b in edges: push(a, b)
    def cross(a, b, c):
        ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]; vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
        return uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
    def ring(v): return {u for i in VF[v] for u in F[i]} - {v}
    while heap and count > target:
        _, a, b, va, vb, pos = heapq.heappop(heap)
        if ver[a] != va or ver[b] != vb: continue
        shared = VF[a] & VF[b]
        if len(shared) != 2 or len(ring(a) & ring(b)) != 2: continue   # jaga topologi
        flip = False
        for i in (VF[a] | VF[b]) - shared:
            old = [P[v] for v in F[i]]
            new = [pos if v in (a, b) else P[v] for v in F[i]]
            x, y = cross(*old), cross(*new)
            d = x[0]*y[0] + x[1]*y[1] + x[2]*y[2]
            if d <= 0 or d * d < 0.04 * sum(k*k for k in x) * sum(k*k for k in y): flip = True; break
        if flip: continue
        for i in shared:
            alive[i] = False; count -= 1
            for v in F[i]: VF[v].discard(i)
        for i in VF[b]:
            F[i] = [a if v == b else v for v in F[i]]; VF[a].add(i)
        VF[b] = set(); P[a] = pos; Q[a] += Q[b]; ver[a] += 1; ver[b] += 1
        for u in ring(a): push(a, u)
    keep = np.array(alive)
    T2 = np.array(F)[keep]
    used, inv = np.unique(T2, return_inverse=True)
    return np.array(P)[used], inv.reshape(-1, 3), M[keep]

# ---------- Model ----------
class Model:
    def __init__(self, name):
        self.name, self.parts, self.rig, self.paints = name, [], Rig(), []
        self.hands = {}; self.hand_parts = []
        with open(MATFILE) as fh: self.lib = json.load(fh)
        with open(CFGFILE) as fh: self.cfg = json.load(fh)

    def part(self, name, **kw):
        p = Part(name, **kw); self.parts.append(p); return p

    def bone(self, name, parent, head, tail, radius=0.03):
        """Parent harus didaftarkan lebih dulu."""
        self.rig.bone(name, parent, head, tail, radius); return self

    def hand(self, part, wrist, direction=(1, 0, 0), palm=(0, -1, 0), length=.19, pose="relaxed",
             side="both", style="realistic", thick=1.0, finger_len=1.0, spread=1.0, glove=1.0, cuff=None, mat=None):
        """Tangan anatomis (telapak + 5 jari) di `part`. Koordinat SISI KIRI (+X); side="both"|"L"|"R".
        wrist = pergelangan; direction = arah jari (T-pose: (1,0,0)); palm = normal telapak
        (T-pose telapak ke bawah: (0,-1,0)); length = pergelangan->ujung jari tengah (dewasa ~0.108 x tinggi).
        pose: open|relaxed|grip|fist|point; style: realistic|cartoon|mitten; glove>1 menebalkan.
        Otomatis menghaluskan part.res agar jari ter-resolve dan menaikkan jatah triangle (detail)."""
        lay = _hands.layout(wrist, direction, palm, length, pose, style, thick, finger_len, spread)
        part.res = min(part.res, length / 70); part.smooth = min(part.smooth, 1); part.detail = max(part.detail, 1.8)
        for w in _hands.check(lay, part.res): print("PERINGATAN tangan:", w)
        if side in ("both", "L"): _hands.add_geometry(part, lay, mat, glove, cuff)
        if side in ("both", "R"): _hands.add_geometry(part, _hands.mirror(lay), mat, glove, cuff, mirror_x=False)
        for sd in ("L", "R"):
            if side in ("both", sd): self.hands[sd] = lay if sd == "L" else _hands.mirror(lay)
        if part not in self.hand_parts: self.hand_parts.append(part)
        return lay

    def humanoid(self, joints, fingers=True, root=True):
        """fingers=True: tulang jari dibuat bila Model.hand() sudah dipanggil. root=True: tulang root + root motion."""
        self.rig.humanoid(joints, self.hands if (fingers and self.hands) else None, root); return self

    def animate(self, *names):
        self.rig.animate(*names); return self

    def paint(self, part, center, radius, color, strength=0.5, mirror=False):
        """Gradasi warna halus: rona pipi, hidung, lutut, kotoran sepatu."""
        for sx in ((1, -1) if mirror else (1,)):
            self.paints.append((part.name, _v(center) * [sx, 1, 1], radius, _v(color), strength))
        return self

    def build(self, target_tris=None):
        """None = mobile (karakter) atau prop (tanpa rig); string = nama budget di config; 0 = tanpa reduce."""
        budget = self.cfg["triangle_budget"]
        if target_tris is None: target_tris = budget["mobile" if self.rig.bones else "prop"]
        elif isinstance(target_tris, str): target_tris = budget[target_tris]
        raw = []
        for p in self.parts:
            v, q = surface_nets(p); v = taubin(v, q, p.smooth)
            t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
            cen = v[t].mean(1)
            fields = [f(cen) for f, _, _, sub in p.ops if not sub]
            names = [m for _, m, _, sub in p.ops if not sub]
            if p.shell: fields.insert(0, p.shell_field(cen)); names.insert(0, p.mat)
            raw.append((v, t, np.array(names)[np.stack(fields).argmin(0)]))
        quota = self._quota(raw, target_tris)
        self.meshes = []
        for p, (v, t, m), n in zip(self.parts, raw, quota):
            if n < len(t): v, t, m = decimate(v, t, m, n)
            N = normals(v, t)
            mesh = dict(part=p, V=v, T=t, M=m, N=N)
            mesh["C"] = self._shade(p, v, N)
            if self.rig.bones: mesh["J"], mesh["W"] = self.rig.weights(v, t, p.rigid)
            self.meshes.append(mesh)
        self._split_body()
        return self

    def _quota(self, raw, target):
        """Jatah triangle menurut luas permukaan x detail, per outfit default."""
        size = np.array([len(t) for _, t, _ in raw])
        if not target: return size
        area = np.array([np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]),
                                        axis=1).sum() / 2 for v, t, _ in raw])
        w = np.sqrt(area) * np.array([p.detail for p in self.parts])
        base = np.array([p.default for p in self.parts])
        q = np.zeros(len(raw), int); free = base.copy(); left = target
        while free.any():                       # sisa jatah part kecil dibagikan lagi
            share = left * w / w[free].sum()
            done = free & (size <= share)
            if not done.any(): q[free] = share[free].astype(int); break
            q[done] = size[done]; left -= size[done].sum(); free &= ~done
        ref = left / max(w[free].sum(), 1e-9) if free.any() else target / w[base].sum()
        q[~base] = np.minimum(size, ref * w)[~base].astype(int)
        return np.maximum(q, 150)

    def _shade(self, p, V, N):
        """Vertex color: ambient occlusion, variasi warna, dan paint. Gratis triangle."""
        occ = np.zeros(len(V))
        for h, w in ((0.012, .5), (0.03, .3), (0.06, .2)):
            q = V + N * h
            d = p.field(q)
            if p.shell: d = np.minimum(d, p.shell.field(q))
            occ += w * np.clip((h - d) / h, 0, 1)
        C = np.repeat((1 - 0.45 * np.clip(occ, 0, 1))[:, None], 3, 1)
        C *= (1 - 0.045 * (noise(V, 38) + 1))[:, None]
        for name, c, r, color, s in self.paints:
            if name != p.name: continue
            w = np.clip(1 - np.linalg.norm(V - c, axis=1) / r, 0, 1) ** 2 * s
            C *= 1 - w[:, None] * (1 - color)
        return np.clip(C, 0, 1)

    def _split_body(self):
        """Potong badan per area yang tertutup pakaian, supaya bisa disembunyikan."""
        self.hides = {}
        for body in [m for m in list(self.meshes) if any(p.shell is m["part"] for p in self.parts)]:
            clothes = [p for p in self.parts if p.shell is body["part"]]
            cen = body["V"][body["T"]].mean(1)
            cover = np.stack([p.region_field(body["V"])[body["T"]].max(1) < -0.012 for p in clothes], 1)
            combos, inv = np.unique(cover, axis=0, return_inverse=True)
            at = self.meshes.index(body); pieces = []
            for i, combo in enumerate(combos):
                sel = inv.ravel() == i
                used, idx = np.unique(body["T"][sel], return_inverse=True)
                name = body["part"].name + (f"_zone{i}" if combo.any() else "")
                piece = dict(part=body["part"], name=name, V=body["V"][used], T=idx.reshape(-1, 3),
                             M=body["M"][sel], N=body["N"][used], C=body["C"][used])
                if "J" in body: piece["J"], piece["W"] = body["J"][used], body["W"][used]
                pieces.append(piece)
                for p, on in zip(clothes, combo):
                    if on: self.hides.setdefault(p.name, []).append(name)
            self.meshes[at:at + 1] = pieces

    def _visible(self, wear=()):
        """Mesh yang tampak; wear = nama varian yang dipakai menggantikan default slotnya."""
        swap = {p.slot: p.name for p in self.parts if p.name in wear}
        on = [p.name for p in self.parts if swap.get(p.slot, p.name if p.default else None) == p.name]
        hidden = {z for n in on for z in self.hides.get(n, [])}
        return [m for m in self.meshes if m["part"].name in on and m.get("name") not in hidden]

    def audit(self, style="stylized", verbose=True):
        """Cek proporsi VOLUME (anti-gepeng) dan tangan. style: realistic|stylized|chibi.
        Mengukur lebar (X) vs kedalaman (Z) per bagian badan dari mesh hasil build. Perbaiki semua PERINGATAN."""
        lim = dict(realistic=(.55, .78, .62), stylized=(.50, .75, .58), chibi=(.55, .80, .62))[style]
        names = [b[0] for b in self.rig.bones]; bones = {b[0]: b for b in self.rig.bones}
        if not names: return dict(ratios={}, warnings=["tidak ada rig: audit butuh skeleton"])
        shells = {id(p.shell) for p in self.parts if p.shell}
        def verts(pred):
            out = []
            for m in self._visible():
                if m["part"].rigid or "J" not in m or not pred(m["part"]): continue
                out.append((m["V"], m["J"][:, 0]))
            return (np.concatenate([a for a, _ in out]), np.concatenate([b for _, b in out])) if out else (np.zeros((0, 3)), np.zeros(0, int))
        body = lambda p: id(p) in shells or p.name == "body"
        Vo, Jo = verts(lambda p: p.mat not in ("",) and p not in self.hand_parts)
        Vb, Jb = verts(body)
        def pick(V, J, bs):
            ids = [names.index(b) for b in bs if b in names]
            return V[np.isin(J, ids)]
        ratios, warn = {}, []
        def torso(label, bs):
            v = pick(Vo, Jo, bs)
            if len(v) < 20: return
            w, d = np.ptp(v[:, 0]), np.ptp(v[:, 2]); ratios[label] = dict(width=round(float(w), 3), depth=round(float(d), 3), ratio=round(float(d / w), 2))
            if d / w < lim[0]: warn.append(f"{label} GEPENG: depth/width={d/w:.2f} < {lim[0]} -> naikkan rz (setengah-kedalaman) jadi ~{lim[0]*w/2*1.1:.3f}; badan manusia itu elips, bukan papan")
        for lb, bs in (("chest", ["chest"]), ("waist", ["spine"]), ("hips", ["hips"])): torso(lb, bs)
        v = pick(Vb if len(Vb) else Vo, Jb if len(Vb) else Jo, ["head"])
        v = v[v[:, 1] > bones["head"][2][1]]                       # buang bocoran bobot bahu/leher
        if len(v) > 20:
            w, d, h = np.ptp(v[:, 0]), np.ptp(v[:, 2]), np.ptp(v[:, 1])
            ratios["head"] = dict(width=round(float(w), 3), depth=round(float(d), 3), height=round(float(h), 3), ratio=round(float(d / w), 2))
            if d / w < lim[1]: warn.append(f"kepala GEPENG: depth/width={d/w:.2f} < {lim[1]} -> tengkorak perlu rz ~ rx*1.1, tambah belakang kepala (occiput)")
        v = pick(Vb if len(Vb) else Vo, Jb if len(Vb) else Jo, ["neck"])
        if len(v) > 20:
            w, d = np.ptp(v[:, 0]), np.ptp(v[:, 2]); ratios["neck"] = dict(ratio=round(float(d / w), 2))
            if d / w < .75: warn.append(f"leher pipih: depth/width={d/w:.2f}; leher harus hampir bulat")
        for lb in ("upperarm_L", "forearm_L", "thigh_L", "shin_L"):
            v = pick(Vo, Jo, [lb]); h, t = bones[lb][2], bones[lb][3]; ab = t - h
            u = (v - h) @ ab / (ab @ ab); v = v[(u > .3) & (u < .7)]
            if len(v) < 20: continue
            c = v - v.mean(0); c = c - np.outer(c @ (ab / np.linalg.norm(ab)), ab / np.linalg.norm(ab))
            sv = np.linalg.svd(c, full_matrices=False)[2][:2]; e = np.array([np.ptp(c @ a) for a in sv])
            ratios[lb] = dict(ratio=round(float(e.min() / e.max()), 2))
            if e.min() / e.max() < lim[2]: warn.append(f"{lb} PIPIH: min/maks penampang={e.min()/e.max():.2f} < {lim[2]} -> anggota gerak harus hampir bulat (kecuali kain datar sengaja)")
        for sd, lay in self.hands.items():
            for w in _hands.check(lay, min(p.res for p in self.hand_parts)): warn.append(f"tangan {sd}: {w}")
        if verbose:
            for k, v in ratios.items(): print(f"  {k:11s}", v)
            print("AUDIT:", "OK" if not warn else f"{len(warn)} peringatan")
            for w in warn: print("  !", w)
        return dict(ratios=ratios, warnings=warn)

    def check_motion(self, verbose=True):
        """Laporan root motion per klip: kecepatan, geser kaki, tembus/melayang dari lantai."""
        out = {c: self.rig.motion_report(c) for c in self.rig.clips}
        if verbose:
            for c, r in out.items(): print(f"  {c:7s}", r)
        return out

    def validate(self):
        report, tris = {}, sum(len(m["T"]) for m in self._visible())
        for p in self.parts:
            ms = [m for m in self.meshes if m["part"] is p]
            V = np.concatenate([m["V"] for m in ms]); base = 0; T = []
            for m in ms: T.append(m["T"] + base); base += len(m["V"])
            _, weld = np.unique(np.round(V, 6), axis=0, return_inverse=True)
            T = weld.ravel()[np.concatenate(T)]
            E = np.sort(np.concatenate([T[:, [i, (i + 1) % 3]] for i in range(3)]), axis=1)
            _, c = np.unique(E, axis=0, return_counts=True)
            report[p.name] = dict(tris=len(T), open_edges=int((c == 1).sum()),
                                  nonmanifold_edges=int((c > 2).sum()))
        V = np.concatenate([m["V"] for m in self._visible()])
        return dict(visible_tris=tris, size_m=[round(float(x), 3) for x in V.max(0) - V.min(0)],
                    min_y=round(float(V[:, 1].min()), 3), bones=len(self.rig.bones),
                    rest_arm_angle_deg=self.rig.rest.get("upperarm_L"),
                    animations=list(self.rig.clips), parts=report)

    def _uvs(self, V, T):
        """UV proyeksi kotak per segitiga (cukup untuk tekstur tiling, bukan untuk bake)."""
        P = V[T]
        fn = np.abs(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
        pick = np.array([[2, 1], [0, 2], [0, 1]])[fn.argmax(1)]
        return np.take_along_axis(P, np.repeat(pick[:, None, :], 3, 1), axis=2)

    # ---------- Export ----------
    def export(self, outdir, formats=("glb",), split=True, root_motion=True):
        """<nama>.glb berisi outfit default + animasi; parts/ berisi tiap part terpisah
        dengan skeleton yang sama; manifest.json untuk sistem ganti baju."""
        os.makedirs(outdir, exist_ok=True)
        paths = []
        for f in formats:
            path = os.path.join(outdir, f"{self.name}.{f}")
            if f == "glb": self._glb(path, [m for m in self.meshes if m["part"].default], True, root_motion)
            else: getattr(self, "_" + f)(path, self._visible())
            paths.append(path)
            if f == "obj": paths.append(path[:-4] + ".mtl")
        if split:
            os.makedirs(os.path.join(outdir, "parts"), exist_ok=True)
            for p in self.parts:
                path = os.path.join(outdir, "parts", p.name + ".glb")
                self._glb(path, [m for m in self.meshes if m["part"] is p], False, root_motion)
                paths.append(path)
            path = os.path.join(outdir, "manifest.json")
            with open(path, "w") as o:
                json.dump(dict(parts=[dict(name=p.name, slot=p.slot, default=p.default,
                                           hides=self.hides.get(p.name, [])) for p in self.parts],
                               bones=[b[0] for b in self.rig.bones],
                               animations=list(self.rig.clips), root_motion=("root" in [b[0] for b in self.rig.bones]),
                               fingers=any(b[0].startswith("index_1") for b in self.rig.bones)), o, indent=1)
            paths.append(path)
        return paths

    def _join(self, meshes):
        V, T, M, N, C, base = [], [], [], [], [], 0
        for m in meshes:
            V.append(m["V"]); T.append(m["T"] + base); M.append(m["M"]); N.append(m["N"])
            C.append(m["C"]); base += len(m["V"])
        return [np.concatenate(x) for x in (V, T, M, N, C)]

    def _obj(self, path, meshes):
        used = sorted({n for m in meshes for n in m["M"]})
        with open(path[:-4] + ".mtl", "w") as o:
            for n in used:
                d = self.lib[n]; r, g, b = d["color"]
                o.write(f"newmtl {n}\nKd {r} {g} {b}\nPr {d['roughness']}\nPm {d['metallic']}\n\n")
        with open(path, "w") as o:
            o.write(f"mtllib {self.name}.mtl\n")
            vb, tb = 1, 1
            for m in meshes:
                o.write(f"o {m.get('name', m['part'].name)}\n")
                o.writelines("v %.6f %.6f %.6f\n" % tuple(v) for v in m["V"])
                o.writelines("vn %.4f %.4f %.4f\n" % tuple(v) for v in m["N"])
                o.writelines("vt %.4f %.4f\n" % tuple(t) for t in self._uvs(m["V"], m["T"]).reshape(-1, 2))
                for n in sorted(set(m["M"])):
                    o.write(f"usemtl {n}\n")
                    for i in np.where(m["M"] == n)[0]:
                        o.write("f " + " ".join(f"{v+vb}/{tb+i*3+k}/{v+vb}" for k, v in enumerate(m["T"][i])) + "\n")
                vb += len(m["V"]); tb += len(m["T"]) * 3

    def _glb(self, path, meshes, anims, root_motion=True):
        blob = bytearray(); views, accs, materials, matid = [], [], [], {}
        def acc(a, ctype, typ, target=None, minmax=False):
            while len(blob) % 4: blob.append(0)
            data = a.tobytes(); view = dict(buffer=0, byteOffset=len(blob), byteLength=len(data))
            if target: view["target"] = target
            views.append(view); blob.extend(data)
            d = dict(bufferView=len(views) - 1, componentType=ctype, count=len(a), type=typ)
            if minmax:
                d["min"] = np.atleast_1d(a.min(0)).tolist(); d["max"] = np.atleast_1d(a.max(0)).tolist()
            accs.append(d); return len(accs) - 1
        def material(n):
            if n not in matid:
                d = self.lib[n]
                lin = [round(float(c) ** 2.2, 4) for c in d["color"]]  # sRGB -> linear
                matid[n] = len(materials)
                materials.append(dict(name=n, pbrMetallicRoughness=dict(baseColorFactor=lin + [1.0],
                                 metallicFactor=d["metallic"], roughnessFactor=d["roughness"])))
            return matid[n]
        nodes, gmeshes = [], []
        for m in meshes:
            uv = self._uvs(m["V"], m["T"]).astype(np.float32); prims = []
            for n in sorted(set(m["M"])):
                sel = m["M"] == n; corner = m["T"][sel].ravel()
                key = np.column_stack([corner, np.round(uv[sel].reshape(-1, 2), 5)])
                _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
                idx = corner[first]
                at = dict(POSITION=acc(m["V"][idx].astype(np.float32), 5126, "VEC3", 34962, True),
                          NORMAL=acc(m["N"][idx].astype(np.float32), 5126, "VEC3", 34962),
                          COLOR_0=acc((m["C"][idx] ** 2.2).astype(np.float32), 5126, "VEC3", 34962),
                          TEXCOORD_0=acc(uv[sel].reshape(-1, 2)[first], 5126, "VEC2", 34962))
                if self.rig.bones:
                    at["JOINTS_0"] = acc(m["J"][idx], 5123, "VEC4", 34962)
                    at["WEIGHTS_0"] = acc(m["W"][idx], 5126, "VEC4", 34962)
                prims.append(dict(attributes=at, material=material(n),
                                  indices=acc(inv.ravel().astype(np.uint32), 5125, "SCALAR", 34963)))
            name = m.get("name", m["part"].name)
            gmeshes.append(dict(name=name, primitives=prims))
            nodes.append(dict(name=name, mesh=len(gmeshes) - 1))
        g = dict(asset=dict(version="2.0", generator="mesh3d"), scene=0)
        roots = list(range(len(nodes)))
        if self.rig.bones:
            first = len(nodes); index = {b[0]: first + i for i, b in enumerate(self.rig.bones)}
            heads = {b[0]: b[2] for b in self.rig.bones}
            for name, parent, head, _, _ in self.rig.bones:
                nodes.append(dict(name=name, translation=(head - heads[parent] if parent else head).tolist()))
                if parent: nodes[index[parent]].setdefault("children", []).append(index[name])
                else: roots.append(index[name])
            ibm = np.tile(np.eye(4, dtype=np.float32), (len(self.rig.bones), 1, 1))
            for i, b in enumerate(self.rig.bones): ibm[i, 3, :3] = -b[2]  # column-major
            g["skins"] = [dict(joints=list(index.values()),
                               inverseBindMatrices=acc(ibm.reshape(-1, 16), 5126, "MAT4"))]
            for i in range(first): nodes[i]["skin"] = 0
            clips = []
            for cname, clip in (self.rig.clips.items() if anims else []):
                times = acc(clip["times"].astype(np.float32), 5126, "SCALAR", minmax=True)
                samplers, channels = [], []
                def track(node, prop, data, typ):
                    samplers.append(dict(input=times, output=acc(data.astype(np.float32), 5126, typ)))
                    channels.append(dict(sampler=len(samplers) - 1, target=dict(node=node, path=prop)))
                for bone, qs in clip["q"].items():
                    if np.abs(qs - [0, 0, 0, 1]).max() > 1e-5: track(index[bone], "rotation", qs, "VEC4")
                for bone, tr in self.rig.tracks(clip, root_motion).items():
                    track(index[bone], "translation", tr, "VEC3")
                clips.append(dict(name=cname, samplers=samplers, channels=channels))
            if clips: g["animations"] = clips
        g.update(materials=materials, meshes=gmeshes, nodes=nodes, scenes=[dict(nodes=roots)],
                 accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(blob))])
        js = json.dumps(g).encode(); js += b" " * (-len(js) % 4); blob += b"\0" * (-len(blob) % 4)
        with open(path, "wb") as o:
            o.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)))
            o.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            o.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))

    def _stl(self, path, meshes):
        """Z-up, milimeter (untuk 3D print)."""
        V, T, _, _, _ = self._join(meshes)
        V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * 1000
        P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        rec = np.zeros(len(P), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = n, P
        with open(path, "wb") as o:
            o.write(b"mesh3d".ljust(80, b" ") + struct.pack("<I", len(P)) + rec.tobytes())

    def _ply(self, path, meshes):
        V, T, M, _, C = self._join(meshes)
        col = np.zeros((len(V), 3))
        for i in range(3): col[T[:, i]] = [self.lib[m]["color"] for m in M]
        col = (col * C * 255).astype(int)
        with open(path, "w") as o:
            o.write(f"ply\nformat ascii 1.0\nelement vertex {len(V)}\n"
                    "property float x\nproperty float y\nproperty float z\n"
                    "property uchar red\nproperty uchar green\nproperty uchar blue\n"
                    f"element face {len(T)}\nproperty list uchar int vertex_indices\nend_header\n")
            o.writelines("%.6f %.6f %.6f %d %d %d\n" % (*v, *c) for v, c in zip(V, col))
            o.writelines("3 %d %d %d\n" % tuple(t) for t in T)

    # ---------- Preview ----------
    def render(self, path, size=400, wear=(), views=(0, -35, -90, 180), anim=None, frames=6,
               zoom=None, view=-60, bones=False):
        """PNG multi sudut. wear = cek varian baju; anim = strip frame animasi (view = sudut; pakai -90
        untuk melihat langkah kaki). zoom=(pusat_xyz, setengah_lebar_m) = close-up (cek tangan/wajah).
        bones=True = gambar tulang (cek sendi ada di dalam badan). Garis abu = lantai y=0."""
        meshes = self._visible(wear)
        V0, T, TM, N0, C = self._join(meshes)
        col = np.array([self.lib[m]["color"] for m in TM]) * C[T].mean(1)
        center = (V0.max(0) + V0.min(0)) / 2
        scale = size * 0.82 / (V0.max(0) - V0.min(0)).max()
        if zoom: center = np.asarray(zoom[0], float); scale = size * .5 / zoom[1]
        if anim:
            clip = self.rig.clips[anim]; J = np.concatenate([m["J"] for m in meshes])
            W = np.concatenate([m["W"] for m in meshes]); shots = []
            for i in (np.arange(frames) * (len(clip["times"]) - 1) // frames):
                shots.append((view, *self.rig.pose(anim, i, V0, N0, J, W)))
        else:
            shots = [(d, V0, N0) for d in views]
        light = np.array([0.4, 0.5, 0.77]); light /= np.linalg.norm(light)
        images = []
        for deg, Vp, Np in shots:
            a = np.radians(deg)
            R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
            V = (Vp - center) @ R.T; N = Np @ R.T
            S = np.stack([V[:, 0] * scale + size / 2, size / 2 - V[:, 1] * scale], 1)
            img = np.full((size, size, 3), 0.16); z = np.full((size, size), -1e9)
            fy = int(round(size / 2 + center[1] * scale))
            if 0 <= fy < size: img[fy, :] = .38
            for t, c in zip(T, col):
                p = S[t]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
                x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size - 1), min(y1, size - 1)
                (ax, ay), (bx, by), (cx, cy) = p
                den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
                if abs(den) < 1e-9 or x1 < x0 or y1 < y0: continue
                X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                u = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
                v = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
                w = 1 - u - v
                depth = u * V[t[0], 2] + v * V[t[1], 2] + w * V[t[2], 2]
                m = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6) & (depth > z[Y, X])
                if not m.any(): continue
                n = u[m, None] * N[t[0]] + v[m, None] * N[t[1]] + w[m, None] * N[t[2]]
                shade = 0.32 + 0.68 * np.clip(n @ light, 0, 1)
                z[Y[m], X[m]] = depth[m]; img[Y[m], X[m]] = c * shade[:, None]
            if bones:
                for _, _, h, t, _ in self.rig.bones:
                    pa, pb = (np.array([h, t]) - center) @ R.T * [scale, scale, 1] * [1, -1, 1] + [size / 2, size / 2, 0]
                    for u in np.linspace(0, 1, 60):
                        x, y = (pa + (pb - pa) * u)[:2].astype(int)
                        if 0 <= x < size and 0 <= y < size: img[y, x] = (1, .2, .2)
            images.append(img)
        a = (np.concatenate(images, 1) * 255).astype(np.uint8)
        raw = b"".join(b"\0" + row.tobytes() for row in a)
        def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        with open(path, "wb") as o:
            o.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
