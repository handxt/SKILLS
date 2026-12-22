# Checklist sebelum export (semua wajib lolos)
Salin hasilnya (angka) ke laporan akhir.

## A. Tangan
- [ ] Render close-up `zoom=(wrist,.13)`: 5 jari per tangan, panjang bertingkat, kelingking terpendek, jempol di sisi benar, celah antar jari terlihat.
- [ ] `audit()` tanpa peringatan tangan; tangan tidak raksasa/kerdil dibanding kepala.
- [ ] Sarung tangan: manset menyatu dengan lengan, jari tetap terbaca.

## B. Volume (tidak gepeng)
- [ ] Angka tinggi kepala + dimensi ditulis sebelum coding.
- [ ] Render sudut -90 dan 180: dada, perut, bokong, betis, kepala punya kedalaman; pakaian besar (celana gombrong, ruffle, jubah) bervolume.
- [ ] `audit(style)` tanpa GEPENG/PIPIH.
- [ ] Bentuk khas dari referensi (topi runcing, lonceng, ekor mantel) tidak membuat badan jadi tipis.

## C. Rest pose
- [ ] Bind pose = pose di referensi (T-pose tegak boleh). `validate()["rest_arm_angle_deg"]` sesuai.
- [ ] `render(anim="idle", view=0)`: lengan turun wajar dari bind pose, tangan menggantung, siku tidak patah, bahu tidak runtuh.
- [ ] `render(bones=True)`: sendi di dalam badan (bahu, siku, pergelangan, pinggul, lutut, mata kaki).

## D. Root motion
- [ ] Tulang `root` ada (`manifest.json`: `root_motion: true`).
- [ ] `check_motion()`: walk 1.2-1.6 m/s, run 3-5 m/s, `foot_slide_ratio` < .3, `min_sole_y` >= -.003.
- [ ] `render(anim="walk"/"run", view=-90)`: kaki di garis lantai, lutut ke depan.
- [ ] Versi in-place (`root_motion=False`) diekspor jika dibutuhkan engine.

## E. Umum
- [ ] `validate()`: `open_edges` 0, triangle sesuai budget.
- [ ] Semua varian dirender (`wear=`). Minimal 2 putaran kritik.
- [ ] Laporan jujur: keterbatasan (voxel, UV kotak, weight otomatis, tanpa IK) dan apa yang belum dicek.
