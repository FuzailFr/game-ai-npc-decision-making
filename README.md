# Sistem Pengambilan Keputusan NPC pada Survival Game

Proyek ini menerapkan empat algoritma pengambilan keputusan otonom untuk karakter *Non-Player Character* (NPC) di dalam *Survival Game*. Seluruh mekanisme dikembangkan dari awal memakai pustaka standar Python tanpa pustaka AI eksternal seperti `scikit-learn`, `scikit-fuzzy`, `py_trees`, ataupun `numpy`.

## Kebutuhan Sistem dan Berkas

NPC dirancang agar mampu bertahan hidup, menghadapi musuh, mengelola persediaan ransum serta material, dan menyesuaikan perilaku saat kondisi permainan berubah. Seluruh kode dirangkum ke dalam satu berkas agar mudah dijalankan dan diperiksa:

- [`survival_npc_ai.py`](survival_npc_ai.py) berisi struktur data `NPCState` serta `ActionType`, keempat kelas agen AI, fungsi uji mandiri `run_self_checks()`, dan simulasi perbandingan.
- [`README.md`](README.md) merangkum cara kerja tiap algoritma, perbandingan metode, serta hasil simulasi.

## Cara Menjalankan

Pastikan Python versi 3.8 atau lebih baru sudah terpasang, lalu jalankan perintah berikut:

```bash
git clone https://github.com/FuzailFr/game-ai-npc-decision-making.git
cd game-ai-npc-decision-making
python survival_npc_ai.py
```

## Penjelasan Empat Pendekatan AI

### 1. Decision Tree (`DecisionTreeAgent`)

Algoritma ini mengevaluasi kondisi permainan melalui pohon biner berisi simpul syarat (`ConditionNode`) dan simpul aksi (`ActionNode`). Simpul akar langsung memeriksa jarak musuh (< 15 meter) karena ancaman fisik menuntut keputusan seketika sebelum urusan lain.

Ketika bahaya mendekat, NPC memilih `Flee` jika darahnya di bawah 30 atau tidak membawa senjata. Jika bersenjata, NPC menyerang (`Attack`) saat stamina di atas 25 atau memilih `Defend` saat lelah. Ketika area aman, pohon terlebih dahulu mengecek pemulihan darah, tingkat kelaparan (> 60 untuk `Eat` atau `Forage`), lalu menentukan `Rest` atau `Gather Resources`.

### 2. Behaviour Tree (`BehaviourTreeAgent`)

*Behaviour Tree* menyusun perilaku ke dalam blok modular yang mengembalikan status `SUCCESS`, `FAILURE`, atau `RUNNING`. Kelas `Sequence` berjalan dengan logika `AND` yang langsung berhenti apabila satu syarat gagal, sedangkan `Selector` berjalan berurutan berdasarkan prioritas sampai satu cabang berhasil.

Cabang pada `BehaviourTreeAgent` dievaluasi dari urutan paling genting:
1. Kabur darurat (`Emergency Flee` atau `Unarmed Flee`) jika ancaman dekat dan HP kritis atau tidak bersenjata.
2. Pertarungan (`Combat Engagement`) untuk menentukan `Attack` atau `Defend`.
3. Kebutuhan hidup (`Survival Needs`) mencakup pemulihan HP, makan/berburu saat lapar, dan istirahat malam atau kelelahan.
4. Aktivitas aman (`Gather` dan `Patrol`) ketika tidak ada kebutuhan mendesak.

### 3. Fuzzy Logic (`FuzzyLogicAgent`)

Untuk menghindari batas keputusan yang terlalu kaku, sistem fuzzy model Mamdani memetakan masukan `Health`, `ThreatDanger` (konversi jarak musuh), dan `Hunger` ke derajat keanggotaan $[0, 1]$ memakai fungsi segitiga (`trimf`) dan trapesium (`trapmf`). Sebelas aturan `IF-THEN` dievaluasi memakai operator `min`, digabungkan memakai `max`, lalu diubah kembali menjadi nilai tegas lewat defuzzifikasi *Centroid*:

$$z^* = \frac{\sum_{z=0}^{100} z \cdot \mu(z)}{\sum_{z=0}^{100} \mu(z)}$$

Nilai akhir $z^*$ memetakan tindakan NPC secara berurutan: di bawah 22 memicu `Flee`, rentang 22 sampai 42 memilih `Defend`, rentang 42 sampai 62 memilih `Attack`, rentang 62 sampai 80 memilih `Eat` atau `Forage`, dan di atas 80 memilih `Rest` atau `Gather Resources`.

### 4. Markov Systems (`MarkovDecisionAgent`)

Pendekatan Markov memodelkan perpindahan antar-*state* (`PATROL`, `FORAGING`, `RESTING`, `COMBAT`, `FLEEING`) secara probabilistik berdasarkan *state* saat ini. Agar tetap adaptif terhadap perubahan permainan, fungsi `get_transition_probabilities` mengalikan peluang dasar dengan faktor pengali kontekstual lalu menormalisasi total probabilitas menjadi 1,0.

Ketika musuh mendekat dengan darah kritis, peluang `FLEEING` melonjak 12 kali lipat, tetapi saat area aman peluang tempur dan kabur ditekan ke faktor 0,05. Saat lapar melebihi 60 atau hari sudah malam, bobot `FORAGING` dan `RESTING` ikut dinaikkan sebelum dipilih secara acak terbobot oleh `_sample_next_state`.

## Perbandingan Keempat Metode

| Aspek | Decision Tree | Behaviour Tree | Fuzzy Logic | Markov System |
| :--- | :--- | :--- | :--- | :--- |
| Sifat Keputusan | Deterministik biner | Deterministik modular | Kontinu (derajat samar) | Stokastik (probabilistik) |
| Kemudahan Ubah | Kaku jika cabang banyak | Mudah ditambah per blok | Atur kurva & aturan | Atur matriks & bobot |
| Penanganan Batas | Tegas di satu angka | Tegas lewat *fallback* | Halus di area abu-abu | Variatif dan alami |
| Cocok Untuk | Logika sederhana | AI utama karakter game | Penilaian agresi/emosi | Perilaku hidup sehari-hari |

## Hasil Pengujian Simulasi

Ketika `python survival_npc_ai.py` dijalankan, `run_self_checks()` memastikan seluruh asersi dasar terpenuhi, lalu program menguji dua bagian simulasi:

1. **Lima Skenario Kritis**: Keempat algoritma menghasilkan keputusan yang seragam pada kondisi dasar. Semuanya memilih `Gather Resources` saat siang aman, `Forage` saat kelaparan tanpa ransum, serta `Attack` saat disergap dalam kondisi prima. Saat HP kritis (18%) di dekat musuh semuanya langsung kabur (`Flee`), lalu memilih `Rest` ketika malam hari dengan stamina rendah.
2. **Simulasi Stateful Enam Ronde**: Di skenario berjalan dengan status yang berubah tiap ronde, `Markov System` terlihat lebih variatif karena berinisiatif mencari makanan pada Ronde 2 dan memilih kabur saat stamina turun di Ronde 4. Sementara itu, `Fuzzy Logic` mendahulukan makan di Ronde 5 saat lapar menyentuh 60%, sedangkan `Decision Tree` dan `Behaviour Tree` memilih beristirahat terlebih dahulu baru makan pada Ronde 6.

![Hasil Output Simulasi Terminal](output_simulasi.png)
