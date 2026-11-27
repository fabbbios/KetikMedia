-- 06. Tabel milik aplikasi: pengguna, log audit, dan hasil LDA.
-- Jalankan sebelum 05_views.sql dan sebelum memuat hasil LDA (pipeline/04_load_results.py).

CREATE TABLE IF NOT EXISTS app_users (
  id             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  username       VARCHAR(50)  NOT NULL,
  password_hash  VARCHAR(255) NOT NULL,
  role           ENUM('admin','viewer') NOT NULL DEFAULT 'viewer',
  is_active      TINYINT(1)   NOT NULL DEFAULT 1,
  created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_login_at  TIMESTAMP    NULL DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_app_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS audit_log (
  id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id     INT UNSIGNED NULL,
  username    VARCHAR(50)  NULL,
  action      VARCHAR(50)  NOT NULL,
  detail      VARCHAR(255) NULL,
  ip          VARCHAR(45)  NULL,
  created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_audit_created (created_at),
  KEY idx_audit_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------------
-- Hasil topic modeling LDA. Satu "run" = satu kali pelatihan model.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lda_runs (
  run_id        INT UNSIGNED      NOT NULL AUTO_INCREMENT,
  created_at    TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
  n_docs        INT UNSIGNED      NOT NULL,
  n_vocab       INT UNSIGNED      NOT NULL,
  num_topics    SMALLINT UNSIGNED NOT NULL,
  coherence_cv  DOUBLE            NULL,
  params_json   TEXT              NULL,
  is_active     TINYINT(1)        NOT NULL DEFAULT 0,
  PRIMARY KEY (run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Skor koherensi untuk tiap kandidat jumlah topik (dasar pemilihan K).
CREATE TABLE IF NOT EXISTS lda_k_eval (
  run_id        INT UNSIGNED      NOT NULL,
  k             SMALLINT UNSIGNED NOT NULL,
  coherence_cv  DOUBLE            NOT NULL,
  PRIMARY KEY (run_id, k),
  CONSTRAINT fk_kev_run FOREIGN KEY (run_id) REFERENCES lda_runs (run_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS lda_topics (
  run_id    INT UNSIGNED      NOT NULL,
  topic_id  SMALLINT UNSIGNED NOT NULL,
  label     VARCHAR(100)      NULL,
  PRIMARY KEY (run_id, topic_id),
  CONSTRAINT fk_topic_run FOREIGN KEY (run_id) REFERENCES lda_runs (run_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS lda_topic_words (
  run_id    INT UNSIGNED      NOT NULL,
  topic_id  SMALLINT UNSIGNED NOT NULL,
  rank_no   TINYINT UNSIGNED  NOT NULL,
  word      VARCHAR(100)      NOT NULL,
  weight    DOUBLE            NOT NULL,
  PRIMARY KEY (run_id, topic_id, rank_no),
  CONSTRAINT fk_word_topic FOREIGN KEY (run_id, topic_id) REFERENCES lda_topics (run_id, topic_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Distribusi topik per berita. is_dominant = 1 menandai topik dengan bobot tertinggi.
CREATE TABLE IF NOT EXISTS lda_post_topic (
  run_id       INT UNSIGNED      NOT NULL,
  post_id      BIGINT UNSIGNED   NOT NULL,
  topic_id     SMALLINT UNSIGNED NOT NULL,
  weight       DOUBLE            NOT NULL,
  is_dominant  TINYINT(1)        NOT NULL DEFAULT 0,
  PRIMARY KEY (run_id, post_id, topic_id),
  KEY idx_lpt_topic (run_id, topic_id, is_dominant),
  KEY idx_lpt_post (post_id),
  CONSTRAINT fk_lpt_topic FOREIGN KEY (run_id, topic_id) REFERENCES lda_topics (run_id, topic_id) ON DELETE CASCADE,
  CONSTRAINT fk_lpt_post  FOREIGN KEY (post_id) REFERENCES posts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
