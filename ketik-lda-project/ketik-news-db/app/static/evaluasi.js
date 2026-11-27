(async () => {
  const d = await getJSON("/api/evaluasi-k");
  chart("c-k", "line", d.labels, d.data, "c_v", { color: PALETTE[3] });
})().catch(console.error);
