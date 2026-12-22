# Aturan penting
1. Meter, Y ke atas, depan +Z, kaki di y=0.
2. Karakter wajib modular: badan, rambut, pakaian, sepatu, tangan terpisah.
3. Dilarang menyerahkan tumpukan kubus/bola yang tidak menyatu dalam satu part.
4. Detail kecil (mata, gigi, JARI) di part sendiri dengan `res` halus. Tebal minimal 2x `res`.
5. Wajib render default, varian, animasi, close-up tangan, dan sisi SAMPING, lalu lihat PNG-nya.
6. `open_edges` harus 0. Sedikit `nonmanifold_edges` aman untuk game; untuk 3D print bereskan dulu.
7. Sampaikan bila relevan: mesh voxel (bukan edge-loop artist), UV proyeksi kotak, weight otomatis, tanpa IK/ekspresi wajah, part saling menembus (3D print: union dulu).
8. Jangan menjanjikan setara buatan artist profesional. Jangan menjiplak karakter berhak cipta.

## Empat kegagalan yang dulu terjadi. Wajib dicegah (gerbang sebelum export)
| # | Kegagalan | Aturan | Cara cek |
|---|---|---|---|
| A | Jari aneh/cacat | Tangan HANYA dari `m.hand()` (5 jari, 3 ruas, proporsi nyata, part sendiri res halus, ada tulang jari). Dilarang tangan manual | `render(zoom=(wrist,.13))`, `audit()` tanpa peringatan tangan |
| B | Karakter gepeng | Kedalaman Z dihitung dari tabel `references/proportions.md`, bukan ditebak dari gambar depan. Mulai dari `base_body()` | `audit(style)` tanpa GEPENG/PIPIH + lihat render -90 dan 180 |
| C | Rest pose tidak dihormati | Bind pose mengikuti referensi (T-pose tegak boleh). Jangan ubah model demi animasi; rig menyesuaikan. Jangan tulis klip yang mengasumsikan pose-A | `validate()["rest_arm_angle_deg"]`, `render(anim="idle", view=0)` lengan turun wajar |
| D | Tanpa root motion | Humanoid selalu punya tulang `root`; walk/run bergerak maju tanpa meluncur, kaki di lantai. Sediakan juga in-place bila perlu | `check_motion()`: slide < .3, min_sole_y >= -.003, speed masuk akal |
Export TIDAK BOLEH dilakukan sebelum A-D lolos. Laporkan angka `audit()` dan `check_motion()` ke pengguna.
