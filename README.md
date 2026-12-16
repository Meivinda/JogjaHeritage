# JogjaHeritage — Tugas Besar Infrastruktur Informasi Geospasial

Paket reproduksi lokal geoportal cagar budaya Kota Yogyakarta. Sistem menggunakan PostgreSQL 16/PostGIS, GeoServer, Python/Streamlit, dan QGIS. Hosting publik tidak diperlukan untuk demo lokal.

## Isi dan kelengkapan paket

- `01_Data`: data sumber yang sah beserta metadata dan GeoPackage hasil ekspor. Salin data asli dari komputer proyek. Metadata harus berasal dari `public.dataset_metadata`; jangan mengisi sumber, tahun, atau lisensi dengan tebakan.
- `02_Database`: backup database terbaru (`jogjaheritage_v2.backup` harus disalin), query analisis dan validasi, CSV verifikasi indeks, dan template grant akses. Backup lengkap menjadi sumber struktur dan data; skrip SQL historis boleh ditambahkan jika tersedia, tetapi bukan prasyarat pemulihan dari backup.
- `03_Aplikasi`: salin `app.py` dan `db.py` versi terakhir yang terbukti berjalan dari `D:/JogjaHeritage_App`. Daftar dependensi dan contoh secrets disiapkan sebagai pendukung; konfigurasi contoh harus disesuaikan dengan kode asli.
- `04_GeoServer`: endpoint lokal dan panduan konfigurasi ulang. Tidak memuat ekspor store/style asli.
- `05_QGIS`: salin `JogjaHeritage_Uji_WMS.qgz` dan `JogjaHeritage_Uji_WFS.qgz`. Project `JogjaHeritage.qgz` lama bersifat opsional; koneksi lamanya sempat gagal.
- `06_Laporan_dan_Presentasi`: laporan dan PPT final.

## Reproduksi pada Windows

1. Instal PostgreSQL 16, ekstensi PostGIS yang kompatibel, pgAdmin, GeoServer, Python (versi yang sesuai dengan dependensi; contoh Python 3.12), dan QGIS. Aktifkan PostgreSQL.
2. Di pgAdmin pada komputer baru, buat login role `geoserver_user` dengan password baru. Buat database kosong bernama `jogjaheritage_v2`. Pastikan PostGIS sudah terpasang pada server. Jika restore memuat ekstensi PostGIS, biarkan restore membuatnya; bila tidak, jalankan `CREATE EXTENSION IF NOT EXISTS postgis;` sebagai postgres.
3. Klik kanan database > Restore, format Custom or tar, pilih `02_Database/jogjaheritage_v2.backup`, dan lakukan pemulihan penuh. Jalankan sebagai postgres. Jika owner/privilege asli tidak tersedia, pertimbangkan opsi restore No owner/No privileges lalu jalankan `Grant_Akses_Lokal.sql`. Jangan melakukan restore ke database produksi yang masih dipakai. Periksa log keberhasilan.
4. Jalankan `Validasi_Data_Final.sql` dan `JogjaHeritage_Query_SQL.sql` pada database hasil restore. Target dataset praktikum: 52 cagar budaya, 14 kemantren, 45 kelurahan dan 8.663 fitur jalan. Periksa PK, GiST, metadata, dan hasil analisis. ST_Intersects dapat menghitung titik batas bersama lebih dari sekali.
5. Ikuti `04_GeoServer/Panduan_Konfigurasi.txt`. Uji WMS dan WFS melalui endpoint lokal serta QGIS. Bila localhost berubah, sesuaikan koneksi project QGIS dan aplikasi.
6. Buka PowerShell dari folder `03_Aplikasi` yang sudah berisi kedua file Python asli. Jalankan:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   Buat `.streamlit/secrets.toml` lokal dengan struktur key yang dibaca oleh `db.py` asli. Gunakan `secrets.example.toml` hanya sebagai contoh, bukan jaminan format yang sama. Isi password setempat. Jangan membagikan file password.

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

   Buka `http://localhost:8501`. Uji katalog, peta, statistik, dan analisis. Contoh filter Gondokusuman: 10 objek; Kraton: 8 objek. Tampilan basemap dan foto eksternal memerlukan internet, tetapi layanan database/GeoServer bersifat lokal.
7. Uji kedua project QGIS. Jika koneksi lama tidak tersedia, buat ulang koneksi layanan sesuai endpoint. Untuk penggunaan offline, buka `JogjaHeritage_Final.gpkg` setelah memverifikasi jumlah fitur setiap layer.

## Batasan dan status

Paket pendukung ini bukan backup database atau ZIP pengumpulan lengkap. File yang hanya ada di komputer praktikum harus ditambahkan. GeoPackage diekspor dari WFS dan perlu verifikasi jumlah fitur untuk memastikan tidak terpotong oleh batas layanan. SQL analisis dijalankan terpisah; kode aplikasi final harus diperiksa untuk membuktikan query yang benar-benar dipakai dalam aplikasi. Uji restore pada komputer lain belum diverifikasi di sini. Daftar dependensi tidak dipatok ke versi persis lingkungan asli; bila tersedia, gunakan keluaran `pip freeze` dari lingkungan yang sudah berjalan. Foto eksternal mengikuti atribusi di aplikasi. Sumber, tahun, dan lisensi dataset mengacu pada metadata asli.
