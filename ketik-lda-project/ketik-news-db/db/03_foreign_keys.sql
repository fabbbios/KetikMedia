-- 03. Foreign key (integritas referensial).
-- Jalankan satu per satu, dan HANYA untuk relasi yang hasil cek di 02_integrity_checks.sql bernilai 0.
-- Relasi yang masih punya baris yatim dilewati dulu, dan dicatat sebagai temuan di laporan.
-- Tipe kolom sudah sama (BIGINT UNSIGNED), sehingga constraint bisa dipasang.
-- ON DELETE CASCADE: jika sebuah berita dihapus, data turunannya ikut terhapus.

ALTER TABLE post_tag
  ADD CONSTRAINT fk_post_tag_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE post_relations
  ADD CONSTRAINT fk_rel_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE post_relations
  ADD CONSTRAINT fk_rel_relasi FOREIGN KEY (post_relation) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE image_posts
  ADD CONSTRAINT fk_image_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE juru_ketiks
  ADD CONSTRAINT fk_jk_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE slug_posts
  ADD CONSTRAINT fk_slug_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE bookmark_posts
  ADD CONSTRAINT fk_bookmark_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

ALTER TABLE post_creators
  ADD CONSTRAINT fk_creator_post FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE;

-- Hanya jika tabel categories sudah berisi data asli (bukan tabel kosong dari 01):
-- ALTER TABLE posts
--   ADD CONSTRAINT fk_posts_category FOREIGN KEY (category_id) REFERENCES categories (id);
