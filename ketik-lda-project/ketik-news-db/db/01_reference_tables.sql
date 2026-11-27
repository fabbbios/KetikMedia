-- 01. Tabel referensi (kanal, tag, label, kota).
-- Jika tabel aslinya sudah kamu impor dari database Ketik, file ini tidak mengubah apa pun
-- (CREATE TABLE IF NOT EXISTS). Jika belum, tabel kosong dibuat agar view tetap berjalan
-- dan nama kanal/tag tampil sebagai "Kanal 5", "Tag #288", dst.
-- PENTING: jika nanti mengimpor tabel asli yang berisi CREATE TABLE, jalankan dulu
--          DROP TABLE categories;  (dan seterusnya) agar tidak bentrok dengan tabel kosong ini.

CREATE TABLE IF NOT EXISTS categories (
  id          BIGINT UNSIGNED NOT NULL,
  name        VARCHAR(255) NULL,
  slug        VARCHAR(255) NULL,
  status      INT NULL,
  ordinal     INT NULL,
  created_at  TIMESTAMP NULL DEFAULT NULL,
  updated_at  TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS tags (
  id          BIGINT UNSIGNED NOT NULL,
  name        VARCHAR(255) NULL,
  slug        VARCHAR(255) NULL,
  created_at  TIMESTAMP NULL DEFAULT NULL,
  updated_at  TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS labels (
  id          BIGINT UNSIGNED NOT NULL,
  name        VARCHAR(255) NULL,
  slug        VARCHAR(255) NULL,
  created_at  TIMESTAMP NULL DEFAULT NULL,
  updated_at  TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS cities (
  id           VARCHAR(20) NOT NULL,
  province_id  VARCHAR(20) NULL,
  name         VARCHAR(255) NULL,
  created_at   TIMESTAMP NULL DEFAULT NULL,
  updated_at   TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
