"""Self-contained, offline projects. Never interpolate user input into a document."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Starter:
    match: str
    title: str
    hint: str
    markup: str
    script: str
    style: str = ""

    def render(self):
        return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{self.title}</title>
<style>
body {{ margin:0; min-height:100vh; display:grid; place-items:center;
       background:#102634; color:#f5f8ee; font:18px system-ui }}
main {{ width:min(90vw,420px); text-align:center }}
button,input,a {{ padding:12px; font:inherit; border:0; border-radius:9px }}
button,a {{ cursor:pointer; background:#a7f3cb; color:#102634 }}
button:hover,a:hover {{ background:#ffbf69 }}
{self.style}
</style>
</head>
<body>
<main>
<h1>{self.title}</h1>
{self.markup}
</main>
<script>
"use strict";
{self.script}
</script>
</body>
</html>"""


STARTERS = {
    "snake": Starter(
        r"snake",
        "Orchard Snake",
        "Press Start, then steer with the arrow keys or WASD. Catch the oranges and avoid the walls and your tail.",
        """<canvas width="400" height="400" aria-label="Snake board"></canvas>
<p id="score" aria-live="polite"></p>
<button id="start">Start</button>""",
        """const ctx = document.querySelector("canvas").getContext("2d");
const score = document.querySelector("#score");
const start = document.querySelector("#start");
const keys = {arrowleft:-1, a:-1, arrowright:1, d:1,
              arrowup:-20, w:-20, arrowdown:20, s:20};
let snake, food, dir, next, timer;

function placeFood() {
  const taken = new Set(snake);
  const free = Array.from({length:400}, (_, i) => i).filter(i => !taken.has(i));
  food = free[Math.floor(Math.random() * free.length)];
}
function paint() {
  ctx.fillStyle = "#183947";
  ctx.fillRect(0, 0, 400, 400);
  snake.forEach((p, i) => {
    ctx.fillStyle = i ? "#49c99d" : "#dcff94";
    ctx.fillRect(p % 20 * 20 + 1, Math.floor(p / 20) * 20 + 1, 18, 18);
  });
  if (food !== undefined) {
    ctx.fillStyle = "#ffad52";
    ctx.beginPath();
    ctx.arc(food % 20 * 20 + 10, Math.floor(food / 20) * 20 + 10, 8, 0, 2 * Math.PI);
    ctx.fill();
  }
  score.textContent = "Score · " + (snake.length - 3);
}
function end(message) {
  clearInterval(timer);
  timer = null;
  score.textContent += " · " + message;
}
function step() {
  dir = next;
  const head = snake[0], p = head + dir;
  const wall = p < 0 || p >= 400 || Math.abs(head % 20 - p % 20) > 1;
  const grow = p === food;
  if (wall || (grow ? snake : snake.slice(0, -1)).includes(p)) {
    end("Game over");
    return;
  }
  if (!grow) snake.pop();
  snake.unshift(p);
  if (grow) placeFood();
  paint();
  if (snake.length === 400) end("You win!");
}
function reset() {
  clearInterval(timer);
  snake = [210, 209, 208];
  dir = next = 1;
  placeFood();
  paint();
}
document.addEventListener("keydown", event => {
  const turn = keys[event.key.toLowerCase()];
  if (timer && typeof turn === "number") {
    event.preventDefault();
    if (turn !== -dir) next = turn;
  }
});
start.onclick = () => {
  reset();
  start.textContent = "Restart";
  timer = setInterval(step, 150);
};
reset();""",
        "canvas { width:100%; display:block; border-radius:12px }",
    ),
    "tic": Starter(
        r"tic ?tac ?toe|noughts and crosses",
        "Tic-Tac-Toe",
        "Two people can play on the same screen. Choose an empty square to take a turn.",
        """<div id="board"></div><p id="turn" aria-live="polite"></p>
<button id="reset">New game</button>""",
        """const board = document.querySelector("#board");
const statusLine = document.querySelector("#turn");
const lines = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],
               [1,4,7],[2,5,8],[0,4,8],[2,4,6]];
function reset() {
  let player = "X", done = false;
  const cells = Array(9).fill("");
  board.replaceChildren();
  statusLine.textContent = "X to play";
  cells.forEach((_, i) => {
    const box = document.createElement("button");
    box.setAttribute("aria-label", "Square " + (i+1));
    box.onclick = () => {
      if (done || cells[i]) return;
      box.textContent = cells[i] = player;
      const won = lines.some(line => line.every(n => cells[n] === player));
      done = won || cells.every(Boolean);
      if (done) statusLine.textContent = won ? player + " wins" : "Draw";
      else {
        player = player === "X" ? "O" : "X";
        statusLine.textContent = player + " to play";
      }
    };
    board.append(box);
  });
}
document.querySelector("#reset").onclick = reset;
reset();""",
        """#board { display:grid; grid-template-columns:repeat(3,1fr); gap:8px }
#board button { aspect-ratio:1; font-size:36px }""",
    ),
    "calculator": Starter(
        r"calculator",
        "Pocket Calculator",
        "Choose an operation and enter two numbers. Division by zero displays a message.",
        """<form>
<input type="number" step="any" required aria-label="First number">
<select aria-label="Operation"><option>+</option><option>−</option>
<option>×</option><option>÷</option></select>
<input type="number" step="any" required aria-label="Second number">
<button>Calculate</button>
</form><p><output></output></p>""",
        """const form = document.querySelector("form");
form.onsubmit = event => {
  event.preventDefault();
  const [a,b] = Array.from(form.querySelectorAll("input"), el => el.valueAsNumber);
  const op = form.querySelector("select").value;
  const result = {"+":a+b, "−":a-b, "×":a*b, "÷":a/b}[op];
  document.querySelector("output").textContent =
    op === "÷" && b === 0 ? "Cannot divide by zero" : String(result);
};""",
        "form { display:grid; gap:12px } select { font:inherit; padding:8px }",
    ),
    "todo": Starter(
        r"to ?do|task (?:list|manager)",
        "Today’s List",
        "Add a task, tick it off or remove it. This starter keeps tasks until you reload the page.",
        """<form><input aria-label="Task" placeholder="New task" required>
<button>Add</button></form><ul></ul>""",
        """const form = document.querySelector("form");
const field = form.querySelector("input");
form.onsubmit = event => {
  event.preventDefault();
  if (!field.value.trim()) return;
  const row = document.createElement("li");
  const label = document.createElement("label");
  const tick = document.createElement("input");
  tick.type = "checkbox";
  label.append(tick, " " + field.value.trim());
  tick.onchange = () => label.style.textDecoration = tick.checked ? "line-through" : "";
  const remove = document.createElement("button");
  remove.textContent = "Remove";
  remove.onclick = () => row.remove();
  row.append(label, remove);
  document.querySelector("ul").append(row);
  form.reset();
  field.focus();
};""",
        """li { display:flex; align-items:center; justify-content:space-between; margin:10px 0 }
ul { padding:0 } label { overflow-wrap:anywhere } input { max-width:60% }""",
    ),
    "landing": Starter(
        r"landing page|portfolio (?:website|site)",
        "Field Notes",
        "Here’s a responsive landing page for a walking club. The button reveals the meetup details.",
        """<p>A walking club for early risers.</p>
<button aria-expanded="false" aria-controls="walk">See our next walk</button>
<section hidden id="walk"><h2>River loop · 4 km</h2>
<p>Meet by the stone bridge on Saturday at 8 am. Bring water and walking shoes.</p></section>""",
        """const button = document.querySelector("button");
const walk = document.querySelector("#walk");
button.onclick = () => {
  walk.hidden = !walk.hidden;
  button.setAttribute("aria-expanded", String(!walk.hidden));
  button.textContent = walk.hidden ? "See our next walk" : "Hide details";
};""",
        """body { background:linear-gradient(145deg,#153527,#285b55) }
h1 { font:italic clamp(46px,10vw,76px) Georgia; margin:0 }
section { margin-top:24px; border-top:1px solid #91c8b2 }""",
    ),
}
