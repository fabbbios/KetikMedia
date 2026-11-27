(async () => {
  const [bulan, kanal, topik] = await Promise.all([
    getJSON("/api/berita-per-bulan"), getJSON("/api/berita-per-kanal"), getJSON("/api/topik-distribusi"),
  ]);
  chart("c-bulan", "line", bulan.labels, bulan.data, "Berita");
  chart("c-kanal", "bar", kanal.labels, kanal.data, "Berita", { horizontal: true });
  chart("c-topik", "bar", topik.labels, topik.data, "Berita", { horizontal: true, color: PALETTE[1] });
})().catch(console.error);
