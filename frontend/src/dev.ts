import { $, api, button, node, field, toast } from "./common";
const base = "/api/dev",
  feed = $("feed"),
  domain = $("domain") as HTMLSelectElement,
  conversation = $("conversation") as HTMLSelectElement;
let initialized = false,
  paused = true,
  cursor = 0,
  refresh = 0,
  version = 0;
$("theme").onclick = () =>
  (document.documentElement.dataset.theme =
    document.documentElement.dataset.theme === "dark" ? "light" : "dark");
$("logout").onclick = async () => {
  await api(base + "/session", "DELETE");
  events.close();
  location.reload();
};
async function schedule(data: object) {
  await api(base + "/scheduler", "PATCH", data);
  await state();
}
$("pause").onclick = () => void schedule({ paused: !paused });
$("apply").onclick = () =>
  void schedule({
    domainId: +domain.value,
    intervalMs: Math.round(+field("interval").value * 1000),
  });
document.querySelectorAll<HTMLButtonElement>("[data-step]").forEach(
  (b) =>
    (b.onclick = async () => {
      await api(base + "/step", "POST", { track: b.dataset.step });
      await state();
    }),
);
async function inspect() {
  if (!conversation.value) {
    $("context").textContent = "No conversations yet.";
    return;
  }
  const c = await api(base + "/working-memory/" + conversation.value);
  $("context").replaceChildren(
    node("p", "Goal · " + (c.goal || "Unset")),
    node("p", "Topic · " + c.topic + "   /   Mood · " + c.mood),
  );
  for (const [r, t] of c.turns)
    $("context").append(node("small", r), node("p", t));
}
conversation.onchange = inspect;
async function state() {
  const s = await api(base + "/state");
  $("mode").textContent = s.engines.mode;
  $("engines").textContent =
    "Rust Core: " + s.engines.rust + "    ·    C++20 Kernel: " + s.engines.cpp;
  paused = s.scheduler.paused;
  $("pause").textContent = paused ? "Resume" : "Pause";
  $("activity").textContent = s.job ? "Working…" : "Step";
  document
    .querySelectorAll<HTMLButtonElement>("[data-step]")
    .forEach((b) => (b.disabled = !!s.job));
  if (!initialized) {
    initialized = true;
    field("interval").value = String(s.scheduler.intervalMs / 1000);
    for (const d of s.domains) domain.add(new Option(d.name, d.id));
    domain.value = String(s.scheduler.domainId);
  }
  $("chem").replaceChildren();
  for (const k of [
    "dopamine",
    "serotonin",
    "oxytocin",
    "cortisol",
    "adenosine",
  ]) {
    const row = node("div", "", "chemical"),
      bar = document.createElement("progress");
    bar.max = 1000;
    bar.value = s.chemistry[k] ?? 500;
    row.append(
      node("span", k),
      bar,
      node("small", Math.round(bar.value / 10) + "%"),
    );
    $("chem").append(row);
  }
  $("heat").replaceChildren();
  for (const d of s.domains) {
    const box = node("div", d.name, "cell");
    box.append(node("b", d.count));
    box.style.background =
      "rgba(29,184,158," + Math.min(0.5, 0.05 + 0.014 * d.count) + ")";
    $("heat").append(box);
  }
  const old = conversation.value,
    threads = await api("/api/chat/conversations");
  conversation.replaceChildren();
  for (const t of threads) conversation.add(new Option(t.title, t.id));
  if (threads.some((x: any) => x.id === old)) conversation.value = old;
  await inspect();
}
async function facts(append = false) {
  const n = ++version;
  if (!append) cursor = 0;
  const rows = await api(
    base +
      "/facts?" +
      new URLSearchParams({
        query: field("query").value,
        scope: field("scope").value,
        after: String(cursor),
      }),
  );
  if (n !== version) return;
  if (!append) $("facts").replaceChildren();
  $("next").hidden = rows.length < 40;
  for (const f of rows) {
    cursor = f.id;
    const r = node("div", "", "fact");
    r.append(
      node("strong", f.title),
      node(
        "small",
        f.deleted
          ? "Deleted"
          : f.quarantine
            ? "Quarantined"
            : f.pinned
              ? "Pinned"
              : "Active",
      ),
    );
    for (const action of [
      f.pinned ? "unpin" : "pin",
      f.deleted || f.quarantine ? "restore" : "quarantine",
      ...(f.deleted ? [] : ["delete"]),
    ]) {
      r.append(
        button(action, async () => {
          await api(base + "/facts/" + f.id, "PATCH", {
            action,
            expectedRevision: f.revision,
          });
          await facts();
        }),
      );
    }
    $("facts").append(r);
  }
}
$("query").oninput = $("scope").onchange = () => void facts();
$("next").onclick = () => void facts(true);
const events = new EventSource(base + "/events");
events.onopen = () => {
  $("connection").textContent = "Live";
};
events.onmessage = (e) => {
  const item = JSON.parse(e.data),
    d = item.data,
    detail = node("details");
  const brief =
    item.kind === "matrix"
      ? d.title + " · Score " + Number(d.score).toFixed(3)
      : d.payload?.hypothesis ||
        d.payload?.title ||
        (d.payload?.verified ? "Verified practice" : d.outcome) ||
        d.mode ||
        "";
  detail.append(
    node(
      "summary",
      new Date(item.time).toLocaleTimeString() +
        "  ·  " +
        item.kind +
        "  " +
        brief,
    ),
    node("pre", JSON.stringify(d, null, 2)),
  );
  feed.prepend(detail);
  while (feed.children.length > 120) feed.lastElementChild?.remove();
  if (item.kind === "explore") void facts();
  clearTimeout(refresh);
  refresh = window.setTimeout(() => void state(), 140);
};
events.onerror = async () => {
  $("connection").textContent = "Reconnecting";
  try {
    await state();
  } catch (e) {
    if (String(e).includes("Locked")) {
      events.close();
      location.reload();
    } else toast(e);
  }
};
events.addEventListener("reset", () => {
  feed.replaceChildren();
  void state();
});
void state();
void facts();
