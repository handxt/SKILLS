# Karakter modular
## Aturan
1. `body` = badan polos utuh. Jangan gabungkan baju atau rambut ke badan.
2. Pakaian = `shell=body` + `region(...)`, otomatis pas dengan badan dan bergerak bersama.
3. Satu `slot` satu item dipakai. Varian cadangan: `default=False`.
4. Item kaku (rambut, mata, helm, kacamata): `rigid="head"`. Senjata: `rigid="hand_R"`.
5. Sepatu, armor, tas boleh bentuk bebas (`add`) tanpa shell.
6. Tangan = part `hands` sendiri (dari `m.hand`/`base_body`). Sarung tangan: `glove=1.1`, `mat`, `cuff` pada `m.hand`, bukan shell.
7. Region pakaian harus >= badan + `offset` di semua sisi (termasuk belakang bokong/lutut), kalau tidak kulit bolong.

Slot umum: hair, face, top, bottom, shoes, gloves, hat, back.
Urutan offset (dalam ke luar): celana .011, kaos .019, jaket .026.

## Hasil export
- `<nama>.glb`: outfit default + skeleton + animasi.
- `parts/<part>.glb`: tiap item + skeleton yang sama (tanpa animasi).
- `manifest.json`: slot, default, dan `hides` = potongan badan yang disembunyikan saat item dipakai.

`<nama>.glb` sengaja berisi badan lengkap. Di engine, sembunyikan node `hides` milik semua item yang dipakai supaya kulit tidak tembus dan triangle hemat.

## Pasang di engine
Saat impor item dari `parts/`, hubungkan SkinnedMesh-nya ke skeleton karakter (cocokkan nama tulang), jangan pakai skeleton bawaan file item.
Cek tiap varian dengan `render(..., wear=("nama",))`.
