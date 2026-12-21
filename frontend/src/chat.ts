import { $, api, node, button, field, dialog, toast } from "./common";
import { marked } from "marked";
import DOMPurify from "dompurify";
import hljs from "highlight.js/lib/core";
import python from "highlight.js/lib/languages/python";
import javascript from "highlight.js/lib/languages/javascript";
import cpp from "highlight.js/lib/languages/cpp";
import typescript from "highlight.js/lib/languages/typescript";
import rust from "highlight.js/lib/languages/rust";
import sql from "highlight.js/lib/languages/sql";
import xml from "highlight.js/lib/languages/xml";
import katex from "katex";
import { Voice } from "./voice";
import { aura } from "./body";
hljs.registerLanguage("cpp", cpp);
hljs.registerLanguage("typescript", typescript);
hljs.registerLanguage("rust", rust);
hljs.registerLanguage("sql", sql);
hljs.registerLanguage("python", python);
hljs.registerLanguage("html", xml);
hljs.registerLanguage("javascript", javascript);
const path = "/api/chat",
  prompt = $("prompt") as HTMLTextAreaElement,
  thread = $("thread");
type Msg = { text: string; role: string; turnId: string };
let cid = crypto.randomUUID() as string,
  items: Msg[] = [],
  prefs: any = {},
  pending = "",
  current = "",
  cancelled = false;
let history: { id: string; title: string }[] = [];
const voice = new Voice(
  (s) => void send(s),
  () => void stop(),
  () => prefs,
);
function apply() {
  document.documentElement.dataset.theme = prefs.theme;
  $("providerLabel").textContent =
    prefs.provider === "offline" ? "Native Offline" : prefs.model;
  $("auto").setAttribute("aria-checked", String(prefs.autoVoice));
}
function voices() {
  let el = $("voice") as HTMLSelectElement;
  el.replaceChildren(
    new Option("Browser default", ""),
    ...(window.speechSynthesis?.getVoices() || []).map(
      (v) => new Option(v.name, v.voiceURI),
    ),
  );
  el.value = prefs.voice || "";
}
window.speechSynthesis?.addEventListener?.("voiceschanged", voices);
$("settings").onclick = () => {
  voices();
  for (const [k, v] of Object.entries(prefs))
    if ($(k)) field(k).value = String(v);
  field("apiKey").value = "";
  $("modelFields").hidden = prefs.provider === "offline";
  $("error").textContent = "";
  dialog("prefs").showModal();
};
$("close").onclick = () => dialog("prefs").close();
field("provider").onchange = () => {
  $("modelFields").hidden = field("provider").value === "offline";
  field("baseUrl").value = field("apiKey").value = field("model").value = "";
};
$("prefsForm").onsubmit = async (e) => {
  e.preventDefault();
  const data = Object.fromEntries(
    ["provider", "model", "baseUrl", "theme", "voice", "voiceLanguage"].map(
      (k) => [k, field(k).value],
    ),
  );
  if (field("apiKey").value) data.apiKey = field("apiKey").value;
  try {
    prefs = await api(path + "/settings", "PATCH", data);
    apply();
    dialog("prefs").close();
  } catch (e) {
    $("error").textContent = String(e);
  }
};
$("auto").onclick = async () => {
  prefs = await api(path + "/settings", "PATCH", {
    autoVoice: !prefs.autoVoice,
  });
  apply();
  if (!prefs.autoVoice) voice.hush();
};
function historyList() {
  const q = field("filter").value.toLowerCase();
  $("history").replaceChildren(
    ...history
      .filter((x) => x.title.toLowerCase().includes(q))
      .map((x) => {
        const b = button(x.title, () => void openChat(x.id));
        if (x.id === cid) b.className = "selected";
        return b;
      }),
  );
}
async function refresh() {
  history = await api(path + "/conversations");
  historyList();
}
field("filter").oninput = historyList;
function sidebar() {
  document.body.classList.toggle("fold");
}
$("toggle").onclick = $("collapse").onclick = sidebar;
async function openChat(id = "") {
  if (current) return;
  voice.end();
  cid = id || crypto.randomUUID();
  items = [];
  visible = 24;
  draw();
  historyList();
  if (innerWidth < 800) document.body.classList.remove("fold");
  if (id) {
    const result = await api(path + "/conversations/" + id);
    if (id === cid) {
      items = result;
      draw();
    }
  }
  prompt.focus();
}
$("new").onclick = () => void openChat();
function longBlock(el: HTMLElement, text: string, plain = false) {
  // Keep the full string for copy and render only one page of a long reply.
  const chunks: string[] = [];
  for (let start = 0; start < text.length; ) {
    let end = Math.min(text.length, start + 4400);
    if (end < text.length) {
      const heading = text.lastIndexOf("\n## ", end);
      const line = text.lastIndexOf("\n", end);
      const space = text.lastIndexOf(" ", end);
      end =
        heading > start + 1600
          ? heading
          : line > start + 900
            ? line
            : space > start + 900
              ? space
              : end;
      if (end < text.length && /[\uD800-\uDBFF]/.test(text[end - 1])) end--;
    }
    chunks.push(text.slice(start, end));
    start = end;
  }
  const box = node("div", "", "reader"),
    bar = node("div", "", "row"),
    info = node("b"),
    page = node("div", "", "paper");
  const count = text.trim().split(/\s+/).length;
  const label = node(
    "strong",
    count.toLocaleString("en-US") +
      " words · " +
      text.length.toLocaleString("en-US") +
      " characters",
  );
  const fold = button("Collapse", () => {
    page.hidden = !page.hidden;
    fold.textContent = page.hidden ? "Expand" : "Collapse";
  });
  let current = 0;
  const back = button("‹", () => render(current - 1)) as HTMLButtonElement;
  const next = button("›", () => render(current + 1)) as HTMLButtonElement;
  back.setAttribute("aria-label", "Previous page");
  next.setAttribute("aria-label", "Next page");
  function render(n: number) {
    current = n;
    info.textContent = `${n + 1} / ${chunks.length}`;
    back.disabled = n === 0;
    next.disabled = n === chunks.length - 1;
    page.hidden = false;
    fold.textContent = "Collapse";
    if (plain || text.includes("```"))
      page.replaceChildren(node("div", chunks[n], "rawPage"));
    else format(page, chunks[n]);
    page.scrollTop = 0;
  }
  bar.append(label, node("span", "", "spacer"), fold, back, info, next);
  box.append(bar, page);
  el.append(box);
  render(0);
}
function format(el: HTMLElement, text: string) {
  el.innerHTML = DOMPurify.sanitize(marked.parse(text, { async: false }), {
    USE_PROFILES: { html: true },
    FORBID_TAGS: [
      "style",
      "form",
      "input",
      "button",
      "video",
      "img",
      "audio",
      "iframe",
      "object",
      "embed",
      "link",
      "meta",
      "source",
    ],
    FORBID_ATTR: ["style", "id", "name"],
  });
  el.querySelectorAll("a").forEach((a) => {
    a.target = "_blank";
    a.rel = "noreferrer noopener";
  });
  if (/^(?:x = )?-?\d+(?:\/\d+)?$/.test(text)) {
    el.replaceChildren();
    katex.render(text.replace(/(\d+)\/(\d+)/, "\\frac{$1}{$2}"), el, {
      throwOnError: false,
    });
  } else {
    for (const p of el.querySelectorAll("p,li")) {
      for (const ch of Array.from(p.childNodes)) {
        if (ch.nodeType !== 3 || !ch.textContent?.includes("$")) continue;
        const bits = ch.textContent.split(/(\$\$?[^$]+\$\$?)/g);
        ch.replaceWith(
          ...bits.map((s, i) => {
            if (i % 2 === 0) return document.createTextNode(s);
            const n = node("span");
            katex.render(s.replace(/^\$+|\$+$/g, ""), n, {
              throwOnError: false,
              trust: false,
              maxExpand: 200,
            });
            return n;
          }),
        );
      }
    }
  }
  el.querySelectorAll("p strong").forEach((strong) => {
    if (strong.textContent?.startsWith("Verified · "))
      strong.parentElement?.classList.add("verification");
  });
  el.querySelectorAll<HTMLElement>("pre code").forEach((code) => {
    const src = code.textContent || "",
      pre = code.parentElement!,
      lang = code.className.replace("language-", "");
    if (hljs.getLanguage(lang)) hljs.highlightElement(code);
    const bar = node("div", "", "row codebar");
    bar.append(
      node("small", lang || "text"),
      button("Copy", async () => {
        await navigator.clipboard.writeText(src);
        toast("Copied");
      }),
    );
    if (
      [
        "py",
        "python",
        "python3",
        "javascript",
        "js",
        "ts",
        "typescript",
        "rust",
        "cpp",
        "sql",
      ].includes(lang)
    )
      bar.append(
        button("Run in sandbox", async () => {
          const r = await api(path + "/sandbox", "POST", {
            language: lang,
            code: src,
          });
          let out =
            pre.querySelector("output") || document.createElement("output");
          out.textContent = r.status + "\n" + (r.stdout || "");
          pre.append(out);
        }),
      );
    pre.prepend(bar);
  });
}
let visible = 24;
function draw() {
  document.body.classList.toggle("started", !!(items.length || current));
  const turns = items.filter((m) => m.role === "user").length;
  $("turnCount").hidden = turns < 2;
  $("turnCount").textContent = turns.toLocaleString("en-US") + " turns";
  thread.replaceChildren();
  const begin = Math.max(0, items.length - visible);
  if (begin)
    thread.append(
      button(`Load earlier messages (${begin})`, () => {
        const v = $("viewport"),
          h = v.scrollHeight,
          top = v.scrollTop;
        visible += 24;
        draw();
        v.scrollTop = top + v.scrollHeight - h;
      }),
    );
  for (const [offset, m] of items.slice(begin).entries()) {
    const i = offset + begin;
    const article = node("article", "", m.role);
    if (m.role === "user") {
      if (m.text.length > 6000) longBlock(article, m.text, true);
      else article.textContent = m.text;
    } else {
      const content = node("div");
      if (m.text.length > 6000) longBlock(content, m.text);
      else format(content, m.text);
      const controls = node("div", "", "tools");
      controls.append(
        button("Read aloud", () => voice.read(m.text)),
        button("Copy", async () => {
          await navigator.clipboard.writeText(m.text);
          toast("Copied");
        }),
      );
      if (i === items.length - 1 && !current)
        controls.append(button("Regenerate", () => void send("", m.turnId)));
      article.append(content, controls);
    }
    thread.append(article);
  }
  if (pending) thread.append(node("article", pending, "user"));
  if (current)
    thread.append(node("article", "Thinking…", "assistant thinking"));
  $("send").textContent = current ? "■" : "↑";
  $("send").title = current ? "Stop" : "Send";
  voice.busy = !!current;
  voice.paint();
  const v = $("viewport");
  v.scrollTop = v.scrollHeight;
}
async function stop() {
  if (!current) return;
  cancelled = true;
  await api(path + "/stop", "POST", { conversationId: cid, turnId: current });
}
async function send(text: string, regen = "") {
  if (!text.trim() && !regen) return;
  if (current) {
    await stop();
    for (let i = 0; current && i < 80; i++)
      await new Promise((r) => setTimeout(r, 35));
    if (current) return;
  }
  voice.hush();
  pending = text;
  current = regen || crypto.randomUUID();
  cancelled = false;
  prompt.value = "";
  draw();
  const body = { conversationId: cid, turnId: current };
  try {
    const r = await api(
      path + (regen ? "/regenerate" : ""),
      "POST",
      regen ? body : { ...body, text },
    );
    if (!cancelled && r.status === "complete") {
      if (regen) items.pop();
      else items.push({ text, turnId: current, role: "user" });
      items.push({ ...r, role: "assistant" });
      aura(r.presence.mood);
      if (voice.call || prefs.autoVoice) voice.read(r.text);
    }
    void refresh();
  } finally {
    pending = current = "";
    draw();
    voice.resume();
    prompt.focus();
  }
}
$("composer").onsubmit = (e) => {
  e.preventDefault();
  if (current) void stop();
  else void send(prompt.value);
};
prompt.onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    if (!current) void send(prompt.value);
  }
};
document.querySelectorAll<HTMLButtonElement>(".chips button").forEach(
  (b) =>
    (b.onclick = () => {
      prompt.value = b.innerText;
      prompt.focus();
    }),
);
field("file").onchange = async () => {
  const f = field("file").files?.[0];
  if (f && f.size <= 1000000) {
    const value = prompt.value + "\n" + (await f.text());
    if (value.length <= 250000) prompt.value = value;
    else toast("Use at most 250,000 characters.");
  } else toast("Choose a text file up to 1 MB.");
  field("file").value = "";
};
window.onkeydown = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    document.body.classList.toggle("fold", innerWidth < 800);
    field("filter").focus();
  }
};
async function start() {
  prefs = await api(path + "/settings");
  apply();
  await refresh();
  draw();
  setInterval(async () => {
    if (!document.hidden && !current)
      aura((await api(path + "/presence")).mood);
  }, 10000);
}
void start();
