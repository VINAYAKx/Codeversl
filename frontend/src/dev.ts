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
  $("coverage").textContent =
    s.domains.filter((d: { count: number }) => d.count > 0).length +
    " / " +
    s.domains.length +
    " domains";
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
const tracks = new Map([
  ["explore", "Explore"],
  ["thought", "Self-thought"],
  ["practice", "Math / Code"],
  ["sleep", "Sleep"],
]);
for (const [key, label] of tracks) {
  const row = node("div", "", "lastTrack");
  row.id = "track-" + key;
  row.append(node("span", label), node("small", "Waiting"));
  $("tracks").append(row);
}
const events = new EventSource(base + "/events");
events.onopen = () => {
  $("connection").textContent = "Live";
};
events.onmessage = (e) => {
  const item = JSON.parse(e.data),
    d = item.data,
    detail = node("details");
  if (item.kind === "tests.case") {
    if (d.runId === currentRun) {
      if (d.index === liveRows.length + 1) {
        liveRows.push(d.case);
        render(liveRows, d.total, false);
      }
    }
    return;
  }
  if (tracks.has(item.kind)) {
    const row = $("track-" + item.kind);
    row.replaceChildren(
      node("span", tracks.get(item.kind)!),
      node("b", d.outcome, d.outcome === "ok" ? "pass" : "fail"),
    );
  }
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

function switchTab(bench: boolean) {
  $("monitor").hidden = bench;
  $("bench").hidden = !bench;
  $("benchTab").setAttribute("aria-pressed", String(bench));
  $("monitorTab").setAttribute("aria-pressed", String(!bench));
}
$("benchTab").onclick = () => switchTab(true);
$("monitorTab").onclick = () => switchTab(false);

type Case = {
  suite: string;
  name: string;
  prompt: string;
  passed: boolean;
  intent: string;
  reply: string;
  replyPreview: string;
  sandboxStatus: string;
  latencyMs: number;
  checks: number;
  failureReason: string | null;
};
let currentRun = "",
  liveRows: Case[] = [];
const titles: Record<string, string> = {
  chat_stress: "Chat Stress",
  dsa_coding: "DSA & Coding",
  math_logic: "Math & Logic",
  isolation_diversity: "Isolation & Diversity",
  custom: "Custom prompt",
};
function showCases(rows: Case[]) {
  const body = $("cases");
  body.replaceChildren();
  for (const item of rows) {
    const row = document.createElement("tr");
    const flag = row.insertCell();
    flag.append(
      node("b", item.passed ? "PASS" : "FAIL", item.passed ? "pass" : "fail"),
    );
    const name = row.insertCell();
    const toggle = button(item.name, () => {
      detail.hidden = !detail.hidden;
      toggle.setAttribute("aria-expanded", String(!detail.hidden));
    });
    toggle.setAttribute(
      "aria-expanded",
      String(item.suite === "custom" || !item.passed),
    );
    name.append(toggle);
    row.insertCell().textContent = item.intent.replaceAll("_", " ");
    row.insertCell().textContent =
      item.checks && item.sandboxStatus === "passed"
        ? item.checks + " checks passed"
        : item.sandboxStatus === "n/a"
          ? "—"
          : item.sandboxStatus;
    row.insertCell().textContent = item.latencyMs + " ms";
    const preview = row.insertCell();
    preview.textContent = item.replyPreview;
    row.onclick = (e) => {
      if (e.target !== toggle) toggle.click();
    };
    const detail = document.createElement("tr");
    detail.hidden = item.suite !== "custom" && item.passed;
    const cell = detail.insertCell();
    cell.colSpan = 6;
    cell.append(node("strong", item.prompt), node("pre", item.reply));
    if (item.failureReason)
      cell.prepend(node("p", item.failureReason, "reason"));
    body.append(row, detail);
  }
}
function render(rows: Case[], total: number, done: boolean) {
  const count = rows.filter((r) => r.passed).length;
  const score = $("scorebar") as HTMLProgressElement;
  score.max = total || 1;
  score.value = count;
  $("score").textContent = count + " / " + (total || "…") + " passed";
  $("progressText").textContent = done
    ? "Complete  ·  " + (rows.length - count) + " failed"
    : "Running  ·  " + rows.length + " complete";
  const breakdown = $("breakdown");
  breakdown.replaceChildren();
  const groups = Object.entries(titles)
    .map(([key, label]) => ({
      label,
      items: rows.filter((r) => r.suite === key),
    }))
    .filter((g) => g.items.length);
  function filter(title: string, items: Case[], selected: boolean) {
    const entry = button(title, () => {
      for (const b of breakdown.children)
        b.classList.toggle("selected", b === entry);
      showCases(items);
    });
    entry.disabled = !done;
    if (selected) entry.classList.add("selected");
    breakdown.append(entry);
    return entry;
  }
  if (groups.length > 1) filter("All results", rows, true);
  for (const g of groups) {
    const passed = g.items.filter((item) => item.passed).length;
    const b = filter(
      g.label + "  " + passed + "/" + g.items.length,
      g.items,
      groups.length === 1,
    );
    b.append(
      node(
        "b",
        passed === g.items.length ? "PASS" : "FAIL",
        passed === g.items.length ? "pass" : "fail",
      ),
    );
  }
  showCases(rows);
}
async function runTests(suite: string, prompt?: string) {
  if (currentRun) return;
  const buttons =
    document.querySelectorAll<HTMLButtonElement>(".runner button");
  const custom = suite === "custom";
  currentRun = crypto.randomUUID();
  liveRows = [];
  buttons.forEach((b) => (b.disabled = true));
  render([], 0, false);
  try {
    const result = await api(
      base + "/tests/" + (custom ? "custom" : "run"),
      "POST",
      custom ? { prompt } : { suite },
      { "X-Test-Run": currentRun },
    );
    render(result.cases, result.total, true);
  } catch (error) {
    $("progressText").textContent = "Run interrupted";
    toast(error);
  } finally {
    currentRun = "";
    buttons.forEach((b) => (b.disabled = false));
  }
}
document
  .querySelectorAll<HTMLButtonElement>("[data-suite]")
  .forEach((b) => (b.onclick = () => void runTests(b.dataset.suite!)));
$("customRun").onsubmit = (e) => {
  e.preventDefault();
  const value = field("customPrompt").value.trim();
  if (value) void runTests("custom", value);
};
