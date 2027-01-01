// One question card: answer, page image, edit, delete and help links.
function helpText(text) {
  return /[ğışİ]|\b(nedir|nelerdir|hangi|midir)\b/i.test(text)
    ? "Bu çalışma sorusunu anlamadım. Konuyu basitçe açıkla ve cevabın doğru olup olmadığını kontrol et."
    : "I did not understand this study question. Explain it simply, in the language of the question, and check whether the answer is correct.";
}

function googleUrl(question) {
  const words = question.text.split(/\s+/).slice(0, 32).join(" ");
  return "https://www.google.com/search?q=" + encodeURIComponent(words);
}

function chatgptUrl(question) {
  const prompt = `${helpText(question.text)}\n\n${question.text}\n\n${question.answer}`.slice(0, 1500);
  return "https://chatgpt.com/?q=" + encodeURIComponent(prompt.toWellFormed());
}

function makeDetails(label, ...children) {
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = label;
  details.append(summary, ...children);
  return details;
}

function makeElement(tag, text, className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  element.className = className;
  return element;
}

function editQuestion(card, question, title, body) {
  if (card.querySelector("textarea")) return;
  const box = document.createElement("div");
  const fields = [question.text, question.answer].map(value => {
    const field = document.createElement("textarea");
    field.value = value;
    field.rows = Math.min(12, value.split("\n").length + 2);
    return field;
  });
  const save = makeButton("Save", async () => {
    const response = await fetch("/questions/" + question.id, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: fields[0].value, answer: fields[1].value })
    });
    if (!response.ok) return alert("Could not save (question and answer cannot be empty)");
    Object.assign(question, await response.json());
    title.textContent = question.text;
    body.textContent = question.answer;
    box.remove();
  });
  box.append(...fields, save, makeButton("Cancel", () => box.remove()));
  card.append(box);
}

async function deleteQuestion(card, question) {
  const response = await fetch("/questions/" + question.id, { method: "DELETE" });
  if (!response.ok) return;
  questions = questions.filter(item => item !== question);
  card.remove();
}

function addCard(question) {
  const card = makeElement("div", "", "card");
  const title = makeElement("b", question.text, "multiline");
  const body = makeElement("p", question.answer, "multiline");
  const source = makeElement("small", `p. ${question.page}: ${question.evidence}`);
  const image = document.createElement("img");
  image.loading = "lazy";
  image.src = `/jobs/${question.job_id}/pages/${question.page}`;
  card.append(
    title,
    makeDetails("Answer", body, source),
    makeDetails("Show page " + question.page, image),
    makeButton("Delete", () => deleteQuestion(card, question)),
    makeButton("Edit", () => editQuestion(card, question, title, body)),
    makeButton("Ask Google", () => window.open(googleUrl(question), "_blank", "noopener")),
    makeButton("Ask ChatGPT", () => window.open(chatgptUrl(question), "_blank", "noopener")));
  list.append(card);
}