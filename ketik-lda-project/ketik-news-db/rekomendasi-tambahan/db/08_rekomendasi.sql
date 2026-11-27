-- 08_rekomendasi.sql
-- Tabel hasil analisis rekomendasi topik dan waktu publikasi.
-- Jalankan SETELAH 06_app_tables.sql (butuh tabel lda_runs). Di DBeaver: buka file ini lalu tekan Alt+X.

CREATE TABLE IF NOT EXISTS rek_info (
  run_id        INT NOT NULL,
  dibuat_pada   DATETIME NOT NULL,
  n_artikel     INT NOT NULL,
  n_dianalisis  INT NOT NULL,
  min_age_days  INT NOT NULL,
  ref_date      DATE NOT NULL,
  kw_hari_p     DOUBLE NULL,
  kw_blok_p     DOUBLE NULL,
  kw_topik_p    DOUBLE NULL,
  PRIMARY KEY (run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rek_slot (
  run_id         INT NOT NULL,
  hari           TINYINT NOT NULL COMMENT '0=Senin ... 6=Minggu',
  blok           TINYINT NOT NULL COMMENT 'blok 3 jam: 0=00-03 ... 7=21-24',
  n              INT NOT NULL,
  mean_r         DOUBLE NULL,
  median_r       DOUBLE NULL,
  ci_low         DOUBLE NULL,
  ci_high        DOUBLE NULL,
  selisih_persen DOUBLE NULL,
  q_value        DOUBLE NULL,
  rekomendasi    TINYINT NOT NULL DEFAULT 0 COMMENT '1=lebih tinggi bermakna, -1=lebih rendah bermakna, 0=tidak bermakna',
  PRIMARY KEY (run_id, hari, blok)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rek_topik (
  run_id         INT NOT NULL,
  topic_id       INT NOT NULL,
  n              INT NOT NULL,
  mean_r         DOUBLE NULL,
  median_r       DOUBLE NULL,
  ci_low         DOUBLE NULL,
  ci_high        DOUBLE NULL,
  selisih_persen DOUBLE NULL,
  q_value        DOUBLE NULL,
  rekomendasi    TINYINT NOT NULL DEFAULT 0,
  PRIMARY KEY (run_id, topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS rek_topik_waktu (
  run_id         INT NOT NULL,
  topic_id       INT NOT NULL,
  jenis          VARCHAR(5) NOT NULL COMMENT 'hari atau blok',
  kode           TINYINT NOT NULL,
  n              INT NOT NULL,
  mean_r         DOUBLE NULL,
  median_r       DOUBLE NULL,
  ci_low         DOUBLE NULL,
  ci_high        DOUBLE NULL,
  selisih_persen DOUBLE NULL,
  q_value        DOUBLE NULL,
  rekomendasi    TINYINT NOT NULL DEFAULT 0,
  PRIMARY KEY (run_id, topic_id, jenis, kode)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
