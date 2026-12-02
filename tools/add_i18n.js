// Add or update i18n keys in all data/lang/*.lua files.
// Usage: node tools/add_i18n.js <key> "<en>" "<ru>" "<pt>" "<tr>"
const fs = require("fs");
const path = require("path");

const [key, en, ru, pt, tr] = process.argv.slice(2);
if (!key || [en, ru, pt, tr].some((v) => v === undefined)) {
  console.error('Usage: node tools/add_i18n.js <key> "<en>" "<ru>" "<pt>" "<tr>"');
  process.exit(2);
}
const values = { en, ru, pt, tr };
for (const [lang, val] of Object.entries(values)) {
  const file = path.join(__dirname, "..", "data", "lang", `${lang}.lua`);
  let src = fs.readFileSync(file, "utf8");
  const line = `    ${key} = ${JSON.stringify(val)},`;
  const re = new RegExp(`^\\s*${key}\\s*=.*$`, "m");
  if (re.test(src)) src = src.replace(re, line);
  else src = src.replace(/\n}\s*\nreturn M/, `\n${line}\n}\nreturn M`);
  fs.writeFileSync(file, src, "utf8");
}
console.log(`i18n key "${key}" written to en/ru/pt/tr`);
