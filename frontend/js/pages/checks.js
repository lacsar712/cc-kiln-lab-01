// 贯验辅助
export function checkPayload(form) {
  return {
    编号: form.编号,
    入窑编号: form.入窑编号,
    硬度: Number(form.硬度),
    色差: Number(form.色差),
  };
}
export async function render_checks(root, api) {
  const rows = await api("/api/贯验");
  root.innerHTML = "";
  const pre = document.createElement("pre");
  pre.className = "card";
  pre.textContent = JSON.stringify(rows, null, 2);
  root.appendChild(pre);
}
export function meta_checks() {
  return { key: "checks", title: "贯验", product: "窑火台" };
}
