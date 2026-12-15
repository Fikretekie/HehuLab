// 🧠 Lists every line the kids' website can SAY in one language (letters, numbers, lesson words, sentences, cheers,
// teacher lines), as { "<key the page asks for>": "<text to speak>" }. The GPU then reads each with our AI voice.
// Run: npx sucrase-node scripts/edu_lines.js so sw   → studio-server/data/edu_lines_<lang>.json
const fs = require("fs");
const { LETTERS, NUMBER_WORDS, family, cheer } = require("../components/curriculum");
const { THEMES, themeWords, MATH_LESSONS, mathItems } = require("../components/courses");
const { PHRASES } = require("../components/Voice");

for (const lang of process.argv.slice(2)) {
  const out = {};
  const add = (key, text) => { if (key && text && !(key in out)) out[String(key).trim()] = String(text).trim(); };
  // a Latin letter is read as its sound: vowels alone, consonants with "a" (b → "ba", sh → "sha"), like the
  // teachers in Somali and Swahili schools; Ge'ez letters are already syllables
  const sound = (f) => (/^[a-z]+$/i.test(f) ? (/^[aeiou]$/i.test(f) ? f.toLowerCase() : f.toLowerCase() + "a") : f);
  for (const l of LETTERS[lang] || []) for (const f of family(l)) add(f, sound(f));
  (NUMBER_WORDS[lang] || []).forEach((w, i) => { add(`#${i + 1}`, w); add(w, w); });
  for (const t of Object.keys(THEMES)) for (const [native, , , key] of themeWords(t, lang)) add(key || native, native);
  for (const id of Object.keys(MATH_LESSONS || {})) {
    try { for (const it of mathItems(id, lang) || []) add(it.word, it.say || it.native || it.word); } catch {}
  }
  for (const g of ["girl", "boy"]) add(cheer(lang, g).native, cheer(lang, g).native);
  for (const v of Object.values((PHRASES || {})[lang] || {})) for (const s of typeof v === "string" ? [v] : Object.values(v)) add(s, s);
  fs.writeFileSync(`studio-server/data/edu_lines_${lang}.json`, JSON.stringify(out, null, 0));
  console.log(lang, Object.keys(out).length, "lines");
}
