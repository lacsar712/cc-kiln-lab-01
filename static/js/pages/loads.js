// 入窑装载辅助
export function loadPayload(form) {
  return {
    编号: form.编号,
    坯批编号: form.坯批编号,
    工艺编号: form.工艺编号,
    窑位: form.窑位,
    实测峰值: Number(form.实测峰值 || 0),
  };
}
export async function render_loads(root, api) {
  const rows = await api("/api/入窑");
  root.innerHTML = "";
  const pre = document.createElement("pre");
  pre.className = "card";
  pre.textContent = JSON.stringify(rows.slice(0, 12), null, 2);
  root.appendChild(pre);
}
export function meta_loads() {
  return { key: "loads", title: "入窑", product: "窑火台" };
}
