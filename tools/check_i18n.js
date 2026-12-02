const fs = require("fs");

function getKeys(file) {
  const txt = fs.readFileSync(file, "utf8")
    .replace(/--.*/g, "")
    .replace(/"(?:[^"\\]|\\.)*"/g, '""')
    .replace(/'(?:[^'\\]|\\.)*'/g, "''");
  const keys = new Set();
  for (const m of txt.matchAll(/\b([a-zA-Z0-9_]+)\s*=/g)) {
    const k = m[1];
    if (k !== "M" && k !== "local" && k !== "return") keys.add(k);
  }
  return keys;
}

const en = getKeys("data/lang/en.lua");
for (const lang of ["ru", "pt", "tr"]) {
  const k = getKeys(`data/lang/${lang}.lua`);
  const miss = [...en].filter((x) => !k.has(x));
  const extra = [...k].filter((x) => !en.has(x));
  console.log(`${lang}: ${k.size} keys | missing: [${miss.join(", ")}] | extra: [${extra.join(", ")}]`);
  if (miss.length || extra.length) process.exit(1);
}
console.log(`i18n 100% parity verified: ${en.size} keys across EN/RU/PT/TR.`);
