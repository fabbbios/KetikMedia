(async () => {
  const el = document.getElementById("c-tren");
  const d = await getJSON("/api/topik-per-bulan?t=" + encodeURIComponent(el.dataset.topik));
  multiLine("c-tren", d.labels, d.series, "% berita bulan itu");
})().catch(console.error);
