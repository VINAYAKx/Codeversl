export const $ = (id: string) => document.getElementById(id)!;
export const field = (id: string) => $(id) as HTMLInputElement;
export const dialog = (id: string) => $(id) as HTMLDialogElement;
export function node(tag: string, text = "", cls = "") {
  const x = document.createElement(tag);
  x.textContent = text;
  x.className = cls;
  return x;
}
export function button(name: string, fn: () => void) {
  const x = document.createElement("button");
  x.type = "button";
  x.innerText = name;
  x.onclick = fn;
  return x;
}
let timer = 0;
export function toast(msg: unknown) {
  const t = $("toast");
  t.textContent = String(msg);
  t.hidden = false;
  clearTimeout(timer);
  timer = window.setTimeout(() => (t.hidden = true), 4300);
}
export async function api(
  url: string,
  method = "GET",
  data?: unknown,
  headers: Record<string, string> = {},
) {
  const r = await fetch(url, {
    method,
    headers: {
      ...headers,
      "Content-Type": "application/json",
      "X-CSRF-Token":
        document.querySelector<HTMLMetaElement>("meta[name=csrf]")!.content,
    },
    body: JSON.stringify(data),
  });
  if (!r.ok) {
    if (r.status === 401) throw Error("Locked");
    if (r.status === 429) throw Error("Please wait before trying again.");
    throw Error(
      (await r.json().catch(() => ({}))).error ||
        "Request failed. Reload and try again.",
    );
  }
  return r.json();
}
window.addEventListener("unhandledrejection", (e) => toast(e.reason));
