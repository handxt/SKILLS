# Tangan & jari
Tangan buatan lama gagal karena: jari dibuat dari kapsul kasar di part `res` .009 (jari tebal 1.5 cm hilang atau menyatu), jumlah/panjang jari asal, jempol salah tempat, tanpa tulang jari. DILARANG membuat tangan manual dengan elipsoid/kapsul acak. Pakai `m.hand()`.

## Pakai
```python
hp = m.part("hands", res=.0027, mat="skin")            # part khusus tangan, res halus (ukuran voxel <= panjang_tangan/70)
m.hand(hp, wrist, direction=(1,0,0), palm=(0,-1,0), length=.19, pose="relaxed")   # sisi kiri (+X), kanan otomatis
m.humanoid(joints)                                     # tulang jari dibuat otomatis (thumb/index/middle/ring/pinky x 3 ruas)
```
`base_body(..., hands="relaxed")` sudah memanggilnya. Parameter:
| Param | Isi |
|---|---|
| `wrist`, `direction`, `palm` | T-pose kiri: direction (1,0,0), palm (0,-1,0) (telapak ke bawah, jempol ke depan +Z). Pose-A: arah lengan, palm tegak lurus arah itu |
| `length` | pergelangan -> ujung jari tengah. Dewasa .108 x tinggi (1.75 m -> .19). Chibi/kartun lebih kecil |
| `pose` | `open` (rentang), `relaxed` (default, jari melengkung bertingkat), `grip` (pegang senjata), `fist`, `point` |
| `style` | `realistic`, `cartoon` (jari pendek tebal), `mitten` (4 jari menyatu + jempol, untuk chibi/mobile) |
| `glove` | >1 menebalkan (sarung tangan, mis. 1.1); `cuff=(panjang, radius)` dalam satuan panjang tangan: manset |
| `mat` | material, mis. `"rubber"` hitam untuk sarung tangan |
`m.hand` otomatis menghaluskan `res`, menaikkan `detail` (jatah triangle) dan memberi peringatan bila jari terlalu tipis/menempel.

## Anatomi yang dikodekan (relatif panjang tangan Lh)
- 5 jari, 3 ruas per jari (jempol: metakarpal + 2). Ruas jari tengah proksimal .475 : tengah .29 : distal .235.
- Panjang relatif jari tengah: telunjuk .90, tengah 1.0, manis .92, kelingking .74. Kelingking lebih tipis (.8x).
- Pangkal jari (knuckle) ada di ~.47Lh dari pergelangan; telapak = .47-.5Lh. Lebar telapak ~.4Lh. Tebal telapak ~.14Lh.
- Jempol berpangkal di sisi telapak dekat pergelangan, mengarah ke depan-samping ~30-50 derajat, ujung sampai pangkal telunjuk. Jempol lebih tebal dari jari.
- Jari meruncing ke ujung (radius ujung ~.7 radius pangkal). Tangan rileks: jari melengkung bertingkat (kelingking paling melengkung), tidak lurus kaku seperti sisir, tidak menyatu.
- Celah antar jari >= .8 voxel `res`, kalau tidak jari menyatu: perkecil res atau naikkan `spread`.

## Kesalahan yang dulu terjadi -> cegah
| Gejala | Penyebab | Perbaikan |
|---|---|---|
| Jari aneh/cacat | dibuat manual | pakai `m.hand` |
| Jari hilang di mesh | `res` terlalu kasar | part tangan sendiri, res <= Lh/70 |
| Jari lengket | spread kecil / res kasar | `spread=1.5`, res lebih halus |
| Tangan raksasa/kerdil | `length` salah | .108 x H; cek render close-up bersama kepala |
| Jari jadi bubur saat animasi | bobot kasar | biarkan `fingers=True`; jari ikut tulang `index_1_L` dst |
| Jari tertekuk arah salah | bind pose bukan telapak-ke-bawah | T-pose: palm (0,-1,0) |
| Triangle jari habis | `detail` kecil | tangan harus ~10-20% dari total triangle (cek `validate()`, atur `detail` 1.5-3) |
Mobile sangat hemat: `m.humanoid(joints, fingers=False)` (jari tidak di-rig, ikut tulang tangan) atau `style="mitten"`.

## Wajib dicek
`m.render("tangan.png", zoom=(wrist, .13), views=(0, -90))` lalu lihat: 5 jari, panjang bertingkat, jempol di sisi benar, kelingking paling pendek, celah terlihat, tidak ada jari ekstra/hilang. Ulangi tanpa zoom agar skala tangan terhadap badan pas.
