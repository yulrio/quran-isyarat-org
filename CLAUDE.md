# CLAUDE.md

Panduan untuk Claude Code saat bekerja di repositori ini.

## Tentang aplikasi

Aplikasi web Flask untuk mengelola dataset video isyarat Al-Qur'an (quranisyarat.org): video diunggah, dipecah menjadi frame dengan OpenCV, lalu tiap frame diberi label dan kata.

## Menjalankan di laptop

```bash
./run_local.sh              # gunicorn di http://127.0.0.1:5050
PORT=5051 ./run_local.sh    # port lain
```

Pasang ulang dependensi:

```bash
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
```

Path proyek mengandung spasi: selalu beri tanda kutip, dan panggil `venv/bin/python -m ...` alih-alih skrip di `venv/bin`.

## Aturan kerja

- **Selalu buat branch baru sebelum perbaikan atau fitur**, sebelum file apa pun diubah. Jangan bekerja langsung di `main`: `git switch main && git switch -c fitur/<nama-singkat>` (atau `perbaikan/<nama-singkat>`).
- Merge ke `main` dan push hanya bila diminta.
- Jangan commit dataset (`app/datasets/`) atau `app/.env`.

## Database

- MySQL 8 lokal di port 3306, database `db_isyarah`, akun aplikasi ada di `app/.env` (contoh: `app/example.env`). Jangan commit atau tampilkan isi `.env`.
- Cadangan SQL: `../database.sql` (dump MariaDB 10.11). Bila diimpor ke MySQL 8, baris pertamanya (`/*M!999999\- enable the sandbox mode */`) harus dilewati: `tail -n +2 ../database.sql | mysql ...`. Impor ini menghapus dan membuat ulang tabel, jadi minta persetujuan dulu.
- `create_app()` memanggil `db.create_all()`: hanya membuat tabel yang belum ada, tidak memigrasi kolom.

## Struktur

- `main.py`: titik masuk (`app = create_app()`).
- `app/__init__.py`: konfigurasi dan registrasi blueprint (semua `url_prefix='/'`).
- `app/models.py`: `User`, `Log`, `Video`, `Frame`, `Label`, `Word`, `Title`.
- `app/routes/`: satu file per blueprint.
- `app/sanitize.py`: sanitiser HTML (allowlist) untuk tampilan log.
- `app/templates/`, `app/static/`: tampilan.
- `app/datasets/videos/` dan `app/datasets/frames/<nama_video>/`: data, tidak dilacak Git.
- `forms.py`: form WTForms untuk tambah pengguna.

## Hal yang perlu diperhatikan

- Aplikasi menolak jalan bila `SECRET_KEY` kosong atau masih nilai contoh lama. Buat dengan `python -c "import secrets;print(secrets.token_hex(32))"` lalu isi di `app/.env` (termasuk di server). `migrate.py` tidak terpengaruh karena tidak memanggil `create_app()`.
- `/progress` (wajib login): persentase frame berlabel total, per signer, dan per video; `?show=unfinished` untuk yang belum selesai. Tautan ke `/frame-edit` hanya untuk admin.
- `/progress/export.csv` (admin): satu baris per frame, dikirim bertahap, UTF-8 dengan BOM; sel yang diawali `= + - @` atau tab diberi awalan `'`.
- Data log boleh berisi HTML, tetapi tampilkan hanya lewat filter `safe_html`, jangan `|safe`.
- Nama label dibandingkan di Python: collation database menyamakan `ma` dan `mā`, padahal keduanya label berbeda.
- Jalankan dari folder ini; kode memakai path relatif `app/datasets/...`.
- `python main.py` membuka `0.0.0.0:5000` dengan debug aktif. Jangan dipakai; port 5000 di laptop ini juga dipakai layanan lain.
- `start_isyarahquran.sh` khusus server (`/var/www/...`).
- `migrate.py` menulis ke SQLite (`instance/database.sqlite`), bukan ke database aplikasi.
- `lowercase.py` mengganti nama file di `app/datasets/videos` secara massal.
- Hapus video (`/video-del/<id>`) selalu menghapus data video dan frame di database. File video dan folder frame hanya terhapus bila file videonya ada di disk, jadi di laptop ini (tanpa file video) datanya hilang tetapi folder frame tertinggal.
- `/signup` ditutup; akun dibuat admin lewat `/user-add`. Rute tambah/ubah/hapus video, frame, label, kata, judul, dan user memakai `admin_required` (`app/decorators.py`).
- Label, kata, dan judul yang masih dipakai tidak boleh dihapus: aplikasi menolaknya, dan database juga (`ON DELETE RESTRICT`, lewat `migrations/001_fk_restrict.sql`). Server dan database hasil impor `database.sql` lama perlu menjalankan migrasi itu sekali.
- Belum ada tes otomatis. Uji perubahan lewat Flask test client atau browser, hindari rute yang menulis/menghapus data.

## Kondisi data di laptop (31 Des 2026)

- Folder `videos/` kosong (database mencatat 361 video).
- Frame: 17.249 file tersedia dari 107.992 baris (74 dari 361 video).
- Sisanya perlu disalin dari server.
