import { $, dialog, toast } from "./common";
import { motion, beat } from "./body";
const Recognition =
  (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
const synth = window.speechSynthesis;
export class Voice {
  call = false;
  muted = false;
  busy = false;
  speaking = false;
  generation = 0;
  timer = 0;
  accepted = false;
  intention = false;
  retry = 0;
  rec: any = null;
  last = "";
  constructor(
    public send: (s: string) => void,
    public stop: () => void,
    public settings: () => any,
  ) {
    $("call").onclick = () => (this.call ? this.end() : this.ask(true));
    let hold = 0,
      held = false;
    $("mic").onpointerdown = () => {
      held = false;
      hold = window.setTimeout(() => {
        held = true;
        this.ask(false);
      }, 350);
    };
    $("mic").onpointerup = () => {
      clearTimeout(hold);
      if (held) this.rec?.stop();
    };
    $("mic").onpointercancel = () => clearTimeout(hold);
    $("mic").onclick = () => {
      if (held) {
        held = false;
        return;
      }
      if (this.rec) this.rec.stop();
      else this.ask(false);
    };
    $("allow").onclick = () => {
      this.accepted = true;
      dialog("consent").close();
      this.ask(this.intention);
    };
    $("deny").onclick = () => dialog("consent").close();
    $("end").onclick = () => this.end();
    $("mute").onclick = () => {
      this.muted = !this.muted;
      if (this.muted) this.retire();
      else this.listen();
      this.paint();
    };
    $("interrupt").onclick = $("silence").onclick = () => {
      this.hush();
      this.stop();
      this.resume();
    };
    window.addEventListener("pagehide", () => this.end());
  }
  paint() {
    $("voicebar").hidden = !this.call;
    $("call").textContent = this.call ? "End call" : "◖  Voice call";
    $("mute").textContent = this.muted ? "Unmute" : "Mute";
    $("silence").hidden = !this.speaking;
    $("mic").textContent = this.rec ? "Listening…" : "Microphone";
    motion(
      this.speaking
        ? "Speaking"
        : this.busy
          ? "Thinking"
          : this.rec
            ? "Listening"
            : "Idle",
    );
  }
  ask(call: boolean) {
    if (!Recognition || !window.isSecureContext || (call && !synth)) {
      toast("Speech is unavailable in this browser. You can still type.");
      return;
    }
    this.intention = call;
    if (!this.accepted) {
      dialog("consent").showModal();
      return;
    }
    this.hush();
    this.retire();
    this.call = call;
    this.muted = false;
    this.retry = 0;
    this.listen();
  }
  listen() {
    if (this.rec || this.muted || !Recognition) return;
    const r = (this.rec = new Recognition());
    r.lang = this.settings().voiceLanguage || "en-US";
    r.continuous = false;
    r.interimResults = true;
    r.onresult = (e: any) => {
      if (this.rec !== r) return;
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const item = e.results[i];
        if (!item.isFinal) continue;
        const text = item[0].transcript.trim();
        if (
          !text ||
          (this.speaking &&
            this.last.toLowerCase().includes(text.toLowerCase()))
        )
          continue;
        this.retry = 0;
        this.retire();
        this.hush();
        this.stop();
        this.send(text);
        break;
      }
    };
    r.onend = () => {
      if (this.rec !== r) return;
      this.rec = null;
      this.paint();
      if (this.call && ++this.retry < 8) this.resume();
      else if (this.retry >= 8) this.end();
    };
    r.onerror = (e: any) => {
      if (this.rec !== r || e.error === "no-speech") return;
      this.end();
      toast(
        "Speech input stopped. Check microphone permissions and browser support.",
      );
    };
    try {
      r.start();
      this.paint();
    } catch {
      this.end();
      toast("Cannot start speech recognition.");
    }
  }
  retire() {
    const r = this.rec;
    this.rec = null;
    r?.abort();
    this.paint();
  }
  resume() {
    if (this.call && !this.muted)
      setTimeout(() => {
        if (this.call && !this.muted) this.listen();
      }, 260);
  }
  hush() {
    ++this.generation;
    clearTimeout(this.timer);
    synth?.cancel();
    this.speaking = false;
    this.paint();
  }
  end() {
    this.call = false;
    this.muted = false;
    this.retire();
    this.hush();
  }
  read(text: string) {
    if (!synth) {
      toast("No speech synthesis service.");
      return;
    }
    this.hush();
    const parts =
      text
        .replace(
          /```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)|`[^`]*`|https?:\/\/\S+|<[^>]+>/g,
          " ",
        )
        .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
        .replace(/[*_#~|>$]/g, "")
        .replace(/\s+/g, " ")
        .match(/[^.?!。！？]{1,154}[.?!。！？]*/gu) || [];
    const generation = this.generation;
    const next = () => {
      if (generation !== this.generation) return;
      const s = parts.shift();
      if (!s) {
        this.speaking = false;
        this.paint();
        this.resume();
        return;
      }
      this.last = s;
      this.speaking = true;
      this.paint();
      const u = new SpeechSynthesisUtterance(s);
      u.voice =
        synth.getVoices().find((v) => v.voiceURI === this.settings().voice) ||
        null;
      u.lang = u.voice?.lang || this.settings().voiceLanguage;
      let done = false;
      u.onboundary = beat;
      const finish = () => {
        if (done || generation !== this.generation) return;
        done = true;
        clearTimeout(this.timer);
        next();
      };
      u.onend = u.onerror = finish;
      this.timer = window.setTimeout(
        () => {
          synth.cancel();
          finish();
        },
        Math.max(6000, s.length * 155),
      );
      synth.speak(u);
    };
    next();
    this.resume();
  }
}
