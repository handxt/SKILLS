# Rig dan animasi
## Skeleton
`m.humanoid(joints)` membuat tulang: `root` (lantai), hips, spine, chest, neck, head, shoulder/upperarm/forearm/hand (L,R), thigh/shin/foot (L,R), dan bila `m.hand()` dipakai 15 tulang jari per tangan (`index_1_L` ... `pinky_3_R`, `thumb_1_L`...).
Isi `joints` sisi kiri (+X) saja: hips, spine, chest, neck, head, head_top, shoulder, elbow, wrist, hand_tip, hip, knee, ankle, toe, dan opsional `radius` (torso, neck, head, arm, leg). `base_body()` mengisinya otomatis.
Sendi harus tepat di dalam bentuk badan: cek `m.render(..., bones=True)`.
Makhluk lain: `m.bone(nama, parent, head, tail, radius)` (parent lebih dulu) dan klip sendiri lewat `m.rig.add_clip`.

## BIND POSE (rest pose) bebas
Model boleh T-pose tegak, pose-A, atau pose lain. Jangan memodelkan ulang lengan hanya demi animasi. Ikuti referensi: referensi T-pose -> bind T-pose.
Rig menghitung sendiri (lihat `rig.py`):
- `Q`: rotasi dari bind pose ke "menggantung lurus" (lengan atas, lengan bawah, tangan, paha, betis),
- `A`: frame sumbu tulang, supaya flex siku/lutut/jari memakai sumbu benar walau tulang horizontal.
Klip ditulis kanonik (semua menggantung lurus): `R = Rel @ A @ R_kanonik @ A.T`. Hasil: dari bind T-pose, idle langsung berlengan turun ~10 derajat, tangan menggantung, jari melengkung ke arah telapak.
`m.validate()["rest_arm_angle_deg"]` menunjukkan sudut bind lengan (90 = T, ~35-55 = A). Cek render `anim="idle"` dari depan: lengan harus turun wajar, siku tidak patah, bahu tidak runtuh. Bahu T-pose turun 80 derajat memang paling berat: bila lengan atas terlihat menyusut di ketiak, perbesar bola bahu (`sphere` delta) atau pakai pose-A 35-45 derajat jika referensi tidak mewajibkan T.

## Rotasi kanonik (derajat x,y,z)
x negatif = ayun ke depan; `shin` x positif = lutut menekuk; lengan kiri z positif = menjauh dari badan (kanan: negatif); jari kiri z negatif = menggenggam, kanan z positif. Fungsi `_grip(p, derajat)` menggenggam semua jari.

## Root motion (horizontal)
- Tulang `root` di lantai membawa gerak maju (+Z) dan tinggi. `hips` hanya bob/goyang lokal.
- Klip `loco=True` (walk, run): kecepatan root dihitung otomatis dari titik telapak yang menapak, jadi kaki tidak meluncur. Fase tapak di klip dibuat LINEAR (`_stride`) agar kecepatan kaki konstan: jangan ganti dengan sinus murni, slide akan naik.
- `ground=True`: tinggi root dikunci per frame supaya telapak terendah tepat di y=0 (tidak melayang, tidak menembus).
- Lompat: tinggi udara lewat offset root (elemen ketiga dari fungsi klip).
- `m.export(..., root_motion=False)` membuat versi in-place (tanpa gerak maju) untuk engine yang menggerakkan karakter lewat kode. Sediakan KEDUANYA bila tidak jelas.
- `m.check_motion()`: `speed_mps` (walk ~1.2-1.6, run ~3-5), `foot_slide_ratio` (target < .3), `min_sole_y` (>= -0.003), `max_lowest_y` (0 untuk klip menapak).

## Membuat klip baru
`m.rig.add_clip("dance", fn, dur, loco=False, ground=True)` dengan `fn(t 0..1) -> (rotasi_kanonik_per_tulang, offset_hips[, offset_root])`, lalu `m.animate("dance")`. Atau tambah di `CLIPS` dalam `scripts/rig.py`.
Loop: nilai di t=0 harus sama dengan t=1.

## Biar gerakannya hidup
Anticipation sebelum aksi, follow-through sesudahnya; geser fase antar tulang; easing; kiri dan kanan jangan kembar.

## Cek wajib
1. `render(anim="idle", view=0)`: lengan turun dari bind pose, tangan menggantung wajar.
2. `render(anim="walk", view=-90)` dan `run`: lutut menekuk ke depan, kaki menapak di garis lantai, baju tidak tembus.
3. `check_motion()` lolos angka di atas.
4. Klip yang memakai tangan (attack, wave): jari menggenggam/terbuka tanpa bengkok aneh.

## Batasan
Tanpa IK (slide kecil tersisa), ekspresi wajah tidak di-rig, rambut/kain tidak berayun.
