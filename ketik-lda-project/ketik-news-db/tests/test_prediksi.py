"""Pengujian halaman Prediksi Topik (model LDA dilayani di aplikasi). Dilewati bila gensim belum terpasang."""
import json
import random

import pytest

pytest.importorskip("gensim")

from app import inference  # noqa: E402
from tests.test_app import app, csrf, login  # noqa: E402,F401  (fixture `app`)

POLITIK = "pemilu calon bupati kampanye suara partai koalisi debat pemilih dukungan".split()
BOLA = "liga skor pelatih pemain gol stadion striker kemenangan laga turnamen".split()


@pytest.fixture()
def model_dir(tmp_path):
    from gensim.corpora import Dictionary
    from gensim.models import LdaModel

    rng = random.Random(1)
    docs = [[rng.choice(vocab) for _ in range(30)] for vocab in (POLITIK, BOLA) for _ in range(60)]
    dic = Dictionary(docs)
    model = LdaModel([dic.doc2bow(d) for d in docs], id2word=dic, num_topics=2, passes=15, random_state=3)
    folder = tmp_path / "models"
    folder.mkdir()
    model.save(str(folder / "lda_k2.model"))
    dic.save(str(folder / "dictionary.dict"))
    (folder / "preprocess.json").write_text(json.dumps({"stem": False, "min_len": 3}))
    (folder / "stopwords_id.txt").write_text("yang\ndan\n")
    inference.reset_cache()
    yield folder
    inference.reset_cache()


def kirim(c, teks):
    return c.post("/prediksi", data={"teks": teks, "_csrf": csrf(c)})


def test_prediksi_butuh_login(app):
    assert app.test_client().get("/prediksi").status_code == 302


def test_model_belum_ada_menampilkan_petunjuk(app, tmp_path):
    app.config["MODEL_DIR"] = str(tmp_path / "kosong")
    inference.reset_cache()
    c = app.test_client()
    login(c)
    assert c.get("/prediksi").status_code == 200
    assert b"belum ditemukan" in kirim(c, "teks apa saja " * 5).data


def test_prediksi_membedakan_topik(app, model_dir):
    app.config["MODEL_DIR"] = str(model_dir)
    c = app.test_client()
    login(c)
    hasil = {}
    for nama, vocab in (("politik", POLITIK), ("bola", BOLA)):
        html = kirim(c, " ".join(vocab * 3)).data.decode()
        assert "kata dikenal model" in html
        hasil[nama] = html
    # topik teratas (baris pertama hasil) harus berbeda untuk dua teks yang temanya berbeda
    def teratas(html):
        return html.split('href="/topik/')[1].split('"')[0]
    assert teratas(hasil["politik"]) != teratas(hasil["bola"])


def test_teks_terlalu_pendek_dan_tanpa_csrf(app, model_dir):
    app.config["MODEL_DIR"] = str(model_dir)
    c = app.test_client()
    login(c)
    assert b"terlalu pendek" in kirim(c, "halo dunia").data
    assert c.post("/prediksi", data={"teks": "x"}).status_code == 400


def test_jumlah_topik_tidak_cocok_dengan_database(app, model_dir):
    import sqlite3
    from gensim.corpora import Dictionary
    from gensim.models import LdaModel

    dic = Dictionary.load(str(model_dir / "dictionary.dict"))
    docs = [POLITIK * 3, BOLA * 3]
    LdaModel([dic.doc2bow(d) for d in docs], id2word=dic, num_topics=3, random_state=1).save(str(model_dir / "lda_k3.model"))
    app.config["MODEL_DIR"] = str(model_dir)
    c = app.test_client()
    login(c)
    assert b"tidak sama dengan model aktif" in kirim(c, " ".join(POLITIK * 3)).data


def test_stemming_sastrawi():
    pytest.importorskip("Sastrawi")
    b = inference.Bundle.__new__(inference.Bundle)
    b._stemmer, b._stem_on, b.min_len, b.stopwords = None, True, 3, set()
    from functools import lru_cache
    b._stem = lru_cache(maxsize=None)(b._stem_word)
    assert b.tokens("Memilih bupati") == ["pilih", "bupati"]
