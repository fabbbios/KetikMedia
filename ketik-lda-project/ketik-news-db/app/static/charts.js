// Bantuan grafik bersama (CSP: skrip hanya dari berkas statis, tanpa inline).
const PALETTE = ["#2563eb", "#16a34a", "#d97706", "#9333ea", "#dc2626", "#0891b2", "#be185d", "#65a30d"];

async function getJSON(url) {
  const r = await fetch(url, { credentials: "same-origin" });
  if (!r.ok) throw new Error(url + " -> " + r.status);
  return r.json();
}

function chart(id, type, labels, data, label, opts = {}) {
  const el = document.getElementById(id);
  if (!el) return;
  new Chart(el, {
    type,
    data: { labels, datasets: [{ label, data, backgroundColor: opts.color || PALETTE[0], borderColor: opts.color || PALETTE[0], tension: 0.25 }] },
    options: { indexAxis: opts.horizontal ? "y" : "x", responsive: true, plugins: { legend: { display: false } } },
  });
}

function multiLine(id, labels, series, yTitle) {
  const el = document.getElementById(id);
  if (!el) return;
  new Chart(el, {
    type: "line",
    data: { labels, datasets: series.map((s, i) => ({ label: s.nama, data: s.data, borderColor: PALETTE[i % PALETTE.length], backgroundColor: PALETTE[i % PALETTE.length], tension: 0.25 })) },
    options: { responsive: true, scales: { y: { title: { display: !!yTitle, text: yTitle || "" }, beginAtZero: true } } },
  });
}
