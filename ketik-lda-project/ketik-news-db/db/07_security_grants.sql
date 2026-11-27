-- 07. Keamanan basis data: prinsip hak akses minimum (least privilege).
-- Aplikasi web TIDAK memakai akun root. Akun 'ketik_app' hanya boleh membaca data berita
-- dan menulis ke tabel milik aplikasi. Ganti GANTI_PASSWORD_KUAT dengan nilai di file .env
-- (DB_APP_PASSWORD). Jika memakai docker compose, akun ini sudah dibuat otomatis, dan file ini
-- tinggal mempersempit haknya.
-- Jalankan sebagai root, SETELAH 06_app_tables.sql.

CREATE USER IF NOT EXISTS 'ketik_app'@'%' IDENTIFIED BY 'GANTI_PASSWORD_KUAT';

-- Jika akun ini SUDAH punya hak lebih luas (mis. dibuat otomatis oleh docker compose),
-- jalankan baris di bawah ini lebih dulu. Untuk akun yang baru dibuat, JANGAN dijalankan
-- (MySQL akan menolak karena belum ada hak yang bisa dicabut).
-- REVOKE ALL PRIVILEGES ON ketik_media.* FROM 'ketik_app'@'%';

GRANT SELECT ON ketik_media.* TO 'ketik_app'@'%';
GRANT INSERT, UPDATE ON ketik_media.app_users TO 'ketik_app'@'%';
GRANT INSERT ON ketik_media.audit_log TO 'ketik_app'@'%';

FLUSH PRIVILEGES;

-- Cek hasilnya:
-- SHOW GRANTS FOR 'ketik_app'@'%';
