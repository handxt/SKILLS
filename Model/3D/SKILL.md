---
name: 3d-model
description: Membuat model 3D game-ready (karakter modular dengan tangan berjari, bisa ganti baju/rambut, hewan, senjata, prop, kendaraan, bangunan) dari deskripsi atau FOTO REFERENSI, lengkap dengan rig (bind T-pose/A-pose), root motion, animasi (idle, walk, run, jump, attack, wave), dan export GLB/OBJ/STL/PLY/FBX/USD. Gunakan setiap kali pengguna minta model 3D, karakter, aset game, skin/outfit, rigging, atau animasi 3D, walau tidak menyebut formatnya.
---

# Skill 3D Model

## Baca sesuai kebutuhan
| Kapan | File |
|---|---|
| Selalu | `IMPORTANT.md` (4 gerbang wajib), `config/config.json` |
| Karakter manusia/humanoid, ada foto referensi | `references/proportions.md` (anti-gepeng) |
| Tangan, sarung tangan, jari | `references/hands.md` |
| Rig, bind pose, root motion, klip | `references/rig-animation.md` |
| Gaya, siluet, warna | `references/art-direction.md` |
| Baju, rambut, item ganti-pasang | `references/modular.md` |
| FBX/USD, Unity/Unreal/Godot | `references/export-formats.md` |
| Sebelum export | `references/qa-checklist.md` |

## Alur kerja
1. **Analisis referensi/brief**: subjek, gaya, tinggi (m), platform, item ganti-pasang, animasi, BIND POSE dalam referensi (T/A). Ukur proporsi dari gambar dalam satuan kepala. Foto 2D hanya memberi lebar; kedalaman dikarang dari tabel (`proportions.md`). Tulis angka dan asumsi.
2. **Badan**: `base_body(m, height, heads, pose=...)` (ber-volume, tangan berjari), atur pengali agar mirip referensi. Render depan + SAMPING + belakang, jalankan `m.audit(style)`.
3. **Wajah, rambut, pakaian, aksesori** sebagai part terpisah (shell di atas badan; benda besar punya volume Z).
4. **Detail gratis triangle**: `folds`, `rough`, `paint`.
5. **Rig + animasi**: `m.humanoid(joints)`; `m.animate()`. Rig menyesuaikan bind pose dan membuat root motion otomatis.
6. **Gerbang wajib** (IMPORTANT.md A-D): `audit()`, close-up tangan, `render(anim=...)` (idle depan, walk/run samping), `check_motion()`.
7. **Lihat semua PNG**, kritik, perbaiki. Minimal 2 putaran.
8. `validate()`, `export()` (root motion + in-place bila perlu), laporkan triangle, daftar part, animasi, angka audit/motion, dan keterbatasan.

Contoh kerja lengkap: `examples/character.py` (T-pose, tangan berjari, modular, animasi). Salin lalu ubah, jangan mulai dari nol.

## API
```python
from mesh3d import Model; from humanoid import base_body
m = Model("nama")
body, joints, info = base_body(m, height=1.75, heads=7.5, pose="T",      # "T" | "A"
        shoulder=1, hips=1, depth=1, limb=1, head=1, leg=1,      # pengali bentuk
        hands="relaxed", hand_style="realistic", glove=1.0, cuff=None)    # open|relaxed|grip|fist|point; realistic|cartoon|mitten
body.add(kind, *args, mat="skin", k=.03, mirror=False, sub=False)         # tambah bentuk bila perlu
top = m.part("tshirt", slot="top", shell=body, offset=.012, mat="cloth_blue")
top.region(kind, *args, mirror=False, sub=False)      # area yang ditutupi (region >= badan + offset!)
top.folds(center, axis, radius, amp, freq, mirror=False); top.rough(amp, scale)
hair = m.part("hair", rigid="head", mat="hair_brown") # ikut satu tulang, tidak melar
m.paint(body, center, radius, (r, g, b), strength, mirror=False)
m.hand(part, wrist, direction, palm, length, pose, side="both", style=..., glove=..., cuff=...)  # tangan manual (jarang perlu)
m.humanoid(joints, fingers=True, root=True); m.animate()   # atau animate("idle","walk")
m.build()            # None=otomatis (mobile/prop), "pc_game", "render", angka, 0=tanpa reduce
m.audit("realistic"|"stylized"|"chibi")   # volume + tangan (anti-gepeng)
m.check_motion()                          # root motion, slide kaki, lantai
m.validate()
m.export("output", ("glb", "obj"), split=True, root_motion=True)
m.render("p.png", wear=("jacket",)); m.render("w.png", anim="walk", view=-90)
m.render("tangan.png", zoom=(wrist_xyz, .13), views=(0, -90)); m.render("b.png", bones=True)
```
| kind | argumen |
|---|---|
| sphere | pusat, radius |
| ellipsoid | pusat, (rx,ry,rz) rz = setengah kedalaman |
| capsule | titik_a, titik_b, radius_a, radius_b |
| rbox | pusat, (setengah_x,y,z), radius_sudut |
| torus | pusat, radius_besar, radius_tabung (horizontal, bulat: bukan untuk pinggang elips) |

`k` = kehalusan sambungan (0 tajam). `sub=True` memotong apa yang ditambahkan sebelumnya. `mirror=True` menyalin ke -X.
Benda mati (senjata, prop, bangunan): cukup `part` + `add` + `build` + `export`, tanpa rig.

## Hemat triangle
- Budget: karakter mobile 10k, PC 30k, prop tanpa rig 2k. Tangan berjari: cek `validate()["parts"]["hands"]["tris"]`, targetnya 10-20% dari total (atur `detail` 1.5-3) atau pakai `style="mitten"`/`fingers=False` di mobile.
- Perbaiki urutan ini dulu: siluet, volume/proporsi, warna, `paint`, baru geometri.
- `detail=` mengatur jatah per part. Varian cadangan tidak memakan jatah outfit default.
- Build mesh halus (res kecil) lambat: karakter lengkap bisa 2 menit. Jalankan di foreground, jangan ulang tanpa perlu.
