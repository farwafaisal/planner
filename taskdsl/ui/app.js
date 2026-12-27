"use strict";
// All task text is inserted with textContent, never as HTML.

const $ = (id) => document.getElementById(id);
const PRIORITIES = ["low", "medium", "high", "urgent"];
const FILTERS = {
  "All": () => true,
  "Open": (t) => !t.done,
  "Done": (t) => t.done,
  "Overdue": (t) => t.overdue,
  "Blocked": (t) => t.blocked,
  "Urgent + high": (t) => t.priority === "urgent" || t.priority === "high",
};
let state = { tasks: [], output: [], tree: "", error: null, today: "" };
let filter = "All";

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const quote = (text) => '"' + text.replace(/\\/g, "\\\\").replace(/"/g, '\\"') + '"';
const day = (iso) => new Date(iso + "T00:00:00");
const format = (iso, options) => day(iso).toLocaleDateString("en-GB", options);
const daysLeft = (iso) => Math.round((day(iso) - day(state.today)) / 86400000);

async function run(source = $("source").value) {
  try {
    const response = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source, today: $("today").value }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    state = data;
  } catch (problem) {
    state = { ...state, error: { message: "Could not run the script: " + problem.message } };
  }
  render();
  return !state.error;
}

// A button adds one statement to the script, so the script stays the only source of truth.
async function append(statement) {
  const before = $("source").value;
  const after = before.trimEnd() + "\n" + statement + "\n";
  $("source").value = after;
  if (!(await run(after))) {
    const message = state.error.message;
    $("source").value = before;
    await run(before);
    showError(message);
  }
}

function showError(message) {
  $("alert").hidden = !message;
  $("drawerError").hidden = !message;
  $("alertText").textContent = message;
  $("drawerError").textContent = message;
}

function card(task) {
  const box = el("article", "card" + (task.done ? " done" : ""));
  box.append(el("h3", "", task.title));

  const check = el("button", "round check", task.done ? "✓" : "○");
  check.title = task.blocked ? "Blocked: finish " + task.needs.join(", ") + " first"
    : task.done ? "Reopen" : "Complete";
  check.setAttribute("aria-label", check.title + ": " + task.title);
  check.disabled = task.blocked;
  check.onclick = () => append((task.done ? "reopen " : "complete ") + quote(task.title) + ";");
  box.append(check);

  const tags = el("div", "tags");
  if (task.project) tags.append(el("span", "", "@ " + task.project));
  task.tags.forEach((tag) => tags.append(el("span", "", "#" + tag)));
  box.append(tags);

  const meter = el("div", "meter");
  meter.title = "Priority: " + task.priority;
  PRIORITIES.forEach((_, i) =>
    meter.append(el("i", i <= PRIORITIES.indexOf(task.priority) ? "fill" : "")));
  box.append(meter);

  const foot = el("div", "foot");
  const label = el("span", "", "Priority ");
  label.append(el("b", "", task.priority));
  let status = "no date", late = false;
  if (task.done) status = "done";
  else if (task.due) {
    const left = daysLeft(task.due);
    late = left < 0;
    status = late ? -left + "d late" : left === 0 ? "today" : left + "d left";
  }
  foot.append(label, el("span", "badge" + (late ? " late" : ""), status));
  box.append(foot);

  task.needs.forEach((name) => {
    const need = el("div", "need");
    need.append(el("i", "", "↳"), el("span", "", "after " + name));
    box.append(need);
  });
  return box;
}

// Tasks grouped by the Monday of their due week, oldest first; undated last.
function weeks(tasks) {
  const groups = new Map();
  [...tasks].sort((a, b) => (a.due || "9999").localeCompare(b.due || "9999")).forEach((task) => {
    let key = "none";
    if (task.due) {
      const monday = day(task.due);
      monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
      key = [monday.getFullYear(), monday.getMonth() + 1, monday.getDate()]
        .map((n) => String(n).padStart(2, "0")).join("-");
    }
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(task);
  });
  return [...groups];
}

function renderTimeline(tasks) {
  const rail = el("div", "rail");
  const scrubber = $("scrubber");
  scrubber.replaceChildren(el("span", "label", "Weeks"));
  weeks(tasks).forEach(([key, items]) => {
    const dated = key !== "none";
    const past = dated && items.every((t) => t.due < state.today) && items.some((t) => !t.done);
    const column = el("div", "column" + (past ? " past" : ""));
    column.append(el("div", "node", String(items.length)));
    const when = el("div", "when", dated ? format(key, { day: "numeric", month: "short" }) : "Someday");
    when.append(el("small", "", dated ? "Week of " + format(key, { year: "numeric", month: "long", day: "numeric" }) : "No due date"));
    const stack = el("div", "stack");
    items.forEach((task) => stack.append(card(task)));
    column.append(when, stack);
    rail.append(column);

    const stop = el("button", "stop", dated ? format(key, { day: "numeric", month: "short" }) : "Someday");
    const open = items.filter((t) => !t.done).length;
    if (open) stop.append(el("sup", "", String(open)));
    stop.onclick = () => {
      showView("timeline");
      scrubber.querySelectorAll(".stop").forEach((s) => s.classList.toggle("on", s === stop));
      $("timeline").scrollTo({ left: column.offsetLeft - rail.offsetLeft - 40 });
    };
    scrubber.append(stop);
  });
  if (!tasks.length) rail.append(el("p", "empty", "No tasks here. Press + or write a script."));
  const add = el("button", "round add", "+");
  add.setAttribute("aria-label", "Add a task");
  add.onclick = () => $("addDialog").showModal();
  rail.append(add);
  $("timeline").replaceChildren(rail);
}

function renderBoard(tasks) {
  $("board").replaceChildren(...[...PRIORITIES].reverse().map((priority) => {
    const lane = el("div", "lane");
    lane.append(el("h2", "", priority[0].toUpperCase() + priority.slice(1)));
    tasks.filter((t) => t.priority === priority).forEach((t) => lane.append(card(t)));
    return lane;
  }));
}

function render() {
  const all = state.tasks;
  const done = all.filter((t) => t.done).length;
  const next = all.filter((t) => !t.done && !t.blocked && t.due)
    .sort((a, b) => a.due.localeCompare(b.due))[0];
  const percent = all.length ? Math.round((100 * done) / all.length) : 0;
  $("next").textContent = next ? next.title : "-";
  $("total").textContent = all.length;
  $("done").textContent = done;
  $("overdue").textContent = all.filter((t) => t.overdue).length;
  $("blocked").textContent = all.filter((t) => t.blocked).length;
  $("percent").textContent = percent + "%";
  $("ring").style.setProperty("--p", percent);
  $("todayLabel").textContent = state.today
    ? format(state.today, { weekday: "long", day: "numeric", month: "long" }) : "";

  $("chips").replaceChildren(...Object.keys(FILTERS).map((name) => {
    const chip = el("button", "chip" + (name === filter ? " on" : ""), name);
    chip.onclick = () => { filter = name; render(); };
    return chip;
  }));
  const visible = all.filter(FILTERS[filter]);
  renderTimeline(visible);
  renderBoard(visible);
  $("outputText").textContent = state.output.join("\n") || "The script printed nothing.";
  $("treeText").textContent = state.tree || "Fix the syntax errors to see the tree.";
  showError(state.error ? state.error.message : "");
}

function showView(name) {
  document.querySelectorAll(".view").forEach((v) => { v.hidden = v.id !== name; });
  document.querySelectorAll("[data-view]").forEach((b) => b.classList.toggle("on", b.dataset.view === name));
}

async function loadDemo() {
  const response = await fetch("/api/demo");
  $("source").value = (await response.json()).source;
  filter = "All";
  await run();
}

document.querySelectorAll("[data-view]").forEach((b) => { b.onclick = () => showView(b.dataset.view); });
$("openScript").onclick = () => $("drawer").classList.add("open");
$("closeScript").onclick = () => $("drawer").classList.remove("open");
$("run").onclick = () => run();
$("reset").onclick = loadDemo;
$("today").onchange = () => run();
$("cancelAdd").onclick = () => $("addDialog").close();
$("source").onkeydown = (event) => {
  if (event.ctrlKey && event.key === "Enter") run();
};
$("addForm").onsubmit = (event) => {
  const { title, priority, due } = event.target.elements;
  const date = due.value ? " due " + due.value : "";
  append(`add task ${quote(title.value.trim())} priority ${priority.value}${date};`);
  event.target.reset();
};

const now = new Date();
$("today").value = new Date(now - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
loadDemo();
