// 🌍 Dec 29 (Fik: "you already told the system the first time, don't ask again"): the chat hears the language from the script itself.
// -> "ti" | "am" | "en" | "so" | "sw", or "" when it is not sure (then the chat asks once).
const GEEZ = {
  ti: /(?:^|[^\u1200-\u137f])(እዩ|እያ|እዮም|እየን|ናይ|ኣብ|ካብ|ናብ|ነቲ|ነታ|እቲ|እታ|ድማ|ከኣ|ግን|ከም|ኩሉ|ነበረ|ነበሩ|ኣሎ|ኣለዋ|ኣለዉ|ዘሎ|ዝነበረ|ምስ|እዚ|ንሱ|ንሳ|ንሳቶም|ኣይኮነን|ሓደ|ክልተ|ብዛዕባ)(?=[^\u1200-\u137f]|$)/g,
  am: /(?:^|[^\u1200-\u137f])(ነው|ናቸው|ነበር|ነበሩ|ውስጥ|ላይ|እና|ግን|አለ|አሉ|ጋር|ወደ|ይህ|ይህን|ያለ|እንደ|ስለ|አንድ|ሁለት|እሱ|እሷ|እነሱ|አይደለም|በጣም|ሁሉም|ሰዎች|ተብሎ|ሆነ|ነገር)(?=[^\u1200-\u137f]|$)/g,
};
const LATIN = {
  en: "the and of is was to are with that this for were he she they his her from it has have you your my in on at",
  so: "waa oo iyo ku ka ayaa uu ay waxay waxaa soo u ah wuxuu markii kale dad badan maanta leh lagu inay in",
  sw: "ya wa na kwa ni katika la za kuwa hii huu alikuwa yake watu siku moja sana kama lakini au cha vya habari leo",
};
export default function findLang(text) {
  const t = String(text || "").slice(0, 6000);
  const letters = t.match(/\p{L}/gu) || [];
  if (letters.length < 12) return "";
  const geez = letters.filter((c) => c >= "\u1200" && c <= "\u137f").length / letters.length;
  const best = (score, least) => {
    const [a, b] = Object.entries(score).sort((x, y) => y[1] - x[1]);
    return a[1] >= least && a[1] >= 1.5 * b[1] ? a[0] : "";
  };
  if (geez > 0.6) {
    const n = (re) => (t.match(re) || []).length;
    // (Tigrinya writes ኣ and ቐ ኸ ዀ; Amharic writes አ)
    return best({ ti: 2 * n(GEEZ.ti) + n(/[ኣቐ-ቝኸ-ዅ]/g), am: 2 * n(GEEZ.am) + n(/[አኧ]/g) }, 2);
  }
  if (geez > 0.2) return "";
  const words = t.toLowerCase().match(/[\p{L}']+/gu) || [];
  const score = Object.fromEntries(Object.entries(LATIN).map(([id, l]) => { const s = new Set(l.split(" ")); return [id, words.filter((w) => s.has(w)).length]; }));
  return best(score, Math.max(1, Math.round(words.length * 0.08)));
}
