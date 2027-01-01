// Upload, job history and polling.
const byId = id => document.getElementById(id);
const form = byId("form");
const list = byId("list");
const statusLine = byId("status");
const removeJob = byId("remove-job");
const download = byId("download");

let questions = [];
let shown = new Set();
let currentId = null;

function makeButton(label, action) {
  const button = document.createElement("button");
  button.textContent = label;
  button.onclick = action;
  return button;
}

function showProgress(stages) {
  byId("progress").replaceChildren(...stages.map(stage => {
    const line = document.createElement("p");
    const bar = document.createElement("progress");
    bar.max = stage.total || 1;
    bar.value = stage.done;
    const time = Math.floor(stage.seconds / 60) + ":" + String(stage.seconds % 60).padStart(2, "0");
    line.append(bar, ` ${stage.stage} ${stage.done}/${stage.total} - ${time}`);
    return line;
  }));
}

function clearJob() {
  questions = [];
  shown = new Set();
  list.replaceChildren();
  showProgress([]);
  byId("summary").textContent = "";
  download.hidden = true;
  removeJob.hidden = true;
}

function openJob(id) {
  currentId = id;
  location.hash = id;
  clearJob();
  poll(id);
}

async function poll(id) {
  if (id !== currentId) return;
  const response = await fetch("/jobs/" + id);
  if (!response.ok) {
    statusLine.textContent = "Job not found";
    return;
  }
  const job = await response.json();
  if (id !== currentId) return;
  for (const question of job.questions) {
    if (shown.has(question.id)) continue;
    shown.add(question.id);
    questions.push(question);
    addCard(question);
  }
  statusLine.textContent = `${job.filename}: ${job.status} - page ${job.page}/${job.total}, ` +
    `${questions.length} questions`;
  byId("summary").textContent = job.summary ? "AI summary (not verified)\n" + job.summary : "";
  showProgress(job.progress);
  download.hidden = questions.length === 0;
  removeJob.hidden = job.status === "running";
  if (job.status === "running") {
    setTimeout(() => poll(id), 3000);
  } else {
    loadHistory();
  }
}

async function loadHistory() {
  const jobs = await (await fetch("/jobs")).json();
  byId("history").replaceChildren(...jobs.map(job =>
    makeButton(`${job.filename} (${job.status})`, () => openJob(job.id))));
}

form.onsubmit = async event => {
  event.preventDefault();
  byId("start").disabled = true;
  const response = await fetch("/jobs", { method: "POST", body: new FormData(form) });
  const result = await response.json();
  byId("start").disabled = false;
  if (!response.ok) {
    statusLine.textContent = result.detail;
    return;
  }
  openJob(result.id);
  loadHistory();
};

removeJob.onclick = async () => {
  if (!confirm("Delete this PDF and its questions?")) return;
  const response = await fetch("/jobs/" + currentId, { method: "DELETE" });
  if (!response.ok) return;
  currentId = null;
  location.hash = "";
  clearJob();
  statusLine.textContent = "Deleted";
  loadHistory();
};

// Runs after every script file has been loaded.
document.addEventListener("DOMContentLoaded", () => {
  loadHistory();
  if (location.hash) openJob(location.hash.slice(1));
});