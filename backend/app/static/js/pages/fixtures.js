// 夹具辅助
export async function runFixture(api, kind) {
  const map = {
    ok: "/api/夹具/正常",
    color: "/api/夹具/色差旁路",
    low: "/api/夹具/峰值不足",
    dup: "/api/夹具/同窑位双装",
  };
  const path = map[kind];
  if (!path) throw new Error("未知夹具");
  return api(path, { method: "POST", body: "{}" });
}
export async function render_fixtures(root, api) {
  root.innerHTML = "";
  const row = document.createElement("div");
  row.className = "row";
  ["ok", "color", "low", "dup"].forEach((kind) => {
    const btn = document.createElement("button");
    btn.className = "btn";
    btn.textContent = "夹具 " + (kind === "dup" ? "同窑位双装" : kind);
    btn.onclick = async () => {
      const r = await runFixture(api, kind);
      alert(kind === "dup" ? `折叠命运：${r.折叠命运}` : JSON.stringify(r));
    };
    row.appendChild(btn);
  });
  root.appendChild(row);
}
export function meta_fixtures() {
  return { key: "fixtures", title: "夹具", product: "窑火台" };
}
