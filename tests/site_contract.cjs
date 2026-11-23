/* Deprecated demo check for in-browser ZIP assembly. verify.py --hub checks prebuilt ZIPs. */
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const [hub, build] = process.argv.slice(2);
const read = (dir, file) => fs.readFileSync(path.join(dir, file), "utf8");
const fragment = JSON.parse(fs.readFileSync(0, "utf8"));
const courses = fragment.courses;
const template = read(hub, "template.html");
const functions = ["T", "fname", "starterFiles", "starterFolder"].map(name => {
  const line = template.split("\n").find(line => line.startsWith("const " + name + " = "));
  assert.ok(line, "Existing site helper required: " + name);
  return line;
});
const starterZip = template.match(/^function starterZip\([^\n]*\) \{[\s\S]*?^\}/m);
assert.ok(starterZip, "Existing site action starterZip required");
functions.push(starterZip[0]);
const prepPrompt = template.match(/^function prepPrompt\([^\n]*\) \{[\s\S]*?^\}/m);
assert.ok(prepPrompt, "Existing site action prepPrompt required");
functions.push(prepPrompt[0]);
const siteState = {lang: "zh"};
const downloads = [];
const site = vm.runInNewContext(functions.join("\n") + "\n({starterZip, prepPrompt})", {
  CAT: fragment, COURSES: courses, S: siteState,
  saveZip: (name, entries) => { downloads.push({name, entries}); }
}, {timeout: 1000});
const result = [];
for (const course of Object.keys(courses)) {
  for (const lang of ["zh", "en"]) {
    siteState.lang = lang;
    site.starterZip(course, null);
    const prompt = site.prepPrompt(course, 6, lang);
    assert.ok(prompt.includes(courses[course].code) && prompt.includes("6"));
    assert.ok(!prompt.includes("{lang}") && !prompt.includes("{n}"));
    assert.ok(prompt.includes(course === "econ0010" ? "AMET" : "syllabus"));
    const {name, entries} = downloads.pop();
    const names = entries.map(e => e.zipPath);
    assert.equal(new Set(names).size, names.length);
    assert.ok(entries.every(e => fs.statSync(path.join(build, "site", e.file.path)).size === e.file.size));
    const formulaId = courses[course].short + "-formulas";
    assert.ok(fragment.docs[formulaId]);
    result.push({course, lang, name, members: Array.from(entries, e => ({name: e.zipPath, path: e.file.path}))});
  }
}
process.stdout.write(JSON.stringify(result));
