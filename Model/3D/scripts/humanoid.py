"""Template badan humanoid ber-VOLUME (tidak gepeng), bind pose T atau A, lengkap dengan tangan berjari.
Angka dasar = dewasa 7.5 kepala, tinggi 1.75 m (meter). Semua diskalakan oleh tinggi dan jumlah kepala.
    b, joints, info = base_body(m, height=1.75, heads=7.5, pose="T")
    m.humanoid(joints)
Gunakan sebagai DASAR lalu ubah parameter agar mirip referensi (bahu lebar, pinggul, kepala besar, dst)."""
import numpy as np

CHIN0 = 1.5167            # tinggi dagu (m) untuk 1.75 m, 7.5 kepala

def base_body(m, height=1.75, heads=7.5, pose="T", arm_drop=None, shoulder=1.0, hips=1.0, depth=1.0,
              limb=1.0, head=1.0, leg=1.0, name="body", mat="skin", hands="relaxed",
              hand_style="realistic", hand_mat=None, glove=1.0, cuff=None, hand_scale=1.0, feet=True):
    """Buat part badan polos + part tangan. Parameter pengali (1.0 = standar):
    shoulder/hips = lebar (X), depth = kedalaman (Z, jangan <0.9), limb = tebal lengan-kaki,
    head = lebar kepala, leg = panjang kaki (badan menyesuaikan), hands = pose tangan atau None.
    pose: "T" (lengan lurus ke samping, telapak ke bawah) | "A" (lengan turun arm_drop derajat, default 35).
    Mengembalikan (part_badan, joints untuk m.humanoid, info)."""
    H, k = float(height), float(heads)
    chin = H * (1 - 1 / k); h = H / k
    Ls = chin / CHIN0                      # skala panjang (vertikal & ruas anggota gerak)
    Wt = Ls ** .8                          # skala ketebalan: tubuh pendek tetap gemuk, bukan kurus
    Wx, Dz = Wt * shoulder, Wt * depth
    Wh = Wt * hips; Lg = Ls * leg
    y = lambda v: v * Ls
    a = np.radians({"T": 0, "A": 35}[pose] if arm_drop is None else arm_drop)
    d = np.array([np.cos(a), -np.sin(a), 0.])                 # arah lengan sisi kiri
    pn = np.array([-np.sin(a), -np.cos(a), 0.])               # normal telapak
    ank = .07 * Lg
    hip_y = .92 * Lg                                          # kaki lebih panjang -> pinggul naik
    St = (1.41 * Ls - hip_y) / (.49 * Ls)                     # badan menyesuaikan, leher tetap di tempatnya
    Y = lambda v: hip_y + (v - .92) * Ls * St

    S = np.array([.185 * Wx, Y(1.423), 0.])
    up, fo = .300 * Ls, .255 * Ls
    E = S + d * up; Wr = E + d * fo
    hl = .19 * Wt * hand_scale                               # panjang tangan
    res = H / 190
    b = m.part(name, res=res, detail=1.15, mat=mat)
    # --- batang tubuh: elips (lebar X, kedalaman Z) ---
    b.add("ellipsoid", (0, Y(1.285), .005 * Dz / Wt), (.168 * Wx, .165 * Ls * St, .118 * Dz), k=.05 * Wt)      # dada
    b.add("ellipsoid", (0, Y(1.09), -.002), (.150 * Wx, .130 * Ls * St, .100 * Dz), k=.07 * Wt)                # pinggang
    b.add("ellipsoid", (0, hip_y + .02 * Ls, -.012 * Dz / Wt), (.172 * Wh, .115 * Ls, .122 * Dz), k=.05 * Wt)  # pinggul
    b.add("ellipsoid", (.07 * Wh, hip_y - .04 * Ls, -.072 * Dz / Wt), (.085 * Wh, .095 * Ls, .082 * Dz), mirror=True, k=.04 * Wt)  # bokong
    # --- leher, bahu ---
    nb = Y(1.41)
    b.add("capsule", (0, nb, -.012 * Wt), (0, chin + .10 * h, .008 * Wt), .064 * Wt, .058 * Wt, k=.03 * Wt)
    b.add("capsule", (.02, nb + .01, -.01), (S[0] - .03 * Wt, S[1] + .005, 0), .040 * Wt, .052 * Wt * limb, mirror=True, k=.04 * Wt)
    b.add("sphere", tuple(S), .060 * Wt * limb, mirror=True, k=.04 * Wt)                                  # delta
    # --- kepala: tengkorak dalam + rahang ---
    hw = head
    b.add("ellipsoid", (0, chin + .575 * h, -.03 * h), (.375 * h * hw, .425 * h, .44 * h), k=.01)
    b.add("ellipsoid", (0, chin + .27 * h, .07 * h), (.30 * h * hw, .27 * h, .33 * h), k=.05 * h)
    # --- lengan (bulat) ---
    b.add("capsule", tuple(S), tuple(E), .052 * Wt * limb, .040 * Wt * limb, mirror=True, k=.02 * Wt)
    b.add("capsule", tuple(E), tuple(Wr), .041 * Wt * limb, .027 * Wt * limb, mirror=True, k=.015 * Wt)
    b.add("sphere", tuple(E), .042 * Wt * limb, mirror=True, k=.02 * Wt)
    # --- kaki (bulat, betis menonjol ke belakang) ---
    hx = .088 * Wh; kn = np.array([hx, .50 * Lg, .008 * Wt]); an = np.array([hx - .002, ank, -.004 * Wt])
    hp = np.array([hx - .003, hip_y, 0.])
    b.add("capsule", tuple(hp), tuple(kn), .093 * Wt * limb, .056 * Wt * limb, mirror=True, k=.025 * Wt)
    b.add("capsule", tuple(kn), tuple(an), .054 * Wt * limb, .033 * Wt * limb, mirror=True, k=.02 * Wt)
    b.add("sphere", tuple(kn), .055 * Wt * limb, mirror=True, k=.02 * Wt)
    b.add("ellipsoid", (hx, .37 * Lg, -.018 * Dz / Wt), (.056 * Wt * limb, .115 * Lg, .060 * Dz * limb), mirror=True, k=.03 * Wt)
    toe = np.array([hx, .035 * Wt, .20 * Wt])
    if feet:
        b.add("ellipsoid", (hx, .040 * Wt, .062 * Wt), (.044 * Wt, .040 * Wt, .130 * Wt), mirror=True, k=.02 * Wt)
        b.add("rbox", (0, -.03, .05), (.4, .03, .4), .001, sub=True, k=0)                                 # telapak rata
    info = dict(height=H, heads=k, chin=chin, head_h=h, scale_len=Ls, scale_thick=Wt, hand_len=hl)

    joints = dict(hips=(0, hip_y + .01 * Ls, 0), spine=(0, Y(1.03) + .0, 0), chest=(0, Y(1.17), 0), neck=(0, nb, 0),
                  head=(0, chin + .15 * h, 0), head_top=(0, H, 0), shoulder=tuple(S), elbow=tuple(E), wrist=tuple(Wr),
                  hand_tip=tuple(Wr + d * hl * .5), hip=tuple(hp), knee=tuple(kn), ankle=tuple(an), toe=tuple(toe),
                  radius=dict(torso=.085 * Wt, neck=.045 * Wt, head=.13 * h / .2333, arm=.035 * Wt * limb, leg=.055 * Wt * limb))
    if hands:
        hp_ = m.part("hands", res=hl / 70, mat=hand_mat or mat, smooth=1)
        m.hand(hp_, tuple(Wr), direction=d, palm=pn, length=hl, pose=hands, style=hand_style, glove=glove, cuff=cuff)
        joints["hand_tip"] = tuple(m.hands["L"]["joints"]["middle"][0])
    else:
        b.add("ellipsoid", tuple(Wr + d * hl * .3), (hl * .30, hl * .30, hl * .13), mirror=True, k=.01)
    return b, joints, info
