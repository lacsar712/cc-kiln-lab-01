// 坯批页辅助
export function validateBatch(payload) {
  const errors = [];
  if (!payload.编号) errors.push("缺编号");
  if (!payload.釉系) errors.push("缺釉系");
  if (!payload.泥料) errors.push("缺泥料");
  if (!(Number(payload.件数) > 0)) errors.push("件数须为正");
  return errors;
}
export async function render_batches(root, api) {
  const rows = await api("/api/坯批");
  root.innerHTML = "";
  const table = document.createElement("table");
  table.className = "table";
  table.innerHTML = "<tr><th>编号</th><th>釉系</th><th>状态</th></tr>" +
    rows.map((r) => `<tr><td>${r.编号}</td><td>${r.釉系}</td><td>${r.状态}</td></tr>`).join("");
  root.appendChild(table);
}
export function meta_batches() {
  return { key: "batches", title: "坯批", product: "窑火台" };
}
