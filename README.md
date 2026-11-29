# Sistem Pengambilan Keputusan NPC Otonom pada Survival Game

Repositori ini berisi jawaban tugas mata kuliah Game AI untuk merancang sistem pengambilan keputusan (*decision-making*) pada karakter *Non-Player Character* (NPC) di dalam *Survival Game*. Seluruh algoritma dibangun dari awal memakai pustaka standar Python (*standard library*) tanpa bantuan *library* AI eksternal seperti `scikit-learn`, `scikit-fuzzy`, `py_trees`, ataupun `numpy`.

## Latar Belakang Masalah

Pada skenario tugas, pengembang game membutuhkan NPC yang mampu bertahan hidup secara otonom tanpa bergantung pada skrip kaku. Sistem AI NPC tersebut harus memenuhi empat tuntutan utama:

1. Menjaga kondisi fisik tetap hidup melalui pemulihan darah (*health*), pemenuhan rasa lapar (*hunger*), dan istirahat untuk memulihkan stamina.
2. Menghadapi musuh yang muncul tiba-tiba dengan memilih antara menyerang (*attack*), bertahan (*defend*), atau melarikan diri (*flee*).
3. Mengelola persediaan sumber daya berupa ransum makanan (*food inventory*) serta material bangunan (*materials*).
4. Menyesuaikan perilaku secara adaptif ketika situasi permainan berubah, misalnya pergantian siang ke malam atau penurunan stamina setelah bertarung.

## Struktur Berkas

Proyek ini memisahkan model status NPC, empat modul algoritma, serta skrip simulasi utama agar alur logika setiap pendekatan mudah dibaca:

- [`npc_state.py`](npc_state.py) menyimpan struktur data `NPCState` (darah, lapar, stamina, jarak musuh, kepemilikan senjata, ransum, material, dan waktu malam) serta daftar aksi `ActionType`.
- [`decision_tree.py`](decision_tree.py) membangun pohon keputusan biner menggunakan `ConditionNode` dan `ActionNode`.
- [`behaviour_tree.py`](behaviour_tree.py) menerapkan arsitektur *Behaviour Tree* lengkap dengan `Selector`, `Sequence`, `BTCondition`, dan `BTAction`.
- [`fuzzy_logic.py`](fuzzy_logic.py) menerapkan sistem inferensi fuzzy Mamdani dengan fungsi keanggotaan segitiga dan trapesium serta defuzzifikasi metode *Centroid*.
- [`markov_system.py`](markov_system.py) mengelola transisi *state* perilaku secara probabilistik melalui matriks transisi Markov yang bobotnya berubah mengikuti kondisi lingkungan.
- [`main.py`](main.py) menjalankan verifikasi mandiri (*self-check* berbasis `assert`), uji komparasi pada lima skenario statis, dan simulasi *stateful* selama enam ronde.

## Penjelasan Empat Algoritma

### 1. Decision Tree (`decision_tree.py`)

*Decision Tree* bekerja seperti diagram alir bercabang dua. Setiap simpul internal (`ConditionNode`) memeriksa satu kondisi logika berjenis benar atau salah, lalu meneruskan evaluasi ke cabang kiri atau kanan hingga berhenti di simpul daun (`ActionNode`).

Urutan pemeriksaan di pohon ini sengaja menempatkan jarak musuh pada simpul akar (*root*), karena ancaman fisik membutuhkan respons seketika sebelum NPC memikirkan rasa lapar atau pengumpulan bahan.

```text
                       [Jarak Musuh < 15m?]
                           /          \
                        (Ya)         (Tidak)
                        /                \
         [HP < 30 atau No Weapon?]   [HP < 40 dan Ada Ransum?]
              /           \              /            \
           (Ya)         (Tidak)        (Ya)         (Tidak)
            /               \           /               \
          FLEE        [Stamina > 25?]  EAT         [Lapar > 60?]
                         /       \                   /       \
                      (Ya)     (Tidak)            (Ya)     (Tidak)
                      /           \                /           \
                   ATTACK       DEFEND      [Ada Ransum?]  [Malam / Stam < 30?]
                                              /     \          /         \
                                           (Ya)   (Tidak)    (Ya)      (Tidak)
                                            EAT    FORAGE    REST    GATHER_RESOURCES
```

Pendekatan ini cepat dieksekusi karena hanya menelusuri satu jalur dari akar ke daun. Kelemahannya terletak pada struktur yang kaku, sehingga penambahan variabel baru sering memaksa perombakan susunan cabang lama.

### 2. Behaviour Tree (`behaviour_tree.py`)

*Behaviour Tree* memisahkan perilaku ke dalam blok kecil yang dapat disusun ulang berdasarkan urutan prioritas. Berbeda dari *Decision Tree* yang hanya mengembalikan aksi akhir, setiap *node* pada *Behaviour Tree* mengembalikan status eksekusi berupa `SUCCESS`, `FAILURE`, atau `RUNNING`.

Ada dua *composite node* utama yang membangun logika di [`behaviour_tree.py`](behaviour_tree.py):

- `Sequence` (logika AND) mengeksekusi anak-anaknya dari atas ke bawah. Jika satu syarat gagal, eksekusi dihentikan seketika dan mengembalikan `FAILURE`.
- `Selector` (logika OR atau *fallback*) mencoba anak-anaknya satu per satu sesuai urutan prioritas hingga menemukan satu cabang yang berhasil (`SUCCESS`).

Susunan prioritas pada `BehaviourTreeAgent` dimulai dari kondisi paling genting menuju aktivitas rutin:

1. `Emergency Flee`: berjalan jika darah di bawah 30 dan jarak musuh kurang dari 15 meter.
2. `Unarmed Flee`: langsung kabur apabila musuh mendekat saat NPC tidak membawa senjata.
3. `Combat Engagement`: memilih `Attack` jika senjata tersedia dan stamina di atas 25, atau beralih ke `Defend` saat kelelahan.
4. `Survival Needs`: memeriksa kebutuhan pemulihan HP, pemenuhan lapar (`Eat` atau `Forage`), serta `Rest` ketika stamina menipis atau malam tiba.
5. `Gather` dan `Patrol`: dijalankan hanya jika seluruh kondisi darurat serta kebutuhan dasar di atas bernilai aman.

### 3. Fuzzy Logic (`fuzzy_logic.py`)

Kondisi bertahan hidup di dalam game jarang bersifat hitam-putih, sebab NPC yang memiliki darah 32% tidak serta-merta aman sepenuhnya hanya karena ambang batas kritis ditetapkan pada angka 30%. Logika fuzzy Mamdani mengatasi batas kaku tersebut melalui empat tahap komputasi matematis murni di Python:

1. **Fuzzifikasi**: Nilai masukan tegas (*crisp input*) berupa `Health`, `ThreatDanger` (konversi dari jarak musuh), dan `Hunger` dipetakan ke derajat keanggotaan pada rentang $[0, 1]$ memakai fungsi segitiga (`trimf`) dan trapesium (`trapmf`).
2. **Evaluasi Aturan**: Sebelas aturan `IF-THEN` mengevaluasi kombinasi kondisi menggunakan operator minimum ($\min$) untuk logika `AND`.
3. **Agregasi Mamdani**: Kekuatan tiap aturan memotong tinggi kurva keluaran `ActionIndex`, lalu seluruh kurva terpotong digabungkan mengambil nilai maksimum ($\max$) pada tiap titik.
4. **Defuzzifikasi Centroid**: Titik pusat massa kurva gabungan dihitung secara diskrit pada rentang $z \in [0, 100]$ memakai persamaan berikut:

$$z^* = \frac{\sum_{z=0}^{100} z \cdot \mu(z)}{\sum_{z=0}^{100} \mu(z)}$$

Setelah nilai akhir $z^*$ diperoleh, sistem memetakannya menjadi aksi taktis: nilai di bawah 22 memicu `Flee`, rentang 22 sampai 42 memilih `Defend`, rentang 42 sampai 62 memilih `Attack`, rentang 62 sampai 80 mengurus makan atau berburu, sedangkan nilai di atas 80 mengarahkan NPC untuk beristirahat atau mengumpulkan material.

### 4. Markov Systems (`markov_system.py`)

Model Markov memandang keputusan NPC sebagai perpindahan antar-*state* perilaku ($\text{PATROL}$, $\text{FORAGING}$, $\text{RESTING}$, $\text{COMBAT}$, dan $\text{FLEEING}$) yang bergantung pada *state* saat ini. Karena bergantung pada probabilitas, NPC tidak selalu memilih aksi yang persis sama pada situasi serupa sehingga gerakannya terasa lebih alami bagi pemain.

Di dalam `MarkovDecisionAgent`, matriks transisi dasar tidak dibiarkan statis. Fungsi `get_transition_probabilities` mengalikan peluang dasar dengan faktor pengali kontekstual sebelum menormalisasi total probabilitas menjadi 1,0:

- Ketika jarak musuh kurang dari 15 meter dan HP di bawah 30%, peluang berpindah ke `FLEEING` dikalikan 12 kali lipat.
- Jika tidak ada ancaman di sekitar (`threat_distance >= 30`), peluang `COMBAT` dan `FLEEING` ditekan hingga faktor 0,05 agar NPC tidak kabur tanpa sebab.
- Saat lapar melewati 60 atau malam hari tiba, bobot `FORAGING` dan `RESTING` dinaikkan secara proporsional sebelum diundi lewat `_sample_next_state`.

## Perbandingan Keempat Pendekatan

| Aspek Penilaian | Decision Tree | Behaviour Tree | Fuzzy Logic | Markov System |
| :--- | :--- | :--- | :--- | :--- |
| Sifat Keputusan | Deterministik biner | Deterministik modular | Kontinu (*degree of truth*) | Stokastik (probabilistik) |
| Kemudahan Modifikasi | Sulit jika cabang membesar | Mudah (cukup tambah *node*) | Sedang (atur kurva & aturan) | Sedang (atur matriks & bobot) |
| Respons Ambiguitas | Kaku di nilai batas | Cukup lewat *fallback* | Paling halus antar-kondisi | Bervariasi secara alami |
| Kasus Pakai Ideal | NPC sederhana atau tutorial | AI utama karakter game | Sistem penilaian agresi/emosi | Perilaku hidup (*ambient*) NPC |

## Cara Menjalankan Program

Pastikan Python versi 3.8 ke atas sudah terpasang di sistem Anda. Tidak ada paket tambahan yang perlu diinstal lewat `pip`.

```bash
git clone https://github.com/FuzailFr/game-ai-npc-decision-making.git
cd game-ai-npc-decision-making
python main.py
```

## Cuplikan Hasil Simulasi

Saat `python main.py` dijalankan, program terlebih dahulu memeriksa asersi logika dasar melalui `run_self_checks()`, lalu menampilkan perbandingan keputusan di lima skenario serta simulasi *stateful* enam ronde:

```text
==============================================================================
KOMPARASI KEPUTUSAN 4 ALGORITMA PADA 5 SKENARIO SURVIVAL
==============================================================================

Skenario 1: Siang Hari Damai
  State -> HP: 100% | Lapar: 15% | Stamina: 90% | Jarak Musuh: 50m | Ransum: 3 | Malam: False
  - Decision Tree  : Gather Resources (Mengumpulkan Material)
  - Behaviour Tree : Gather Resources (Mengumpulkan Material)
  - Fuzzy Logic    : Gather Resources (Mengumpulkan Material)
  - Markov System  : Gather Resources (Mengumpulkan Material)

Skenario 2: Kelaparan tanpa Ransum
  State -> HP: 75% | Lapar: 85% | Stamina: 60% | Jarak Musuh: 40m | Ransum: 0 | Malam: False
  - Decision Tree  : Forage (Mencari Makanan)
  - Behaviour Tree : Forage (Mencari Makanan)
  - Fuzzy Logic    : Forage (Mencari Makanan)
  - Markov System  : Forage (Mencari Makanan)

Skenario 3: Disergap Musuh Saat Prima
  State -> HP: 90% | Lapar: 30% | Stamina: 80% | Jarak Musuh: 8m | Ransum: 2 | Malam: False
  - Decision Tree  : Attack (Menyerang Musuh)
  - Behaviour Tree : Attack (Menyerang Musuh)
  - Fuzzy Logic    : Attack (Menyerang Musuh)
  - Markov System  : Attack (Menyerang Musuh)

Skenario 4: Darah Kritis Saat Diserang
  State -> HP: 18% | Lapar: 50% | Stamina: 40% | Jarak Musuh: 5m | Ransum: 2 | Malam: False
  - Decision Tree  : Flee (Melarikan Diri)
  - Behaviour Tree : Flee (Melarikan Diri)
  - Fuzzy Logic    : Flee (Melarikan Diri)
  - Markov System  : Flee (Melarikan Diri)

Skenario 5: Malam Hari & Stamina Rendah
  State -> HP: 60% | Lapar: 30% | Stamina: 15% | Jarak Musuh: 45m | Ransum: 2 | Malam: True
  - Decision Tree  : Rest (Istirahat Memulihkan Stamina)
  - Behaviour Tree : Rest (Istirahat Memulihkan Stamina)
  - Fuzzy Logic    : Rest (Istirahat Memulihkan Stamina)
  - Markov System  : Rest (Istirahat Memulihkan Stamina)

==============================================================================
SIMULASI STATEFUL 6 RONDE (ADAPTASI TERHADAP PERUBAHAN LINGKUNGAN)
==============================================================================

Ronde 1: Siang hari cerah, area aman
  Decision Tree   -> GATHER_RESOURCES | HP:100.0 Lapar: 30.0 Stam: 75.0 Food:1 Mat:2
  Behaviour Tree  -> GATHER_RESOURCES | HP:100.0 Lapar: 30.0 Stam: 75.0 Food:1 Mat:2
  Fuzzy Logic     -> GATHER_RESOURCES | HP:100.0 Lapar: 30.0 Stam: 75.0 Food:1 Mat:2
  Markov System   -> GATHER_RESOURCES | HP:100.0 Lapar: 30.0 Stam: 75.0 Food:1 Mat:2

Ronde 2: Aktivitas berlanjut, mulai lapar
  Decision Tree   -> GATHER_RESOURCES | HP:100.0 Lapar: 40.0 Stam: 60.0 Food:1 Mat:4
  Behaviour Tree  -> GATHER_RESOURCES | HP:100.0 Lapar: 40.0 Stam: 60.0 Food:1 Mat:4
  Fuzzy Logic     -> GATHER_RESOURCES | HP:100.0 Lapar: 40.0 Stam: 60.0 Food:1 Mat:4
  Markov System   -> FORAGE           | HP:100.0 Lapar: 40.0 Stam: 60.0 Food:2 Mat:2

Ronde 3: Musuh menyergap dari jarak 8 meter
  Decision Tree   -> ATTACK           | HP: 88.0 Lapar: 50.0 Stam: 40.0 Food:1 Mat:4
  Behaviour Tree  -> ATTACK           | HP: 88.0 Lapar: 50.0 Stam: 40.0 Food:1 Mat:4
  Fuzzy Logic     -> ATTACK           | HP: 88.0 Lapar: 50.0 Stam: 40.0 Food:1 Mat:4
  Markov System   -> ATTACK           | HP: 88.0 Lapar: 50.0 Stam: 40.0 Food:2 Mat:2

Ronde 4: Musuh kedua datang saat stamina turun
  Decision Tree   -> ATTACK           | HP: 76.0 Lapar: 60.0 Stam: 20.0 Food:1 Mat:4
  Behaviour Tree  -> ATTACK           | HP: 76.0 Lapar: 60.0 Stam: 20.0 Food:1 Mat:4
  Fuzzy Logic     -> ATTACK           | HP: 76.0 Lapar: 60.0 Stam: 20.0 Food:1 Mat:4
  Markov System   -> FLEE             | HP: 88.0 Lapar: 60.0 Stam: 20.0 Food:2 Mat:2

Ronde 5: Malam tiba, suhu dingin dan gelap
  Decision Tree   -> REST             | HP: 81.0 Lapar: 70.0 Stam: 55.0 Food:1 Mat:4
  Behaviour Tree  -> REST             | HP: 81.0 Lapar: 70.0 Stam: 55.0 Food:1 Mat:4
  Fuzzy Logic     -> EAT              | HP: 91.0 Lapar: 25.0 Stam: 20.0 Food:0 Mat:4
  Markov System   -> REST             | HP: 93.0 Lapar: 70.0 Stam: 55.0 Food:2 Mat:2

Ronde 6: Bertahan di malam hari
  Decision Tree   -> EAT              | HP: 96.0 Lapar: 35.0 Stam: 55.0 Food:0 Mat:4
  Behaviour Tree  -> EAT              | HP: 96.0 Lapar: 35.0 Stam: 55.0 Food:0 Mat:4
  Fuzzy Logic     -> REST             | HP: 96.0 Lapar: 35.0 Stam: 55.0 Food:0 Mat:4
  Markov System   -> EAT              | HP:100.0 Lapar: 35.0 Stam: 55.0 Food:1 Mat:2

Self-check dan simulasi selesai tanpa error.
```

Pada simulasi enam ronde tersebut, perbedaan karakter tiap metode tampak nyata. Pada Ronde 2, `Markov System` memilih mencari makanan lebih awal sehingga cadangan ransumnya bertambah menjadi dua, lalu memilih menghindar saat stamina mulai menipis di Ronde 4. Sementara itu, di Ronde 5 ketika malam tiba dengan tingkat lapar 60%, `Fuzzy Logic` memprioritaskan makan lebih dahulu sebelum beristirahat pada ronde berikutnya.
