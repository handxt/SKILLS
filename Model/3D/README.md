<div align="center">

# ◆ Model / 3D ◆

### Skill: `3d-model` — model 3D game-ready dari deskripsi atau foto referensi

Karakter modular dengan tangan berjari, rig bind pose bebas (T/A), root motion,
animasi (idle, walk, run, jump, attack, wave), dan export GLB / OBJ / STL / PLY / FBX / USD.

<br/>

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Format](https://img.shields.io/badge/Export-GLB%20OBJ%20FBX%20USD-lightgrey?style=flat-square)

</div>

---

## ▶ Coba

```bash
pip install numpy
python examples/character.py output      # ± 2 menit
```

> Blender 4.x hanya dibutuhkan untuk export FBX/USD (`scripts/blender_convert.py`).

## ◆ Yang Baru

- `scripts/humanoid.py` — `base_body()` badan ber-volume (anti-gepeng), T/A-pose.
- `scripts/hands.py` + `Model.hand()` — tangan anatomis 5 jari + tulang jari.
- `Rig` — bind pose otomatis disesuaikan (retarget), tulang `root`, root motion tersinkron dengan kaki, ground lock.
- `Model.audit()` (volume + tangan), `Model.check_motion()`, render `zoom=` / `bones=` / `view=`.

## ◆ Contoh Permintaan

- “Buatkan karakter jester dari foto ini, T-pose, bisa jalan dan lari.”
- “Buatkan ksatria chibi, armor bisa dilepas, 2 model rambut, animasi idle dan attack.”
- “Tambah topi ke karakter tadi dan animasi menari.”

## 🗂 Isi Folder Ini

| Jalur | Isi |
|---|---|
| [`SKILL.md`](SKILL.md) | Instruksi utama skill (`name: 3d-model`) |
| [`IMPORTANT.md`](IMPORTANT.md) | 4 gerbang wajib A–D sebelum export |
| [`SYSTEM_PROMPT.md`](SYSTEM_PROMPT.md) | Prompt sistem perannya |
| `config/config.json` | Satuan, gaya, budget triangle, resolusi |
| `materials/materials.json` | Palet material bawaan |
| `references/` | `proportions`, `hands`, `rig-animation`, `art-direction`, `modular`, `export-formats`, `qa-checklist` |
| `scripts/` | `mesh3d.py`, `humanoid.py`, `hands.py`, `rig.py`, `blender_convert.py` |
| `examples/character.py` | Contoh kerja lengkap — salin lalu ubah, jangan mulai dari nol |
| `examples/output/jester/` | Contoh hasil versi lama: `jester_mobile.glb`, `jester_modular.glb`, `jester_texture.png` |

## ⚖ Lisensi

[MIT](../../LICENSE) — lihat root repo [`SKILLS`](../../README.md).
