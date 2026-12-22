# Biar terasa dibuat artist
Untuk volume/kedalaman dan proporsi dari foto referensi: `proportions.md`. Untuk tangan: `hands.md`.
Model kelihatan "buatan mesin" kalau terlalu simetris, terlalu mulus, warnanya rata, dan bentuknya seragam.

## Checklist
- **Siluet**: kenali karakter dari bayangan hitamnya. Beri 1 bentuk ikonik (jambul, syal, sepatu besar).
- **Besar-sedang-kecil** ~70/25/5: jangan sebar detail merata.
- **Lurus lawan lengkung**: sisi luar betis melengkung, sisi dalam lebih lurus.
- **Asimetri kecil**: poni menyapu satu arah, aksesori sebelah, lengan beda 2 derajat. Badan dasar tetap simetris agar rig rapi.
- **Lipatan hanya di tempat masuk akal**: siku, lutut, pinggang, pergelangan. `amp` .003-.006.
- **Warna tidak rata**: rona di pipi, hidung, tangan; aus di lutut; debu di sepatu (`paint`, kekuatan .4-.8).
- **Material beda rasa**: kain kasar, kulit sedang, logam halus (roughness).

## Proporsi (H = tinggi total, h = tinggi kepala)
| Gaya | Jumlah kepala | Catatan |
|---|---|---|
| Chibi | 2-3.5 | mata rendah dan lebar, tangan sederhana |
| Kartun | 4-5.5 | tangan dan kaki agak besar |
| Realistis | 7-8 | dagu .87H, bahu .82H, pangkal paha .50H, lutut .28H |
| Heroik | 8-9 | bahu 3h, pinggang ramping |

Chibi/anime tetap bervolume: kepala besar bukan alasan menipiskan torso (lihat `proportions.md`).
Mata di tengah kepala, jarak antar mata selebar satu mata. Siku sejajar pinggang, pergelangan sejajar pangkal paha.
Tungkai selalu meruncing. Hewan berkaki empat: rongga dada + pinggul, kaki belakang berbentuk Z.

## Kalau hasil jelek
| Gejala | Perbaikan |
|---|---|
| Seperti balon | radius lebih beda antar ujung, `k` diperkecil |
| Sambungan kelihatan | `k` diperbesar |
| Detail hilang | `res` diperkecil, tebal >= 2x `res` |
| Kulit nembus baju | `offset` diperbesar |
| Dua baju saling tembus | lapisan luar `offset` >= lapisan dalam + .007 |
