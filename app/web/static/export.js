// Markdown and Anki downloads.
function saveFile(name, content, type) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], { type }));
  link.download = name;
  link.click();
}

download.onclick = () => {
  const text = questions.map((q, i) =>
    `## ${i + 1}. ${q.text}\n\n**A:** ${q.answer}\n\n*p. ${q.page}:* ${q.evidence}\n`).join("\n");
  saveFile("questions.md", text, "text/markdown");
};

byId("anki").onclick = () => {
  if (!questions.length) return alert("Open a finished PDF first");
  const clean = text => text.replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/\t/g, " ").replace(/\r?\n/g, "<br>");
  const rows = questions.map(q => `${clean(q.text)}\t${clean(q.answer)}`);
  saveFile("anki.txt", "#separator:tab\n#html:true\n" + rows.join("\n"), "text/plain");
};