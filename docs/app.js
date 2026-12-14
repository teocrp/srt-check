"use strict";

const FILES = ["srt_check/__init__.py", "srt_check/core.py", "srt_check/quality.py"];
const SAMPLE_OK = "1\n00:00:00,000 --> 00:00:03,200\nHola, bienvenidos a este nuevo episodio.\n\n2\n00:00:03,200 --> 00:00:07,040\nHoy vamos a hablar de cómo se diseña\nun restaurante desde cero.\n";
const SAMPLE_LOOP = "1\n00:00:00,000 --> 00:00:04,000\nBuenas tardes, empezamos la reunión.\n\n2\n00:00:30,000 --> 00:00:32,000\nGracias por ver el video.\n\n3\n00:00:32,000 --> 00:00:34,000\nGracias por ver el video.\n\n4\n00:00:34,000 --> 00:00:36,000\nGracias por ver el video.\n\n5\n00:00:36,000 --> 00:00:38,000\nno no no no no no no no no no no no\n";

const $ = (id) => document.getElementById(id);
let runPython = null;
let fileName = "";

async function setup() {
  const pyodide = await loadPyodide();
  pyodide.FS.mkdirTree("/home/pyodide/srt_check");
  for (const path of FILES.concat(["demo_glue.py"])) {
    const response = await fetch(path);
    if (!response.ok) throw new Error("Could not load " + path);
    pyodide.FS.writeFile("/home/pyodide/" + path, await response.text());
  }
  pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  const glue = pyodide.pyimport("demo_glue");
  runPython = (text, name, whisper) => glue.run(text, name, whisper);
  $("status").textContent = "Ready.";
  $("run").disabled = false;
}

function show(report) {
  const body = $("results").querySelector("tbody");
  body.replaceChildren();
  for (const issue of report.issues) {
    const row = body.insertRow();
    const cells = [issue.severity, issue.code, issue.cue ?? "", issue.line ?? "", issue.message];
    cells.forEach((value, i) => {
      const cell = row.insertCell();
      cell.textContent = String(value);
      if (i === 0) cell.className = issue.severity;
    });
  }
  $("summary").textContent = report.cues + " cue(s), " + report.errors + " error(s), " + report.warnings + " warning(s) (" + report.format.toUpperCase() + ")";
  $("summary").hidden = false;
  $("results").hidden = report.issues.length === 0;
}

function check() {
  const text = $("text").value;
  try {
    show(JSON.parse(runPython(text, fileName, $("whisper").checked)));
    $("status").textContent = "";
  } catch (error) {
    $("status").textContent = "Something went wrong: " + error;
  }
}

$("run").addEventListener("click", check);
$("file").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  fileName = file.name;
  $("text").value = await file.text(); // read locally, never sent anywhere
});
$("sample-ok").addEventListener("click", () => { fileName = ""; $("text").value = SAMPLE_OK; });
$("sample-loop").addEventListener("click", () => { fileName = ""; $("text").value = SAMPLE_LOOP; $("whisper").checked = true; });
$("text").addEventListener("input", () => { fileName = ""; });

setup().catch((error) => { $("status").textContent = "Could not start the Python runtime: " + error; });
