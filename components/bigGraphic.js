// 📈 Dec 26 (Fik: "the big graphic in the center… ask us on the prompt"): the customer's typed numbers → one moving graphic.
// Nothing is guessed: what cannot be read gives null and the chat asks again.
const WORDS = [[/^(million|mln|m|ሚልዮን|ሚሊዮን|milyan|milioni)$/i, 1e6], [/^(billion|bn|ቢልዮን|ቢሊዮን|bilyan|bilioni)$/i, 1e9], [/^(thousand|k|ሽሕ|ሺሕ|ሺ|kun|elfu)$/i, 1e3]];
const NUM = "\\d+(?:\\.\\d+)?";
const AMOUNT = /(?:^|\s)((?:ዓሰርተታት|ኣማኢት) ኣሽሓት|ዓሰርተታት|ኣማኢት|ኣሽሓት|ሚልዮናት|ቢልዮናት|በ?መቶዎች|በ?ሺዎች|በ?ሚሊዮኖች|(?:tens|hundreds) of thousands|dozens|hundreds|thousands|millions|billions|boqolaal|kumanaan|malaayiin|mamia|maelfu|mamilioni)(?=\s|$)/i;
const tidy = (t) => String(t || "").replace(/(\d)[,٬](?=\d{3}(?!\d))/g, "$1").replace(/\s+/g, " ").trim();
const cut = (t, n) => String(t || "").replace(/^[\s·:,;.\-–—=]+|[\s·:,;\-–—=]+$/g, "").slice(0, n);
function take(rest) { // "5 million people" → [5000000, "people"]
  const m = rest.match(new RegExp(`^\\s*(${NUM})\\s*(.*)$`));
  if (!m) return null;
  const [w, ...more] = m[2].split(" ");
  const k = WORDS.find(([re]) => re.test(w));
  return k ? [Number(m[1]) * k[1], more.join(" ")] : [Number(m[1]), m[2]];
}
export function readBig(type, text) {
  const t = tidy(text);
  if (type === "ring") {
    const f = t.match(/(\d+)\s*\/\s*(\d+)/), p = f ? null : t.match(new RegExp(`(${NUM})\\s*%?`));
    const pc = f && Number(f[2]) > 0 ? Math.round((100 * Number(f[1])) / Number(f[2])) : p ? Number(p[1]) : NaN;
    return pc > 0 && pc <= 100 ? { type, percent: pc, label: cut(t.replace((f || p)[0], " "), 60), say: "", spot: "middle" } : null;
  }
  if (type === "count") {
    const at = t.search(/\d/);
    if (at < 0) { // 🔤 Dec 26: "ኣማኢት በረራታት" → the word itself comes big
      const w = t.match(AMOUNT);
      return w ? { type, from: 0, to: 0, word: w[1], unit: "", label: cut(t.replace(w[1], " ").replace(/\s+/g, " "), 60), say: "", spot: "middle" } : null;
    }
    let a = take(t.slice(at)), from = 0;
    const more = a[1].match(/^(?:→|->|–|-|(?:to|ናብ|ክሳብ)(?=\s))\s*(.*)$/i), b = more && take(more[1]);
    if (b) { from = a[0]; a = b; }
    return a[0] === from ? null : { type, from, to: a[0], unit: "", label: cut(`${t.slice(0, at).replace(b ? /(?:from|ካብ)\s*$/i : /$^/, "")} ${a[1]}`.replace(/\s+/g, " "), 60), say: "", spot: "middle" };
  }
  const points = [], title = [];
  for (let part of t.split(/[,;،፣፤]/)) {
    const name = part.match(/^([^=]*?):\s*(.*=.*)$/); // "refugees: 2023 = 10" → the title comes first
    if (name) { title.push(name[1].trim()); part = name[2]; }
    const m = part.match(/^(.*?)\s*[=:]\s*(.*)$/), v = m && take(m[2]);
    if (v && cut(m[1], 14)) points.push({ x: cut(m[1], 14), y: v[0] }); else if (part.trim()) title.push(part.trim());
  }
  if (type === "bar") return points.length >= 2 && points.length <= 6 && points.some((x) => x.y > 0) ? { type, title: cut(title.join(" "), 60), bars: points.map((x) => ({ label: x.x, value: x.y, unit: "" })), say: "", spot: "middle" } : null;
  return points.length >= 2 && points.length <= 6 && points.some((x) => x.y > 0) ? { type: "line", title: cut(title.join(" "), 60), unit: "", points, say: "", spot: "middle" } : null;
}
// which scenes suit it best: the same number or word first, then free scenes spread over the film
export function bigScenes(g, scenes) {
  const nums = [g.percent, g.to, g.word, ...(g.points || []).map((p) => p.x), ...(g.bars || []).map((b) => b.label)].filter(Boolean).map(String);
  const words = String(g.label || g.title || "").split(" ").filter((w) => w.length >= 3);
  const free = scenes.map((x, i) => ({ i, text: String(x.text || ""), hit: nums.filter((n) => String(x.text || "").includes(n)).length * 2 + words.filter((w) => String(x.text || "").includes(w)).length })).filter((x) => x.text && !scenes[x.i].gfx);
  const best = [...free].sort((a, b) => b.hit - a.hit || a.i - b.i).filter((x) => x.hit).slice(0, 3);
  for (const part of [0.25, 0.5, 0.75]) { const x = free[Math.floor(free.length * part)]; if (best.length < 3 && x && !best.includes(x)) best.push(x); }
  return best.sort((a, b) => a.i - b.i);
}
export const sayIn = (g, text) => [g.word, g.percent, g.to, ...(g.bars || []).map((b) => b.label), ...String(g.label || g.title || "").split(" ").filter((w) => w.length >= 3)].filter(Boolean).map(String).find((w) => String(text || "").includes(w)) || "";
// ❓ Dec 26 (Fik's film: a big "0" for "hundreds of flights"): the story gives no exact number → never on the video like this
export const noNumber = (g, ask = "") => Boolean(g) && (g.type === "count" ? !g.from && !g.to && !g.word : g.type === "ring" ? !g.percent
  : g.type === "line" ? Boolean(ask) && (g.points || []).some((p) => !p.y) : g.type === "bar" ? Boolean(ask) && (g.bars || []).some((b) => !b.value) : false);
// 🔤 an older film or draft with a 0: the amount word of its own scene ("ኣማኢት") takes the place of the 0
export const withWord = (g, text) => {
  const w = g?.type === "count" && !g.from && !g.to && !g.word && String(text || "").match(AMOUNT);
  return w ? { ...g, word: w[1], label: String(g.label || "").replace(w[1], " ").replace(/\s+/g, " ").trim() } : g;
};

// 📈 Dec 31 (Fik typed "250 ተሽከርከርቲ" and was asked for a scene number: "very confusing"): the page finds the scene where the voice SAYS the number, in digits or in words
const ONES = { ti: ["ሓደ", "ክልተ", "ሰለስተ", "ኣርባዕተ", "ሓሙሽተ", "ሽዱሽተ", "ሸውዓተ", "ሸሞንተ", "ትሽዓተ"], am: ["አንድ", "ሁለት", "ሶስት|ሦስት", "አራት", "አምስት", "ስድስት", "ሰባት", "ስምንት", "ዘጠኝ"], so: ["hal|kow", "laba", "saddex", "afar", "shan", "lix", "toddoba", "siddeed", "sagaal"], sw: ["moja", "mbili", "tatu", "nne", "tano", "sita", "saba", "nane", "tisa"], en: ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine"] };
const TENS = { ti: ["ዓሰርተ", "ዕስራ", "ሰላሳ", "ኣርብዓ", "ሓምሳ", "ስሳ|ስድሳ", "ሰብዓ", "ሰማንያ|ሰማንያ", "ተስዓ|ቴስዓ"], am: ["አስር|አሥር", "ሃያ|ሀያ", "ሰላሳ|ሠላሳ", "አርባ", "ሃምሳ|አምሳ|ሀምሳ", "ስልሳ|ስድሳ", "ሰባ", "ሰማንያ", "ዘጠና"], so: ["toban", "labaatan", "soddon", "afartan", "konton", "lixdan", "toddobaatan", "siddeetan", "sagaashan"], sw: ["kumi", "ishirini", "thelathini", "arobaini", "hamsini", "sitini", "sabini", "themanini", "tisini"], en: ["ten", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"] };
const BIGS = { ti: ["ሚእት", "ሽሕ"], am: ["መቶ", "ሺ"], so: ["boqol", "kun"], sw: ["mia", "elfu"], en: ["hundred", "thousand"] }; // (sw says the big word first: "mia mbili hamsini")
const TEENS = { 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen" };
function wordsOfNumber(n, lg) { // 250 → ["ክልተ", "ሚእት", "ሓምሳ"]; null = not a number we write in words
  if (!Number.isInteger(n) || n < 1 || n > 99999) return null;
  const small = (k) => { const out = [], h = Math.floor(k / 100), r = k % 100;
    if (h) out.push(...(h === 1 && lg !== "en" && lg !== "sw" ? [BIGS[lg][0]] : lg === "sw" ? [BIGS.sw[0], ONES.sw[h - 1]] : [ONES[lg][h - 1], BIGS[lg][0]]));
    if (lg === "en" && TEENS[r]) out.push(TEENS[r]); else { const t = Math.floor(r / 10), o = r % 10, two = []; if (t) two.push(TENS[lg][t - 1]); if (o) two.push(ONES[lg][o - 1]); out.push(...(lg === "so" ? two.reverse() : two)); }
    return out; };
  const th = Math.floor(n / 1000), rest = n % 1000;
  return [...(th ? (th === 1 && lg !== "en" && lg !== "sw" ? [BIGS[lg][1]] : lg === "sw" ? [BIGS.sw[1], ...small(th)] : [...small(th), BIGS[lg][1]]) : []), ...(rest ? small(rest) : [])];
}
export function saysNumber(n, text) { // → the words the voice says ("250", "ክልተ ሚእትን ሓምሳን"), or ""
  const t = String(text || ""), d = tidy(t).match(new RegExp(`(?:^|[^\\d.,])(${String(n).replace(".", "\\.")})(?![\\d]|[.,]\\d)`));
  if (d) return t.match(new RegExp(String(n).split("").map((c) => (c === "." ? "\\." : c)).join("[,٬]?")))?.[0] || d[1];
  const w = t.toLowerCase().split(/[\s፡።፣፤፥,.;:!?()"“”-]+/).filter(Boolean);
  for (const lg of Object.keys(ONES)) {
    const want = wordsOfNumber(n, lg);
    if (!want) return "";
    const is = (x, q) => q.split("|").some((y) => (lg === "ti" || lg === "am" ? x === y || (x.startsWith(y) && x.length <= y.length + 2) || (/^[ንብካዝ]/.test(x) && x.slice(1).startsWith(y)) : x === y));
    const all = [...ONES[lg], ...TENS[lg], ...BIGS[lg]], num = (x) => Boolean(x) && all.some((q) => is(x, q));
    for (let i = 0; i < w.length; i++) {
      if (num(w[i - 1])) continue; // ("three hundred fifty" does not say fifty)
      let k = i, ok = true; if (BIGS[lg].includes(want[0]) && is(w[k], ONES[lg][0])) k += 1; for (const q of want) { if (["and", "iyo", "na", "ን"].includes(w[k])) k += 1; if (!w[k] || !is(w[k], q)) { ok = false; break; } k += 1; }
      if (ok && !num(w[k])) return t.match(new RegExp(w.slice(i, k).map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("[^\\p{L}\\p{N}]+"), "iu"))?.[0] || w[i];
    }
  }
  return "";
}
export function numberScenes(g, scenes) { // the scenes whose voice says this graphic's own number or word → [{i, say}]
  const what = g.type === "count" ? (g.word || g.to) : g.type === "ring" ? g.percent : null;
  if (what === null || what === undefined || what === "") return [];
  return scenes.map((x, i) => ({ i, text: String(x.text || ""), say: typeof what === "string" ? (String(x.text || "").includes(what) ? what : "") : saysNumber(what, x.text) })).filter((x) => x.say);
}
export const scenesWithNumbers = (scenes) => scenes.map((x, i) => ({ i, text: String(x.text || "") })).filter((x) => /\d/.test(x.text));
