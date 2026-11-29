// 窑规辅助
export function rulePairs(rows) {
  return Object.fromEntries(rows.map((r) => [r.键, r.值]));
}
export async function render_rules(root, api) {
  const rows = await api("/api/窑规");
  root.innerHTML = "";
  const pre = document.createElement("pre");
  pre.className = "card";
  pre.textContent = JSON.stringify(rulePairs(rows), null, 2);
  root.appendChild(pre);
}
export function meta_rules() {
  return { key: "rules", title: "窑规", product: "窑火台" };
}
