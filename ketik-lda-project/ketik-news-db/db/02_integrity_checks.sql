-- 02. Cek integritas referensial (baris "yatim" = punya post_id yang tidak ada di posts).
-- Jalankan SEBELUM 03_foreign_keys.sql. Foreign key hanya bisa dipasang pada relasi yang hasilnya 0.
-- Hasil cek ini juga bahan yang bagus untuk Bab 3 laporan (kualitas data dan tata kelola data).

SELECT 'post_tag.post_id' AS relasi, COUNT(*) AS yatim
  FROM post_tag x LEFT JOIN posts p ON p.id = x.post_id WHERE p.id IS NULL
UNION ALL
SELECT 'post_relations.post_id', COUNT(*)
  FROM post_relations x LEFT JOIN posts p ON p.id = x.post_id WHERE p.id IS NULL
UNION ALL
SELECT 'post_relations.post_relation', COUNT(*)
  FROM post_relations x LEFT JOIN posts p ON p.id = x.post_relation WHERE p.id IS NULL
UNION ALL
SELECT 'image_posts.post_id', COUNT(*)
  FROM image_posts x LEFT JOIN posts p ON p.id = x.post_id WHERE x.post_id IS NOT NULL AND p.id IS NULL
UNION ALL
SELECT 'juru_ketiks.post_id', COUNT(*)
  FROM juru_ketiks x LEFT JOIN posts p ON p.id = x.post_id WHERE x.post_id IS NOT NULL AND p.id IS NULL
UNION ALL
SELECT 'slug_posts.post_id', COUNT(*)
  FROM slug_posts x LEFT JOIN posts p ON p.id = x.post_id WHERE p.id IS NULL
UNION ALL
SELECT 'bookmark_posts.post_id', COUNT(*)
  FROM bookmark_posts x LEFT JOIN posts p ON p.id = x.post_id WHERE p.id IS NULL
UNION ALL
SELECT 'post_creators.post_id', COUNT(*)
  FROM post_creators x LEFT JOIN posts p ON p.id = x.post_id WHERE p.id IS NULL
UNION ALL
SELECT 'posts.category_id', COUNT(*)
  FROM posts p LEFT JOIN categories c ON c.id = p.category_id WHERE p.category_id IS NOT NULL AND c.id IS NULL;

-- Cek tambahan untuk menyesuaikan view: nilai status apa saja yang ada di posts?
SELECT status, COUNT(*) AS jumlah FROM posts GROUP BY status ORDER BY jumlah DESC;
