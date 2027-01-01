// Study mode with spaced review, saved in this browser.
const DAY = 24 * 60 * 60 * 1000;
const WAIT_DAYS = [1, 3, 7, 14, 30];
const studyButton = byId("study");
const studyBox = byId("study-box");
const cardKey = question => question.job_id + "|" + question.text;

function loadProgress() {
  try {
    return JSON.parse(localStorage.getItem("study-progress")) || {};
  } catch {
    return {};
  }
}

function saveAnswer(question, knew) {
  const progress = loadProgress();
  const old = progress[cardKey(question)]?.level || 0;
  const level = knew ? Math.min(old + 1, WAIT_DAYS.length) : 0;
  progress[cardKey(question)] = { level, due: knew ? Date.now() + WAIT_DAYS[level - 1] * DAY : 0 };
  try {
    localStorage.setItem("study-progress", JSON.stringify(progress));
  } catch {
    alert("Progress could not be saved in this browser");
  }
}

function setStudyMode(on) {
  studyBox.hidden = !on;
  list.hidden = on;
  studyButton.textContent = on ? "Back to list" : "Study";
}

function showStudyCard(queue, total) {
  if (!queue.length) {
    studyBox.replaceChildren(makeElement("small", `Finished: ${total} questions.`));
    return;
  }
  const [question, ...rest] = queue;
  const answer = makeElement("p", question.answer, "multiline");
  const answerWith = knew => {
    saveAnswer(question, knew);
    showStudyCard(knew ? rest : [...rest, question], total);
  };
  const known = makeButton("I knew it", () => answerWith(true));
  const again = makeButton("Again", () => answerWith(false));
  const reveal = makeButton("Show answer", () => {
    answer.hidden = known.hidden = again.hidden = false;
    reveal.hidden = true;
  });
  answer.hidden = known.hidden = again.hidden = true;
  studyBox.replaceChildren(
    makeElement("small", `${queue.length} left - p. ${question.page}`),
    makeElement("p", question.text, "multiline"),
    answer, reveal, known, again);
}

studyButton.onclick = () => {
  if (!studyBox.hidden) return setStudyMode(false);
  if (!questions.length) return alert("Open a finished PDF first");
  const progress = loadProgress();
  let queue = questions.filter(q => !(progress[cardKey(q)]?.due > Date.now()));
  if (!queue.length) {
    if (!confirm("Nothing to review today. Study all questions anyway?")) return;
    queue = [...questions];
  }
  // Random order, with cards seen before first.
  queue.sort(() => Math.random() - 0.5);
  queue.sort((a, b) => (progress[cardKey(a)] ? 0 : 1) - (progress[cardKey(b)] ? 0 : 1));
  setStudyMode(true);
  showStudyCard(queue, queue.length);
};

window.addEventListener("hashchange", () => setStudyMode(false));