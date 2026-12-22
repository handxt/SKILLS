# Proporsi & volume (anti-gepeng)
Penyebab karakter gepeng: referensi hanya tampak DEPAN, lalu AI memberi sumbu Z (kedalaman) kecil atau acak.
Tubuh manusia adalah elips, bukan papan. Lebar (X) selalu diukur dari gambar, kedalaman (Z) WAJIB dihitung dari tabel ini.

## Langkah wajib saat memakai foto referensi
1. Ukur dari gambar, dalam satuan tinggi kepala (h): tinggi total, lebar bahu, lebar pinggang, lebar pinggul, panjang lengan, panjang kaki, ukuran tangan/sepatu/topi. Tulis angkanya sebelum menulis kode.
2. Tentukan `heads` (tinggi total / tinggi kepala). Contoh: badan 5.5 kepala + topi runcing: hitung kepala TANPA topi.
3. Foto cuma satu sisi: KARANGAN sisi samping dari tabel di bawah. Jangan membuat badan setipis siluet depan.
4. Pakai `base_body(m, height, heads, pose=...)` sebagai dasar (sudah ber-volume), lalu atur pengali `shoulder`, `hips`, `head`, `leg`, `limb`. Jangan menyusun badan dari nol kecuali bentuknya bukan manusia.
5. Pakaian besar (celana gombrong, jubah, kerah ruffle, ekor mantel) harus punya VOLUME 3D: lebar Z sama dengan lebar X kira-kira, bukan lembaran datar. Kain datar hanya untuk pita/kain tipis sengaja.
6. Jalankan `m.audit(style)`. Setiap baris `GEPENG`/`PIPIH` WAJIB diperbaiki. Lihat render sudut -90 (samping) dan 180 (belakang), bukan hanya depan.

## Kedalaman/lebar (rasio Z/X, diukur `audit()` dari mesh)
| Bagian | Target realistis | Batas minimum audit: realistis / stylized / chibi |
|---|---|---|
| Dada, pinggang | .65-.75 | .55 / .50 / .55 |
| Pinggul (dengan bokong) | .75-1.0 | (tidak dicek, tetap lihat render samping) |
| Kepala (depan-belakang / lebar) | 1.1-1.3 | .78 / .75 / .80 |
| Leher | ~1.0 | .75 |
| Lengan atas, lengan bawah, paha, betis (min/maks penampang) | .85-1.0 | .62 / .58 / .62 |
Di bawah batas = PERINGATAN GEPENG/PIPIH, wajib diperbaiki. Target tetap yang dikejar, minimum hanya jaring pengaman.

## Dimensi dewasa 1.75 m (7.5 kepala), meter
Lebar x kedalaman: dada .33 x .23, pinggang .28 x .20, pinggul .34 x .24, leher .12 bulat, paha atas diameter .18 bulat, lutut .11, betis .12 x .12, pergelangan kaki .07, lengan atas diameter .10, lengan bawah .08, pergelangan tangan .055 x .04.
Kepala: tinggi 1.0h, lebar .65-.75h, depan-belakang .85-.95h. Kaki: panjang .15H, lebar .10, tinggi di mata kaki .07.
Tangan: panjang .108H (lihat `hands.md`). Lebar bahu (sendi) .37-.40, bahu delta .46.
Tinggi dari lantai (fraksi H): dagu .87, bahu .81, dada .73, pinggang .62, pangkal paha .52, lutut .285, mata kaki .04.

## Silhouette samping (sering terlupa)
Dada maju, punggung sedikit melengkung, bokong menonjol ke belakang, betis menonjol ke belakang, lutut ke depan, kaki lebih panjang ke depan (tumit di belakang mata kaki), kepala maju sedikit di depan bahu. Sisi samping yang lurus seperti papan = gepeng.

## Gaya (tinggi total H, `heads`)
Realistis 7-8, heroik 8-9, kartun 4-5.5, chibi 2-3.5. Makin sedikit kepala, makin pendek anggota gerak TAPI badan tetap tebal (`base_body` memakai skala tebal = skala panjang^0.8). Kepala besar bukan alasan menipiskan torso.
