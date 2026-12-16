-- JOGJAHERITAGE | Tugas Besar Infrastruktur Informasi Geospasial
-- Database: jogjaheritage_v2 (PostgreSQL 16 + PostGIS)
-- Jalankan pada database jogjaheritage_v2 melalui pgAdmin Query Tool.
-- Blok satu query lengkap (termasuk titik koma), lalu tekan F5.
-- Semua query di bawah hanya membaca data; tidak mengubah database.

-- 01. Verifikasi constraint primary key
SELECT table_name, constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_schema = 'public'
  AND constraint_type = 'PRIMARY KEY'
  AND table_name IN ('cagar_budaya', 'kemantren', 'kelurahan', 'jalan')
ORDER BY table_name;

-- 02. Verifikasi indeks termasuk GiST
SELECT tablename AS nama_tabel, indexname AS nama_index,
       indexdef AS definisi_index
FROM pg_indexes
WHERE schemaname = 'public'
  AND tablename IN ('cagar_budaya', 'kemantren', 'kelurahan', 'jalan')
ORDER BY tablename, indexname;

-- 03. Analisis persebaran per kemantren
SELECT k.nama AS kemantren, COUNT(c.id) AS jumlah_cagar_budaya
FROM public.kemantren AS k
LEFT JOIN public.cagar_budaya AS c ON ST_Intersects(k.geom, c.geom)
GROUP BY k.id, k.nama
ORDER BY jumlah_cagar_budaya DESC;

-- 04. Analisis kepadatan per kelurahan (objek/km2)
SELECT k.nama AS kelurahan,
       COUNT(c.id) AS jumlah_cagar_budaya,
       ROUND((ST_Area(ST_Transform(k.geom, 32749)) / 1000000)::numeric, 3) AS luas_km2,
       ROUND((COUNT(c.id) / NULLIF(ST_Area(ST_Transform(k.geom, 32749)) / 1000000, 0))::numeric, 3) AS kepadatan_objek_km2
FROM public.kelurahan AS k
LEFT JOIN public.cagar_budaya AS c ON ST_Intersects(k.geom, c.geom)
GROUP BY k.id, k.nama, k.geom
ORDER BY kepadatan_objek_km2 DESC NULLS LAST;

-- 05. Analisis jarak geometris terpendek ke jaringan jalan (meter)
SELECT c.id, c.nama AS nama_cagar_budaya, c.kategori,
       ROUND(MIN(ST_Distance(ST_Transform(c.geom, 32749), ST_Transform(j.geom, 32749)))::numeric, 2) AS jarak_ke_jalan_m
FROM public.cagar_budaya AS c
CROSS JOIN public.jalan AS j
WHERE c.geom IS NOT NULL AND j.geom IS NOT NULL
GROUP BY c.id, c.nama, c.kategori
ORDER BY jarak_ke_jalan_m ASC;

-- 06. Contoh query filter wilayah untuk pembuktian (Gondokusuman)
SELECT c.id, c.nama, c.kategori, k.nama AS kemantren, c.alamat
FROM public.cagar_budaya AS c
JOIN public.kemantren AS k ON ST_Intersects(c.geom, k.geom)
WHERE k.nama = 'Gondokusuman'
ORDER BY c.nama;

-- 07. Pemeriksaan metadata dataset
SELECT * FROM public.dataset_metadata;

-- Catatan: ST_Intersects dapat menghitung satu titik pada batas bersama
-- lebih dari sekali. Pada data yang diuji, hasil persebaran yang dilaporkan
-- adalah 52 objek; verifikasi kembali apabila data berubah.
-- Skrip ini adalah kumpulan query verifikasi/analisis, bukan skrip restore.
-- Untuk pemulihan struktur dan data, gunakan jogjaheritage_v2.backup.
