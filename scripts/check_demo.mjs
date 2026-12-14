// Runs the browser demo's Python code under Node with the same Pyodide version as docs/index.html
// and compares it with the command line tool. Setup: npm install pyodide@314.0.8 (in any folder).
// Usage: node scripts/check_demo.mjs
import { loadPyodide } from "pyodide";
import { readFileSync, readdirSync } from "node:fs";
import { execFileSync } from "node:child_process";

const py = await loadPyodide();
py.FS.mkdirTree("/home/pyodide/srt_check");
for (const name of readdirSync("docs/srt_check")) {
  py.FS.writeFile("/home/pyodide/srt_check/" + name, readFileSync("docs/srt_check/" + name, "utf8"));
}
py.FS.writeFile("/home/pyodide/demo_glue.py", readFileSync("docs/demo_glue.py", "utf8"));
py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
const glue = py.pyimport("demo_glue");

let failures = 0;
for (const name of readdirSync("tests/fixtures")) {
  for (const whisper of [false, true]) {
    const path = "tests/fixtures/" + name;
    const demo = JSON.parse(glue.run(readFileSync(path, "utf8"), name, whisper));
    const args = ["-m", "srt_check", "--format", "json", ...(whisper ? ["--whisper"] : []), path];
    let out;
    try { out = execFileSync("python3", args, { encoding: "utf8" }); }
    catch (error) { out = error.stdout; }
    const cli = JSON.parse(out).files[0];
    delete cli.path;
    const same = JSON.stringify(demo) === JSON.stringify(cli);
    if (!same) failures++;
    console.log(same ? "ok  " : "FAIL", name, whisper ? "(whisper)" : "", demo.errors + " errors,", demo.warnings + " warnings");
  }
}
process.exit(failures ? 1 : 0);
