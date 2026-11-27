-- 05. View untuk aplikasi. Aplikasi hanya membaca lewat view ini (abstraksi data).
-- Berita terbit = status 'PUBLISH' (terkonfirmasi dari sampel data), tanggal terbit ada, dan belum dihapus (deleted_at kosong).
-- Jalankan SETELAH 06_app_tables.sql (view topik membutuhkan tabel lda_*).

CREATE OR REPLACE VIEW v_berita AS
SELECT p.id,
       p.title,
       p.slug,
       p.category_id,
       COALESCE(c.name, CONCAT('Kanal ', p.category_id)) AS kanal,
       p.views,
       p.published_at
FROM posts p
LEFT JOIN categories c ON c.id = p.category_id
WHERE p.status = 'PUBLISH'
  AND p.published_at IS NOT NULL
  AND p.deleted_at IS NULL;

CREATE OR REPLACE VIEW v_berita_per_bulan AS
SELECT DATE_FORMAT(published_at, '%Y-%m') AS bulan,
       kanal,
       COUNT(*)   AS jumlah,
       SUM(views) AS total_views
FROM v_berita
GROUP BY DATE_FORMAT(published_at, '%Y-%m'), kanal;

CREATE OR REPLACE VIEW v_tag_populer AS
SELECT pt.tag_id,
       COALESCE(t.name, CONCAT('Tag #', pt.tag_id)) AS tag,
       COUNT(*) AS jumlah
FROM post_tag pt
LEFT JOIN tags t ON t.id = pt.tag_id
GROUP BY pt.tag_id, COALESCE(t.name, CONCAT('Tag #', pt.tag_id));

-- Model LDA yang sedang dipakai aplikasi (satu baris).
CREATE OR REPLACE VIEW v_lda_aktif AS
SELECT run_id, created_at, n_docs, n_vocab, num_topics, coherence_cv
FROM lda_runs
WHERE is_active = 1;

-- Topik dominan setiap berita pada model aktif, lengkap dengan kanal dan bulan terbit.
-- Dasar semua analisis "topik berdasarkan kanal dan waktu publikasi".
CREATE OR REPLACE VIEW v_topik_dominan AS
SELECT pt.run_id,
       pt.topic_id,
       pt.post_id,
       pt.weight,
       b.category_id,
       b.kanal,
       b.published_at,
       DATE_FORMAT(b.published_at, '%Y-%m') AS bulan
FROM lda_post_topic pt
JOIN lda_runs r ON r.run_id = pt.run_id AND r.is_active = 1
JOIN v_berita b ON b.id = pt.post_id
WHERE pt.is_dominant = 1;
