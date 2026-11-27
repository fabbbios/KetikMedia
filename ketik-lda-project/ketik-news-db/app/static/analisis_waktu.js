(async () => {
  const el = document.getElementById("c-waktu");
  if (!el) return;
  const q = el.dataset.topik.split(",").filter(Boolean).map(t => "t=" + encodeURIComponent(t));
  if (el.dataset.kanal) q.push("kanal=" + encodeURIComponent(el.dataset.kanal));
  const d = await getJSON("/api/topik-per-bulan?" + q.join("&"));
  multiLine("c-waktu", d.labels, d.series, "% berita bulan itu");
})().catch(console.error);
