<div align="center">

# ◆ SKILLS ◆

### Kumpulan skill AI — rapi, modular, siap pakai

Skill untuk membuat aset & sistem game dari deskripsi atau foto referensi:
model 3D game-ready lengkap dengan rig dan animasi, dan (segera) motion.

<br/>

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Output](https://img.shields.io/badge/Output-GLB%20·%20OBJ%20·%20FBX-lightgrey?style=flat-square)

</div>

---

## 📦 Isi Repo

| Jalur | Skill | Status |
|---|---|---|
| [`Model/3D`](Model/3D/README.md) | **3D Model** — karakter modular, tangan berjari, rig T/A-pose, root motion, animasi, export GLB/OBJ/FBX/USD | ✅ Tersedia |
| `Motion/` | Motion / animasi | 🔲 Segera |

## ◆ Model / 3D — Sorotan

- **Anti-gepeng** — kedalaman Z dihitung dari tabel proporsi anatomi, bukan ditebak dari foto depan.
- **Tangan anatomis** — 5 jari, 3 ruas, lengkap dengan tulang jari (`m.hand()`).
- **Bind pose bebas** — T-pose / A-pose dihormati; rig yang menyesuaikan, bukan modelnya.
- **Root motion** — walk/run bergerak maju tanpa meluncur, kaki tetap di lantai.
- **Modular** — badan, rambut, pakaian, sepatu, dan tangan sebagai part terpisah yang bisa ganti-pasang.
- **Gerbang QA wajib** — `audit()`, close-up tangan, render animasi, `check_motion()` sebelum export.

## ▶ Mulai Cepat

```bash
# masuk ke skill 3D
cd Model/3D

# kebutuhan: Python 3.9+ dan numpy (Blender 4.x hanya untuk FBX/USD)
pip install numpy

# contoh lengkap: karakter modular + rig + animasi (± 2 menit)
python examples/character.py output
```

Contoh hasil jadi ada di [`Model/3D/examples/output/jester/`](Model/3D/examples/output/jester/)
(`jester_mobile.glb`, `jester_modular.glb`, `jester_texture.png`).

## 🗂 Struktur

```text
SKILLS/
├── README.md                     ← kamu di sini
├── LICENSE                       ← MIT
├── Model/
│   └── 3D/                       ← skill 3D Model (name: 3d-model)
│       ├── SKILL.md              ← instruksi utama skill
│       ├── IMPORTANT.md          ← 4 gerbang wajib (A–D)
│       ├── SYSTEM_PROMPT.md
│       ├── config/ materials/
│       ├── references/           ← proportions, hands, rig, QA, export, dll.
│       ├── scripts/              ← mesh3d, humanoid, hands, rig, blender_convert
│       └── examples/             ← character.py + output/jester
└── Motion/                       ← segera
```

## ◆ Cara Pakai Skill-nya

1. Baca [`Model/3D/SKILL.md`](Model/3D/SKILL.md) dan wajib [`Model/3D/IMPORTANT.md`](Model/3D/IMPORTANT.md).
2. Salin [`Model/3D/examples/character.py`](Model/3D/examples/character.py), ubah angkanya — jangan mulai dari nol.
3. Render, kritik, perbaiki (minimal 2 putaran), lalu `validate()` → `export()`.

Contoh permintaan:

> “Buatkan karakter jester dari foto ini, T-pose, bisa jalan dan lari.”
>
> “Buatkan ksatria chibi, armor bisa dilepas, 2 model rambut, animasi idle dan attack.”

## ⚖ Lisensi

[MIT](LICENSE) — bebas dipakai, disalin, diubah, dan disebarluaskan, termasuk untuk komersial.
Tetap cantumkan nama `handxt` pada salinan yang signifikan.

---

<div align="center">
<sub>dibuat oleh <a href="https://github.com/handxt">handxt</a> · SKILLS / Model / 3D</sub>
</div>
