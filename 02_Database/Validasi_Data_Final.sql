-- Read-only. Jalankan pada jogjaheritage_v2.
-- Bandingkan dengan jumlah fitur GeoPackage hasil ekspor.
SELECT 'cagar_budaya' AS dataset, COUNT(*) AS jumlah FROM public.cagar_budaya
UNION ALL SELECT 'kemantren', COUNT(*) FROM public.kemantren
UNION ALL SELECT 'kelurahan', COUNT(*) FROM public.kelurahan
UNION ALL SELECT 'jalan', COUNT(*) FROM public.jalan;

SELECT f_table_name, f_geometry_column, type, srid FROM public.geometry_columns
WHERE f_table_schema='public' AND f_table_name IN ('cagar_budaya','kemantren','kelurahan','jalan') ORDER BY f_table_name;

-- Ekspor hasil query berikut sebagai CSV metadata melalui pgAdmin.
SELECT * FROM public.dataset_metadata;
