import { $ } from "./common";
const canvas = $("avatar") as HTMLCanvasElement,
  c = canvas.getContext("2d")!;
let x = 0,
  y = 0,
  state = "Idle",
  mood = "calm",
  pulse = 0;
window.addEventListener("pointermove", (event) => {
  x = event.clientX / innerWidth - 0.5;
  y = event.clientY / innerHeight - 0.5;
});
export function motion(s: string) {
  state = s;
  $("state").textContent = s;
}
export function aura(s: string) {
  mood = s;
}
export function beat() {
  pulse = performance.now();
}
function oval(
  x: number,
  y: number,
  a: number,
  b: number,
  fill: string | CanvasGradient,
  angle = 0,
) {
  c.beginPath();
  c.ellipse(x, y, a, b, angle, 0, Math.PI * 2);
  c.fillStyle = fill;
  c.fill();
}
function frame(now: number) {
  requestAnimationFrame(frame);
  if (document.hidden) return;
  const t = matchMedia("(prefers-reduced-motion: reduce)").matches
    ? 0
    : now / 1000;
  const accent =
    state === "Listening"
      ? "#47d5ea"
      : state === "Thinking"
        ? "#a18cff"
        : mood === "warm"
          ? "#ffb47a"
          : mood === "tired"
            ? "#98a9e9"
            : "#20d9b4";
  const paint = (x: number, y: number, r: number, ...stops: string[]) => {
    const g = c.createRadialGradient(x, y, 0, x, y, r);
    stops.forEach((v, i) => g.addColorStop(i / (stops.length - 1), v));
    return g;
  };
  c.clearRect(0, 0, 640, 490);
  c.save();
  c.translate(320, 235);
  oval(
    0,
    0,
    280,
    230,
    paint(0, 0, 228, accent + "8f", accent + "36", accent + "00"),
  );
  for (let i = 0; i < 22; i++) {
    const q = i * 2.4 + t * 0.13,
      r = 190 + (i % 5) * 13;
    oval(
      Math.sin(q) * r,
      Math.cos(q) * r * 0.75,
      2 + (i % 3),
      2 + (i % 3),
      accent + "96",
    );
  }
  oval(0, 214, 172, 18, paint(0, 209, 177, "#143c504d", "#143c5000"));
  c.translate(0, 6 * Math.sin(2 * t));
  const shell = paint(
    -58,
    -140,
    278,
    "#ffffff",
    "#e7f2fb",
    "#7196aa",
    "#2d5068",
  );
  const alloy = paint(-38, 106, 135, "white", "#dfecf4", "#829fb3", "#224052");
  oval(0, 148, 97, 65, alloy);
  for (const d of [-1, 1]) {
    oval(d * 94, 152, 28, 61, alloy, d * 0.54);
    oval(d * 88, 144, 12, 35, "#233e52", d * 0.54);
    oval(d * 88, 144, 6, 25, accent, d * 0.54);
  }
  oval(0, 120, 67, 28, "#234052");
  oval(0, 112, 60, 22, "#52788b");
  c.shadowColor = accent;
  c.shadowBlur = 20;
  oval(0, 165, 26, 26, "#123644");
  oval(0, 165, 19, 19, accent);
  oval(0, 165, 10 + 4 * Math.sin(t * 3), 10 + 4 * Math.sin(t * 3), "white");
  c.shadowBlur = 0;
  c.translate(x * 17, y * 8 - 35);
  c.rotate(x * 0.09);
  for (const d of [-1, 1]) {
    oval(d * 138, 0, 23, 47, "#233f54");
    oval(d * 143, -2, 16, 33, accent);
  }
  oval(0, -12, 141, 128, shell);
  c.translate(x * 20, y * 6);
  oval(0, 3, 120, 94, "#57798c");
  oval(0, 0, 119, 92, paint(-36, -64, 169, "#365266", "#122433", "#050f1e"));
  oval(-40, -58, 55, 11, "#c9ebff1a", -0.17);
  const blink = t % 4.6 > 4.43 ? 0.12 : 1;
  for (const d of [-1, 1]) {
    c.shadowColor = accent;
    c.shadowBlur = 20;
    oval(d * 50 + x * 15, -4 + y * 14, 12, 25 * blink, accent);
    c.shadowBlur = 0;
    oval(d * 50 + x * 15 - 3, -13 + y * 14 * blink, 5, 7 * blink, "#efffff");
    oval(d * 76, 31, 12, 4, "#fa8a935e");
  }
  if (state === "Speaking")
    oval(
      0,
      41,
      21,
      5 +
        (t ? Math.abs(Math.sin(t * 13)) * 9 : 0) +
        (now - pulse < 105 ? 6 : 0),
      accent,
    );
  else {
    c.beginPath();
    c.moveTo(-19, 37);
    c.quadraticCurveTo(0, state === "Thinking" ? 38 : 55, 19, 37);
    c.lineCap = "round";
    c.lineWidth = 6;
    c.strokeStyle = accent;
    c.stroke();
  }
  c.restore();
}
requestAnimationFrame(frame);
