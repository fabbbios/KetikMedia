# ERD

Tabel data asli (8 tabel dari Ketik.com) dan tabel tambahan hasil proyek (`lda_*`, `app_*`).

```mermaid
erDiagram
    categories ||--o{ posts : "category_id"
    posts ||--o{ post_tag : "post_id"
    tags ||--o{ post_tag : "tag_id"
    posts ||--o{ image_posts : "post_id"
    posts ||--o{ post_relations : "post_id"
    posts ||--o{ post_creators : "post_id"
    posts ||--o{ slug_posts : "post_id"
    posts ||--o{ bookmark_posts : "post_id"
    posts ||--o{ juru_ketiks : "post_id"
    lda_runs ||--o{ lda_k_eval : "run_id"
    lda_runs ||--o{ lda_topics : "run_id"
    lda_topics ||--o{ lda_topic_words : "run_id, topic_id"
    lda_topics ||--o{ lda_post_topic : "run_id, topic_id"
    posts ||--o{ lda_post_topic : "post_id"
    app_users ||--o{ audit_log : "user_id"

    posts {
        bigint id PK
        varchar title
        longtext body
        varchar status
        bigint category_id FK
        datetime published_at
    }
    categories {
        bigint id PK
        varchar name
    }
    lda_runs {
        int run_id PK
        int num_topics
        float coherence_cv
        tinyint is_active
    }
    lda_topics {
        int run_id PK
        int topic_id PK
        varchar label
    }
    lda_topic_words {
        int run_id PK
        int topic_id PK
        int rank_no PK
        varchar word
        float weight
    }
    lda_post_topic {
        int run_id PK
        bigint post_id PK
        int topic_id PK
        float weight
        tinyint is_dominant
    }
    lda_k_eval {
        int run_id PK
        int k PK
        float coherence_cv
    }
    app_users {
        int id PK
        varchar username
        varchar password_hash
        enum role
    }
    audit_log {
        bigint id PK
        varchar action
        datetime created_at
    }
```

Catatan: kolom lengkap `posts` ada 56 (lihat `00_schema_ketik_media.sql`); gambar di atas hanya menampilkan kolom yang dipakai analisis. Relasi ke `categories`/`tags` bersifat logis kecuali foreign key-nya dipasang (`db/03_foreign_keys.sql`).

## View yang dipakai aplikasi

| View | Isi |
|---|---|
| `v_berita` | Berita terbit (status `PUBLISH`, tanggal terbit ada) + nama kanal |
| `v_berita_per_bulan` | Jumlah berita per bulan × kanal |
| `v_tag_populer` | Jumlah berita per tag |
| `v_lda_aktif` | Model LDA yang sedang aktif |
| `v_topik_dominan` | Topik dominan tiap berita pada model aktif + kanal + bulan (dasar analisis kanal dan waktu) |
