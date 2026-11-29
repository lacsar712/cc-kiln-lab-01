// 夹具辅助
export async function runFixture(api, kind) {
  const map = {
    ok: "/api/夹具/正常",
    color: "/api/夹具/色差旁路",
    low: "/api/夹具/峰值不足",
  };
  const path = map[kind];
  if (!path) throw new Error("未知夹具");
  return api(path, { method: "POST", body: "{}" });
}
export async function render_fixtures(root, api) {
  root.innerHTML = "";
  const row = document.createElement("div");
  row.className = "row";
  ["ok", "color", "low"].forEach((kind) => {
    const btn = document.createElement("button");
    btn.className = "btn";
    btn.textContent = "夹具 " + kind;
    btn.onclick = async () => {
      const r = await runFixture(api, kind);
      alert(JSON.stringify(r));
    };
    row.appendChild(btn);
  });
  root.appendChild(row);
}
export function meta_fixtures() {
  return { key: "fixtures", title: "夹具", product: "窑火台" };
}
