// ✂️ Dec 29 (Fik's 76-scene film: "RSF is very slow"): the story was cut at every dot + space, so "ኣር. ኤስ. ኤፍ" ended up in TWO scenes: the voice stopped in the
// middle of the name. A dot between letter names is not the end of a sentence. Same letter names as worker/voice_job.py (ABC_NAMES): change both.
const ABC = "(?:ዳብልዩ|ኤክስ|ኤች|ኤፍ|ኤል|ኤም|ኤን|ኤስ|ኤይ|ኣይ|አይ|ጄይ|ኬይ|ኪው|ኣር|አር|ዋይ|ዜድ|ቢ|ሲ|ዲ|ኢ|ጂ|ጄ|ኬ|ኦ|ፒ|ቲ|ዩ|ቪ|ዚ|ኤ)";
const L = "[\\p{L}\\p{N}]";
const PRE = "(?:[ንብዝካናከየለበስወ]|ናይ|ካብ|ናብ)?"; // to, by, of… in front of the name (not every letter: "እዩ. ኣይኮነን" is two sentences)
const GEEZ = new RegExp(`(?<!${L})${PRE}${ABC}(?:(?:\\s*\\.\\s*${ABC}){2,}(?=${L}{0,3}(?!${L}))|\\s*\\.\\s*${ABC}(?=[ንናምው]?(?!${L})))`, "gu");
const LATIN = /(?<![\p{L}\p{N}])\p{Lu}(?:\.\s?\p{Lu})+(?![\p{L}\p{N}])/gu; // U. N.
const HIDE = "\u0001";
const hide = (t) => [GEEZ, LATIN].reduce((x, re) => x.replace(re, (m) => m.replace(/\./g, HIDE)), String(t || ""));
const show = (t) => t.split(HIDE).join(".");

export const hideNames = hide, showNames = show;
export const cutSentences = (t) => hide(t).split(/(?<=[።?!፧.])\s+/).map(show).filter(Boolean); // the words → sentences
export const matchSentences = (t) => (hide(t).match(/[^.!?።፧]+[.!?።፧]+["”’»]?\s*|[^.!?።፧]+$/g) || []).map((x) => show(x).trim()).filter(Boolean);
export const plainNames = (t) => String(t || "").replace(GEEZ, (m) => m.replace(/\s*\.\s*/g, " ")); // ኣር. ኤስ. ኤፍ → ኣር ኤስ ኤፍ

// a name that starts at the end of one scene and goes on in the next
const TAIL = new RegExp(`(?<!${L})${PRE}${ABC}(?:\\s*\\.\\s*${ABC})*\\s*\\.\\s*$`, "u");
const HEAD = new RegExp(`^\\s*${ABC}(?:\\s*\\.\\s*${ABC})*(?=[ንናምው]?(?!${L}))`, "u");
export const cutAt = (scenes) => scenes.map((s, i) => i).filter((i) => i < scenes.length - 1 && TAIL.test(scenes[i].text || "") && HEAD.test(scenes[i + 1].text || ""));

// the whole sentence goes into ONE scene, and every such name is written without dots; the pictures and the number of scenes stay
export function joinNames(scenes) {
  const out = scenes.map((s) => ({ ...s }));
  cutAt(scenes).forEach((i) => {
    const a = cutSentences(out[i].text), tail = a.pop(), b = cutSentences(out[i + 1].text);
    if (a.length) { out[i].text = a.join(" "); out[i + 1].text = `${tail} ${out[i + 1].text.trim()}`; }
    else if (b.length > 1) { out[i].text = `${tail} ${b[0]}`; out[i + 1].text = b.slice(1).join(" "); } // the scene had only this sentence: its end comes back
    else { const m = tail.match(TAIL); out[i].text = tail.slice(0, m.index).trim(); out[i + 1].text = `${m[0].trim()} ${out[i + 1].text.trim()}`; if (!out[i].text) { out[i].text = tail; out[i + 1].text = b.join(" "); } }
  });
  return out.map((s, i) => {
    const n = { ...s, text: plainNames(s.text), ...(typeof s.headline === "string" ? { headline: plainNames(s.headline) } : {}) };
    return n.text === scenes[i].text && n.headline === scenes[i].headline ? scenes[i] : n;
  });
}
