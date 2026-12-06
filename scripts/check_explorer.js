#!/usr/bin/env node
// Runs the judge explorer script against data.json with a tiny DOM stand-in. Used by docs.yml.
// Usage: node scripts/check_explorer.js [index.html] [data.json]
// With no arguments it checks the page and data committed under docs/explorer/.
const fs = require("fs");
const path = require("path");
const here = path.join(__dirname, "..", "docs", "explorer");
const [html = path.join(here, "index.html"), dataPath = path.join(here, "data.json")] = process.argv.slice(2);
const src = fs.readFileSync(html, "utf8").split("<script>")[1].split("</script>")[0];
function mk(tag) {
  const n = { tag, children: [], className: "", value: "", checked: false, listeners: {},
    _text: "", colSpan: 1,
    appendChild(c) { this.children.push(c); return c; },
    addEventListener(t, f) { this.listeners[t] = f; },
    get textContent() { return this._text + this.children.map(c => c.textContent).join("|"); },
    set textContent(v) { this._text = String(v); this.children = []; } };
  return n;
}
const ids = {};
["list", "stats", "chars", "source", "judge", "cat", "only"].forEach(i => ids[i] = mk("x"));
ids.only.checked = true;
global.document = { createElement: mk, getElementById: i => ids[i] };
const data = JSON.parse(fs.readFileSync(dataPath, "utf8"));
global.fetch = () => Promise.resolve({ ok: true, json: () => Promise.resolve(data) });
eval(src);
setTimeout(() => {
  const out = [];
  for (let j = 0; j < data.judges.length; j++) {
    ids.judge.value = String(j); ids.judge.listeners.change();
    out.push(data.judges[j].name + " :: " + ids.stats.textContent);
    const table = ids.list.children[0];
    out.push("  rows shown: " + (table.children.length - 1));
  }
  ids.only.listeners.change({ target: { checked: false } });
  out.push("all rows: " + (ids.list.children[0].children.length - 1));
  ids.cat.value = "writing"; ids.cat.listeners.change();
  out.push("writing rows: " + (ids.list.children[0].children.length - 1) + " :: " + ids.stats.textContent);
  console.log(out.join("\n"));
  if (/object Object|NaN|undefined/.test(out.join(" "))) { console.error("BAD"); process.exit(1); }
}, 50);
