-- 04. Indeks tambahan untuk query dashboard dan pencarian.
-- (Indeks dasar pada post_id, category_id, published_at, dll. sudah dibuat oleh skrip schema.)

-- Filter dashboard: berita terbit per status dan waktu
CREATE INDEX idx_posts_status_pub ON posts (status, published_at);

-- Tag populer
CREATE INDEX idx_pt_tag_post ON post_tag (tag_id, post_id);

-- Opsional: pencarian judul yang lebih cepat dibanding LIKE '%kata%'.
-- Aplikasi saat ini memakai LIKE (portabel); aktifkan FULLTEXT jika pencarian terasa lambat.
-- ALTER TABLE posts ADD FULLTEXT INDEX ft_posts_title (title);
