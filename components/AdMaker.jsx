"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { cutSentences, hideNames, showNames } from "./sentences";
import { MarkPicker, MovingPage, PlacesPicker } from "./MapSteps";
import VoicePlay from "./VoicePlay";
import { AD_COST, CARD_STATEMENT, adFaces, adPartSeconds, adQuote, adShots, cardFee, createJob, creditPart, getAd, money, pictureLinks, profitOf, signed, signedIn, startAd, uploadPicture } from "./studioApi";

// 📣 Dec 27 (Fik: "professional ads that we see always in YouTube… the avatar on one side, the other side talks about numbers"):
// the ONE place where a professional ad is made, inside Create (kind = ad). Easy = one question at a time, Editor = everything open.
// The moving preview is /ad/film.html, the same page the video machine films: free, before paying. The older picture ad stays (onOld).
const SAVE = "hehu-ad-maker";
const LENGTHS = [[6, "6 seconds", "YouTube bumper"], [15, "15 seconds", "most used"], [30, "30 seconds", "tells a bit more"], [60, "1 minute", "the whole story"]];
const TYPES = { hook: "👋 Big opening words", count: "🔢 Counting number", list: "🧾 List with numbers", steps: "🥇 Steps 1, 2, 3 (gold, silver)", map: "🗺️ Moving map", checks: "✅ Short benefits", photo: "📷 Your photo", screen: "📱 Your app screen", price: "🏷️ Price", bars: "📊 Bars", ring: "⭕ Circle (percent)",
  line: "📈 Growing graph", quote: "💬 Customer review", close: "🏁 Ending" };
const HAS = { big: ["count", "price", "ring", "hook"], label: ["steps", "count", "price", "ring", "photo", "screen", "list", "checks", "bars", "line", "close", "hook"], old: ["price"], rows: ["steps", "count", "list", "checks", "bars", "line"], pic: ["photo", "screen", "list", "count", "checks", "hook", "price"], who: ["quote"], button: ["close"] };
const MOTIFS = [["", "✨ Moving light"], ["truck", "🚛 Truck on the road"], ["shop", "🏪 Shop at night"], ["cup", "☕ Hot cup"]];
const EMPTY = { sell: "", link: "", name: "", form: { about: "", offer: "", numbers: "", contact: "", review: "", reviewer: "", script: "" }, review_ok: false, pics: [], avatar: null, when: "ends", side: "right", length: 15, parts: [], motif: "", color: "",
  music: "upbeat", caps: true, quality: "hd", voice: "", speed: 1, noLogo: false, asked: {},
  tell: "", maybe: "", langId: "", faceFull: null, adLogo: null, exact: "", wordsLang: "", factsDone: "", touched: false }; // tell = the one box · maybe = words that look like a script · faceFull null = by itself · adLogo = only for this ad · exact = the script these parts say word for word · wordsLang = the language they are in · factsDone = the facts they were made from · touched = screen words changed by hand
const r4k = (n) => Math.round(n * 100) / 100;
const clean = (p) => ({ type: "hook", say: "", title: "", big: "", label: "", old: "", rows: [], pic: null, frame: "phone", who: "", button: "", places: [], distance: null, unit: "km", mark: "number", metal: "gold", face: false, take: 0, ...p });

const LINK = /(?:https?:\/\/\S+)|(?:www\.\S+)|(?:[a-z0-9-]+\.)+(?:com|org|net|io|app|co|shop|store|ai|us|uk|ca|de|se|no|nl|it|fr|info|biz|me|tv|et|er|ke|eu|au|online|site)\b(?:\/\S*)?/i;
const letters = (t) => String(t || "").replace(/\s/g, "").length;
const sentences = (t) => String(t || "").split(/\n+/).flatMap(cutSentences).filter((x) => letters(x) > 5).length;
// 🖥️ Dec 27 (Fik: "it should only display my input, in real time"): the same cuts as the server (ad_lines, ad_short, ad_clauses), so the preview follows every letter
export function adLines(text) {
  const rows = String(text || "").split(/\n+/).map((x) => x.trim()).filter(Boolean);
  let out = [];
  for (const r of rows) out.push(...(rows.length === 1 || letters(r) > 95 ? cutSentences(r).map((x) => x.trim()).filter(Boolean) : [r]));
  out = out.map((x) => x.replace(/\s+/g, " ").replace(/\*/g, "")).flatMap((x) => { const a = []; let c = ""; for (const w of x.split(" ")) { if (c && c.length + w.length + 1 > 380) { a.push(c); c = w; } else c = c ? `${c} ${w}` : w; } return c ? [...a, c.slice(0, 500)] : a; });
  while (out.length > 1 && (out.length > 12 || Math.min(...out.map(letters)) < 9)) {
    let best = 0, key = null;
    for (let i = 0; i < out.length - 1; i++) { const a = letters(out[i]), b = letters(out[i + 1]), k = (Math.min(a, b) >= 9 ? 1e6 : 0) + a + b; if (key === null || k < key) { key = k; best = i; } }
    out.splice(best, 2, `${out[best]} ${out[best + 1]}`);
  }
  return out;
}
const shortOf = (line) => { let o = ""; for (const w of hideNames(line).split(/(?<=[.!?።፧፡,:])\s+/)[0].replace(/[.!?።፧]+$/, "").split(/\s+/).slice(0, 6)) { if (o.length + w.length > 60) break; o += (o ? " " : "") + w; } return showNames(o.replace(/[፡,:]+$/, "")); };
const clausesOf = (line) => { const g = hideNames(line).split(/[፡፣፤,;:።.!?፧]+(?:\s+|$)/).map((x) => showNames(x).trim()).filter(Boolean); return g.length >= 2 && g.length <= 4 && g.every((x) => x.length <= 44) ? g : []; };
// new words → the parts, at once: a line that did not change keeps its picture; a changed line shows its own words (live = our AI has not made its picture yet)
export function relines(old, text, contact = "") {
  const lines = adLines(text), talk = old.filter((p) => p.say), left = [...talk];
  const same = lines.map((x) => { const i = left.findIndex((p) => p.say === x); return i < 0 ? null : left.splice(i, 1)[0]; });
  const out = lines.map((x, i) => {
    const last = i === lines.length - 1, was = same[i];
    if (was && (was.type === "close") === last) return was;
    const at = talk[i] && left.includes(talk[i]) ? talk[i] : null, pic = at && ["photo", "screen"].includes(at.type) && !last && i ? { type: at.type, pic: at.pic, frame: at.frame } : null;
    const ticks = i && !last && !pic ? clausesOf(x) : [];
    return clean({ type: last && lines.length > 1 ? "close" : ticks.length ? "checks" : "hook", say: x, title: ticks.length ? "" : shortOf(x), rows: ticks.map((name) => ({ name, value: "" })), ...pic, ...(last ? { button: contact.split(/[\n;]/)[0].slice(0, 44) } : {}), face: Boolean(at?.face), live: true });
  });
  let n = 0;
  for (const p of old) { if (p.say) n++; else if (out.length) out.splice(Math.min(n + out.filter((x) => !x.say).length, Math.max(1, out.length - 1)), 0, p); } // (a picture without voice stays)
  return out.slice(0, 14);
}
const joined = (parts) => parts.map((p) => p.say).filter(Boolean).join("\n");
const factsOf = (a) => JSON.stringify([a.name, a.sell, ...["about", "offer", "numbers", "contact", "review", "reviewer"].map((k) => a.form[k] || "")]);
const foreign = (t, L) => (["ti", "am"].includes(L) ? (String(t || "").match(/[A-Za-z]{2,}[\w.]*/) || [])[0] : ""); // a word in Latin letters: a Tigrinya or Amharic voice may read it wrong

// who talks when: ends = he opens and closes the ad (full = on the whole screen: only the first and the last part; beside the numbers: the first 5 seconds) · whole = always · custom = the ticks on the parts
export function withFaces(parts, when, speed, full = false) {
  if (when === "custom") return parts;
  let sum = 0;
  return parts.map((p, i) => {
    const face = when === "whole" || i === parts.length - 1 || i === 0 || (!full && sum < 5 && i < 2);
    sum += adPartSeconds(p, speed);
    return { ...p, face };
  });
}

const Box = ({ title, help, children, id, now }) => (
  <section id={id} data-ask-now={now ? "1" : undefined} className="rounded-2xl border-2 border-line p-4">
    <h2 className="text-xl font-extrabold">{title}</h2>
    {help && <p className="mt-1 text-base text-muted">{help}</p>}
    <div className="mt-3">{children}</div>
  </section>
);
// Easy: closed until he wants it. Editor: always open.
const Fold = ({ easy, title, help, plain, children }) => (easy
  ? <details className={plain ? "mt-3" : "rounded-2xl border-2 border-line p-4"}><summary className="cursor-pointer text-lg font-extrabold">{title}</summary>{help && <p className="mt-1 text-base text-muted">{help}</p>}<div className="mt-3">{children}</div></details>
  : plain ? children : <Box title={title} help={help}>{children}</Box>);
const Field = ({ label, help, value, onChange, onBlur, rows = 1, max, placeholder }) => (
  <label className="block"><span className="font-bold">{label}</span>{help && <span className="text-sm text-muted"> · {help}</span>}
    {rows > 1 ? <textarea className="input mt-1 w-full" rows={rows} maxLength={max} value={value} placeholder={placeholder} data-words={onBlur ? "1" : undefined} onBlur={onBlur} onChange={(e) => onChange(e.target.value)} />
      : <input className="input mt-1 w-full" maxLength={max} value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />}</label>
);

export default function AdMaker({ easy, modeSwitch, account, owner, discountPct, voices, refreshVoices, lang, setLang, langs, logoUrl, logoKey, brandName, onLogo, gate, onOld, onKind, edit, startText, startAbout = "", want4k }) {
  const first = useMemo(() => {
    if (edit) {
      const a = edit.job.pro_ad;
      return { ...EMPTY, ...a, faceFull: a.face_full === true, exact: a.form?.script?.trim() || "", wordsLang: edit.job.lang, avatar: a.avatar?.id || null, form: { ...EMPTY.form, ...a.form }, motif: a.motif || "", color: a.color || "", caps: edit.job.subtitles !== false, quality: want4k ? "4k" : edit.job.quality, voice: edit.job.voice, speed: edit.job.speed || 1,
        noLogo: !edit.job.logo, asked: { sell: 1, lang: 1, know: 1, words: 1, facts: 1, logo: 1, pics: 1, avatar: 1, voice: 1, length: 1 }, parts: a.parts.map(clean),
        pics: a.parts.filter((p) => p.pic).map((p) => ({ key: p.pic, url: edit.job.links?.[p.pic], label: p.title || "", screen: p.type === "screen" })) };
    }
    try {
      const s = JSON.parse(localStorage.getItem(SAVE) || "null");
      if (s && s.parts && startAbout.trim() && (s.tell || "").trim() !== startAbout.trim() && (s.parts.length || s.tell)) { // 🍰 Dec 31: new words from the Easy screen = a new ad; the earlier one is kept, one tap brings it back
        localStorage.setItem(`${SAVE}-old`, JSON.stringify(s));
      } else if (s && s.parts) { // (an ad begun before Dec 27 evening: its language was not kept, its answers all stay)
        const asked = { ...(s.asked || {}) };
        if (asked.know || asked.voice) { asked.words = 1; if (asked.voice) asked.lang = 1; }
        return { ...EMPTY, ...s, tell: s.tell || s.link || "", langId: s.langId || (/[\u1200-\u137f]/.test(s.parts.map((p) => p.say).join("")) ? "ti" : ""), form: { ...EMPTY.form, ...s.form }, asked,
          ...(s.parts.length && s.form?.script?.trim() && s.exact !== s.form.script.trim() ? { parts: relines(s.exact ? s.parts : s.parts.map((p) => ({ ...p, say: p.say ? `${p.say} ` : "" })), s.form.script, s.form.contact) } : {}) }; // (an ad that still said older words than the script: his own words at once)
      }
    } catch (e) { /* a new one */ }
    return { ...EMPTY, name: brandName || "", form: { ...EMPTY.form, script: "", about: "" }, tell: startText || startAbout };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [ad, setAd] = useState(first);
  const [faces, setFaces] = useState(null);
  const [oldAd, setOldAd] = useState(false);
  useEffect(() => { try { setOldAd(Boolean(localStorage.getItem(`${SAVE}-old`))); } catch (e) { /* fine */ } }, []);
  const [busy, setBusy] = useState(""); // site | write | make | upload
  const [err, setErr] = useState("");
  const [shape, setShape] = useState("tall");
  const [at, setAt] = useState(null); // the preview stands still on this part
  const [all, setAll] = useState(!easy); // Easy: "all the details" of the parts
  const [pct, setPct] = useState(0);
  const [open, setOpen] = useState(null);
  const [factsOpen, setFactsOpen] = useState(false); // Easy: a short summary first, the boxes on ✏️
  const [typing, setTyping] = useState(null); // the words while the customer writes them
  const [seeAnswers, setSeeAnswers] = useState(false); // Easy: the answered questions are one line
  const now = useRef(ad), working = useRef(false); now.current = ad;
  const theLogo = ad.adLogo ? ad.adLogo.url : logoUrl;
  const [autoColor, setAutoColor] = useState(""); // the logo's own color (the video machine reads it again when the browser may not)
  useEffect(() => { let on = true; setAutoColor(""); if (theLogo) logoColor(theLogo).then((c) => on && setAutoColor(c)); return () => { on = false; }; }, [theLogo]);
  const set = (x) => setAd((a) => ({ ...a, ...(typeof x === "function" ? x(a) : x) }));
  const setForm = (x) => set((a) => ({ form: { ...a.form, ...x }, ...("contact" in x ? { parts: a.parts.map((p) => (p.type === "close" && p.button === a.form.contact.split(/[\n;]/)[0].slice(0, 44) ? { ...p, button: x.contact.split(/[\n;]/)[0].slice(0, 44) } : p)) } : {}) }));
  // 🗣️ one place for the words: what is typed is in the ad at once; when he is done, our AI makes the pictures of the new lines
  const typeWords = (v, el) => {
    setTyping(v);
    set((a) => ({ form: { ...a.form, script: v }, ...(a.parts.length && v.trim() ? { parts: relines(a.parts, v, a.form.contact) } : {}) }));
    if (el) showLine(v, el.selectionStart);
  };
  const showLine = (v, pos) => { if (!now.current.parts.length) return; const n = Math.max(0, adLines(v.slice(0, pos)).length - 1), i = relines(now.current.parts, v).findIndex(((k) => (p) => p.say && k++ === n)(0)); setAt(i < 0 ? null : i); };
  const endWords = () => { setTyping(null); setAt(null); const a = now.current; if (working.current) return; if (a.parts.length && a.form.script.trim() && (a.parts.some((p) => p.live) || a.exact !== a.form.script.trim())) write(); };
  // 🐞 Dec 27 (Fik was stuck: "This is right" did nothing after ✏️ Change): the answer also closes its box, and the open question comes into view
  const done = (k) => {
    set((a) => ({ asked: { ...a.asked, [k]: 1 } })); setOpen(null);
    setTimeout(() => { if (alive.current) document.querySelector("[data-ask-now]")?.scrollIntoView({ behavior: "smooth", block: "center" }); }, 80);
  };
  // ✅ Dec 28 (Fik: "after finishing the word it didn't say anything… go automatically to the making the video screen"): the pictures are ready →
  // it says so and goes to the preview and "Make my ad". It never presses Make by itself, and never moves while you write.
  const [adReady, setAdReady] = useState(0);
  useEffect(() => {
    if (!adReady) return undefined;
    const old = document.title, hidden = document.hidden;
    if (hidden) {
      document.title = "✅ Your ad is ready — HehuLab";
      try {
        const ac = new (window.AudioContext || window.webkitAudioContext)();
        [660, 880].forEach((f, k) => { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f; g.gain.value = 0.06; o.connect(g); g.connect(ac.destination); o.start(ac.currentTime + k * 0.18); o.stop(ac.currentTime + k * 0.18 + 0.15); });
      } catch (e) { /* no sound: fine */ }
    }
    const writing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName);
    const go = setTimeout(() => { const box = document.getElementById("ad-make"); if (box && !writing) box.scrollIntoView({ behavior: "smooth", block: box.getBoundingClientRect().height > window.innerHeight * 0.8 ? "start" : "end" }); }, 350);
    const back = () => { if (!document.hidden) document.title = old; };
    document.addEventListener("visibilitychange", back);
    return () => { clearTimeout(go); document.removeEventListener("visibilitychange", back); document.title = old; };
  }, [adReady]);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  useEffect(() => { setAll(!easy); }, [easy]);

  // 💾 words and choices stay in this browser (nothing is ever drawn or paid by itself)
  useEffect(() => {
    if (edit) return undefined;
    try { localStorage.setItem(SAVE, JSON.stringify({ ...ad, adLogo: ad.adLogo ? { key: ad.adLogo.key } : null, pics: ad.pics.filter((p) => p.key).map(({ url, ...p }) => p) })); } catch (e) { /* fine */ }
    return undefined;
  }, [ad, edit]);
  useEffect(() => { // fresh links for the pictures of a saved ad
    const keys = [...ad.pics.filter((p) => p.key && !p.url).map((p) => p.key), ...(ad.adLogo?.key && !ad.adLogo.url ? [ad.adLogo.key] : [])];
    if (!keys.length || !signedIn()) return;
    pictureLinks(keys).then((r) => set((a) => ({ adLogo: a.adLogo ? { ...a.adLogo, url: a.adLogo.url || r.links?.[a.adLogo.key] } : null, pics: a.pics.map((p) => ({ ...p, url: p.url || r.links?.[p.key] })) }))).catch(() => {});
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const loadFaces = () => (signedIn() ? adFaces().then((r) => { setFaces(r.faces); Object.assign(AD_COST, { film_min: r.film_min, face_start: r.face_start, face_second: r.face_second }); }).catch(() => setFaces([])) : setFaces([]));
  useEffect(() => { loadFaces(); }, [account]); // eslint-disable-line react-hooks/exhaustive-deps

  const L = edit ? lang : ad.langId || lang;
  const langName = langs.find((x) => x.id === L)?.name || L;
  const pickLang = (id) => { setLang(id); set({ langId: id }); if (ad.parts.length && id !== (ad.wordsLang || L)) write({ to: id }); };
  useEffect(() => { // an ad from before this change: its facts are the ones it was made from; new words that wait get their pictures
    set((a) => (a.parts.length ? { factsDone: a.factsDone || factsOf(a), wordsLang: a.wordsLang || L } : {}));
    if (!edit && signedIn() && ad.parts.some((p) => p.live)) write();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const full = ad.faceFull ?? ad.when === "ends";
  const script = ad.form.script.trim();
  const canSpeak = voices.filter((v) => (!v.langs || v.langs.includes(L)) && (!v.retired || v.id === ad.voice) && (v.public !== false || v.id === ad.voice));
  const face = (faces || []).find((f) => f.id === ad.avatar);
  const voice = canSpeak.find((v) => v.id === ad.voice) || canSpeak.find((v) => (face ? v.sex === (face.sex === "w" ? "f" : "m") : true)) || canSpeak[0];
  const voiceId = voice?.id || ad.voice;
  const pickFace = (f) => { // a woman gets a woman's voice, a man a man's
    const sex = f ? (f.sex === "w" ? "f" : "m") : null;
    const now = canSpeak.find((v) => v.id === voiceId);
    set({ avatar: f?.id || null, ...(sex && now?.sex && now.sex !== sex ? { voice: canSpeak.find((v) => v.sex === sex)?.id || voiceId } : {}) });
  };
  const parts = useMemo(() => (ad.avatar ? withFaces(ad.parts, ad.when, ad.speed, full) : ad.parts.map((p) => ({ ...p, face: false }))), [ad.parts, ad.when, ad.speed, ad.avatar, full]);
  const priced = (x) => ({ parts, avatar: ad.avatar, voice: voiceId, speed: ad.speed, lang: L, quality: ad.quality, ...x });
  const had = useMemo(() => (edit ? adShots({ parts: edit.job.pro_ad.parts, avatar: edit.job.pro_ad.avatar?.id, voice: edit.job.voice, speed: edit.job.speed || 1, lang: edit.job.lang }).map((s) => s.sign) : null), [edit]);
  const promo = account?.promo || null;
  const q = adQuote(priced({}), owner ? 0 : discountPct, owner ? null : promo, had);
  const fourK = Math.max(0, r4k(adQuote(priced({ quality: "4k" }), 0, null, had).listPrice - adQuote(priced({ quality: "hd" }), 0, null, had).listPrice));
  const credit = owner || !account ? 0 : creditPart(q.price, (account.credit_usd || 0) + (account.credit_waiting_usd || 0));
  const toPay = Math.round((q.price - credit) * 100) / 100;
  const guess = (when) => { // what the presenter adds, before the ad is written: a usual ad of this length
    const real = ad.parts.length > 0, list = real ? ad.parts : Array.from({ length: { 6: 2, 15: 5, 30: 7, 60: 12 }[ad.length] }, (_, i, a) => clean({ type: i ? "count" : "hook", say: "x".repeat(Math.round((ad.length * 9) / ({ 6: 2, 15: 5, 30: 7, 60: 12 }[ad.length]))) }));
    return adQuote(priced({ parts: withFaces(list, when, ad.speed, ad.faceFull ?? when === "ends"), avatar: "x" }), 0, null, had);
  };
  const urls = Object.fromEntries(ad.pics.filter((p) => p.key && p.url).map((p) => [p.key, p.url]));
  const spec = useMemo(() => {
    let t = 0;
    const list = parts.map((p) => { const d = adPartSeconds(p, ad.speed), o = { ...p, from: t, to: t + d, voice: p.say ? d - 0.55 - (p.type === "close" ? 0.8 : 0) : 0, v0: 0.15 }; t += d; return o; });
    return { name: ad.name || "Your business", color: ad.color || (!ad.noLogo && autoColor) || "#E5383B", side: ad.side, full, motif: ad.motif || null, lang: L, caps: ad.caps, pill: "AI presenter", logo: ad.noLogo ? null : theLogo || null, pics: urls, parts: list, face: ad.avatar ? face?.url || null : null };
  }, [parts, ad.name, ad.color, ad.side, ad.motif, ad.caps, ad.noLogo, theLogo, full, L, autoColor, face?.url, ad.avatar, ad.speed, JSON.stringify(Object.keys(urls))]); // eslint-disable-line react-hooks/exhaustive-deps

  function needAccount(why) { if (signedIn()) return false; gate(why); return true; }
  async function ask(what, body, take) { // the AI works in the background; a short lost connection does not matter
    setErr(""); setBusy(what); setPct(3);
    try {
      const { id } = await startAd(body);
      const began = Date.now();
      let missed = 0;
      while (alive.current) {
        await new Promise((z) => setTimeout(z, 1800));
        setPct(Math.min(95, Math.round(((Date.now() - began) / (what === "site" ? 25000 : 45000)) * 90)));
        let r;
        try { r = await getAd(id); missed = 0; } catch (e) { if (++missed > 6) throw new Error("The connection was lost. Please try again."); continue; }
        if (r.status === "failed") throw new Error(r.error);
        if (r.status === "done") { take(r); break; }
        if (Date.now() - began > 240000) throw new Error("This takes too long today. Please try again.");
      }
    } catch (e) { setErr(e.message); }
    setBusy("");
  }
  // 🍰 Dec 27 (Fik: "make it a piece of cake"): ONE box takes a website link, a script or a few words in any language; our AI fills the form
  const readLink = () => { if (needAccount("draw")) return; const t = ad.tell.trim(), link = (t.match(LINK) || [])[0] || "", rest = t.replace(link, "").trim();
    if (!link && letters(rest) < 10) return setErr("Paste your website link, or tell us in a sentence what you sell.");
    return ask("site", { do: "site", link, tell: rest, lang: L }, (r) => { const maybe = letters(rest) > 60 && sentences(rest) > 1 ? rest : "";
      set((a) => ({ link, maybe, name: r.form.name || a.name, sell: a.sell || r.sell, asked: { ...a.asked, words: maybe ? 0 : 1 }, form: { ...a.form, contact: a.form.contact || link, ...Object.fromEntries(Object.entries(r.form).filter(([k, v]) => k !== "name" && v)) } })); done("know"); }); };
  async function ownLogo(f) { // only this ad: the logo of the account (news, other videos) stays as it is
    if (needAccount("upload")) return;
    setErr(""); setBusy("upload");
    try { const small = await smaller(f), key = await uploadPicture(small); set({ adLogo: { key, url: await readAs(small) }, noLogo: false }); if (!logoUrl) onLogo(f); done("logo"); } catch (e) { setErr(`“${f.name}” could not be uploaded: ${e.message}`); }
    setBusy("");
  }
  // fresh = the facts changed: every picture is made again; else a line that stayed the same keeps what it has
  const write = async ({ to, fresh } = {}) => {
    if (needAccount("draw")) return undefined;
    const a = now.current, words = a.form.script.trim(), lang2 = to || L, from = a.wordsLang && a.wordsLang !== lang2 ? a.wordsLang : undefined, facts = factsOf(a);
    if (!a.name.trim()) return setErr("Write the name of your business first.");
    if (!a.form.about.trim() && !words) return setErr("Tell us in a sentence what you sell first.");
    const had = a.parts.length > 0;
    let again = false;
    working.current = true;
    await ask("write", { do: "write", lang: lang2, from, name: a.name, sell: a.sell || "shop", length: a.length, form: a.form, review_ok: a.review_ok, pics: a.pics.filter((p) => p.key).map(({ key, label, screen }) => ({ key, label, screen })) },
      (r) => {
        if (now.current.form.script.trim() !== words) { again = !document.activeElement?.dataset?.words; return; } // (he wrote on: these pictures are for older words)
        set((x) => {
          const ready = x.parts.filter((p) => p.say && !p.live), mine = words && had && !fresh && !from;
          const keep = r.parts.map((n) => { const i = mine && n.say ? ready.findIndex((p) => p.say === n.say) : -1; return i < 0 ? null : ready.splice(i, 1)[0]; });
          const kept = keep.map((p) => p?.pic).filter(Boolean), faces = x.parts.filter((p) => p.say).map((p) => p.face), custom = x.when === "custom" && had && words && !from;
          let k = -1;
          const parts = r.parts.map((n, i) => {
            if (n.say) k++;
            const face = custom ? Boolean(faces[k]) : false;
            if (keep[i] && !(n.pic && !kept.includes(n.pic))) return { ...keep[i], sounds: n.sounds, face };
            return clean({ ...n, face, ...(n.pic && kept.includes(n.pic) ? { pic: null, type: ["photo", "screen"].includes(n.type) ? "hook" : n.type } : {}) });
          }).filter((p) => p.say || p.title || p.pic || p.rows.length);
          const script = words ? joined(parts) : "";
          return { parts, motif: x.motif || r.motif || "", form: { ...x.form, script }, exact: script, wordsLang: lang2, factsDone: facts, touched: fresh || from || !words ? false : x.touched, when: x.when === "custom" && !custom ? "ends" : x.when, asked: { ...x.asked, length: 1 } };
        });
        setAdReady((n) => n + 1);
      });
    working.current = false;
    return again && alive.current ? write({ to }) : undefined;
  };
  // ✅ "This is right": the ad follows by itself
  const factsRight = () => {
    if (!ad.name.trim() || !(ad.form.about.trim() || script)) return setErr("Write the name of your business and what you sell first.");
    setErr(""); setFactsOpen(false); setTyping(null); setAt(null); done("facts");
    if (!ad.parts.length) return undefined;
    setSeeAnswers(false);
    setTimeout(() => document.getElementById("ad-preview")?.scrollIntoView({ behavior: "smooth", block: "start" }), 200);
    const fresh = Boolean(ad.factsDone) && ad.factsDone !== factsOf(ad);
    if (busy) return undefined;
    if (fresh && ad.touched && !window.confirm("Make the ad again with your new facts? The words on the screen that you changed by hand are replaced.")) return set((a) => ({ factsDone: factsOf(a) }));
    if (fresh || (script && (ad.exact !== script || ad.parts.some((p) => p.live)))) write({ fresh });
    return undefined;
  };
  async function addPics(files) {
    if (needAccount("upload")) return;
    setErr(""); setBusy("upload");
    for (const f of Array.from(files).slice(0, 8 - ad.pics.length)) {
      if (!/^image\//.test(f.type)) { setErr(`“${f.name}” is not a picture. Please use a JPG, PNG or a screenshot.`); continue; }
      try {
        const small = await smaller(f);
        const key = await uploadPicture(small), url = URL.createObjectURL(small);
        set((a) => ({ pics: [...a.pics, { key, url, label: "", screen: a.sell === "app" }] }));
      } catch (e) { setErr(`“${f.name}” could not be uploaded: ${e.message}`); }
    }
    setBusy("");
  }
  const setPart = (i, x) => set((a) => {
    const parts = a.parts.map((p, k) => (k === i ? { ...p, ...x, ...("say" in x ? { sounds: undefined } : "face" in x || "take" in x ? {} : { live: false }) } : p));
    return "say" in x ? { parts, ...(a.form.script.trim() ? { form: { ...a.form, script: joined(parts) }, exact: joined(parts) } : {}) } : { parts, touched: a.touched || !("face" in x || "take" in x) };
  });
  const move = (i, d) => set((a) => { const p = [...a.parts]; const [x] = p.splice(i, 1); p.splice(i + d, 0, x); return { parts: p }; });
  async function make() {
    if (needAccount("make")) return;
    if (easy && !edit && !ad.asked.logo) { setErr("One short question first: is this the right logo?"); done("sell"); return; }
    const empty = parts.findIndex((p) => ["photo", "screen"].includes(p.type) && !p.pic);
    if (empty >= 0) return setErr(`Part ${empty + 1} has no picture yet. Add one, or remove the part.`);
    const noPlace = parts.findIndex((p) => p.type === "map" && !(p.places || []).length);
    if (noPlace >= 0) return setErr(`The map in part ${noPlace + 1} has no place yet. Add one, or remove the part.`);
    if (ad.parts.some((p) => p.type === "quote") && !ad.review_ok) return setErr("Please tick that the review is real and that you may use it.");
    if (ad.avatar && !parts.some((p) => p.face && p.say.trim())) return setErr("Your presenter has nothing to say yet. Pick when the presenter talks.");
    if (ad.wordsLang && ad.wordsLang !== L) return setErr(`The words of your ad are not in ${langName} yet. Press “Try again” first.`);
    setErr(""); setBusy("make");
    try {
      // 🔤 in the background: a Tigrinya or Amharic voice gets every English word as it sounds; people still see your letters
      const need = parts.map((p, i) => i).filter((i) => foreign(parts[i].say, L) && !parts[i].sounds);
      if (need.length) {
        const { id } = await startAd({ do: "sounds", lang: L, lines: need.map((i) => parts[i].say) });
        for (let n = 0; n < 60; n++) {
          await new Promise((z) => setTimeout(z, 1500));
          const r = await getAd(id).catch(() => ({}));
          if (r.status === "failed") throw new Error(r.error);
          if (r.status === "done") { need.forEach((i, k) => { parts[i] = { ...parts[i], sounds: r.sounds[k] || undefined }; }); break; }
          if (n === 59) throw new Error("This takes too long today. Please try again.");
        }
      }
      const logo = ad.noLogo ? null : ad.adLogo?.key || logoKey || (logoUrl ? await uploadPicture(logoUrl) : null);
      const r = await createJob({ kind: "video", style: "ad", voice: voiceId, lang: L, title: ad.name, logo, speed: ad.speed, subtitles: ad.caps, quality: ad.quality, ...(edit ? { base: edit.id } : {}),
        pro_ad: { name: ad.name, parts, color: ad.color || (!ad.noLogo && autoColor) || null, side: ad.side, motif: ad.motif || null, music: ad.music, sell: ad.sell, when: ad.when, face_full: full && Boolean(ad.avatar), length: ad.length, form: ad.form, review_ok: ad.review_ok, avatar: ad.avatar ? { id: ad.avatar } : null } });
      if (!edit) try { localStorage.setItem(SAVE + "-last", localStorage.getItem(SAVE) || ""); localStorage.removeItem(SAVE); } catch (e) { /* fine */ }
      window.location.href = r.checkout_url || `/studio/video/?id=${r.id}`;
    } catch (e) { setErr(e.message); setBusy(""); }
    return undefined;
  }

  // the questions, in order. Easy shows the answered ones closed and only the next one open.
  const steps = [
    { k: "sell", short: "You sell", title: "What do you sell?", ok: ad.sell, say: ad.sell === "app" ? "📱 An app or website" : "🛍️ A product or a shop", body: (
      <div className="grid gap-3 sm:grid-cols-2">
        {[["shop", "🛍️ A product or a shop", "restaurant, coffee, clothes, a service"], ["app", "📱 An app or website", "software, booking, online service"]].map(([id, name, note]) => (
          <button key={id} type="button" className={`rounded-2xl border-2 p-4 text-left ${ad.sell === id ? "border-brand bg-soft" : "border-line hover:border-brand"}`} onClick={() => { set((a) => ({ sell: id, pics: a.pics.map((p) => ({ ...p, screen: id === "app" })) })); done("sell"); }}>
            <span className="block text-lg font-extrabold">{name}</span><span className="text-muted">{note}</span></button>))}
      </div>) },
    { k: "lang", short: "Language of the ad", title: "Which language is your ad in?", ok: true, say: langName, body: (<>
      <div className="flex flex-wrap gap-2">{langs.map((x) => <button key={x.id} type="button" className={`chip ${L === x.id && (!easy || ad.asked.lang) ? "border-brand bg-soft text-brand" : ""}`} onClick={() => { pickLang(x.id); done("lang"); }}>{x.name}</button>)}</div>
      {ad.parts.length > 0 && <p className="mt-2 text-sm text-muted">Pick another language and the words of your ad change too.</p>}</>) },
    { k: "know", short: "About you", title: "Tell us about your business", ok: ad.tell || ad.form.about, say: ad.link || (ad.tell ? `“${ad.tell.slice(0, 60)}${ad.tell.length > 60 ? "…" : ""}”` : "✍️ typed by you"), body: (<>
      <p className="mb-2 text-muted">Paste <b>your website link</b>, <b>your own script</b>, or a few words about what you sell. <b>Any language is fine:</b> the ad comes out in {langName}.</p>
      <textarea className="input w-full font-geez text-base" rows={4} maxLength={2500} placeholder={"mystore.com\nor: We sell fresh coffee in Columbus. Free delivery over $40."} value={ad.tell} onChange={(e) => set({ tell: e.target.value })} aria-label="Your website link, your script or a few words" />
      <button type="button" className="btn-brand mt-3" disabled={Boolean(busy)} onClick={readLink}>{busy === "site" ? `Reading… ${pct}%` : "✅ Continue"}</button>
      {easy && <button type="button" className="mt-3 font-bold text-brand underline" onClick={() => { set((a) => ({ asked: { ...a.asked, words: 1 } })); setFactsOpen(true); done("know"); }}>I fill the form myself</button>}</>) },
    ...(ad.maybe ? [{ k: "words", short: "Your words", title: "Should the voice say your words exactly?", ok: true, say: script ? "🗣️ my own words, word for word" : "✍️ written by our AI", body: (<>
      <p className="mb-3 max-h-40 overflow-auto whitespace-pre-line rounded-xl bg-soft p-3 font-geez">{ad.maybe}</p>
      <div className="flex flex-wrap gap-2"><button type="button" className="btn-brand" onClick={() => { setForm({ script: ad.maybe }); done("words"); }}>🗣️ Yes, word for word</button><button type="button" className="btn-line" onClick={() => { setForm({ script: "" }); done("words"); }}>✍️ No, write it for me</button></div></>) }] : []),
    { k: "facts", short: "Your business", title: "Check what we say about you", ok: ad.name.trim() && (ad.form.about.trim() || ad.form.script.trim()), say: ad.name, body: easy && !factsOpen && open !== "facts" && ad.name.trim() && (ad.form.about.trim() || script) ? (<div className="grid gap-2">
      {[["Name", ad.name], ["What you sell", ad.form.about], ["Price or offer", ad.form.offer], ["Numbers", ad.form.numbers], ["People go to", ad.form.contact], ["Your script", script]].filter(([, v]) => v).map(([k, v]) => <p key={k} className="whitespace-pre-line font-geez"><b className="text-muted">{k}: </b>{v}</p>)}
      <div className="mt-2 flex flex-wrap gap-2"><button type="button" className="btn-brand" onClick={factsRight}>✅ This is right</button><button type="button" className="btn-line" onClick={() => setFactsOpen(true)}>✏️ Change something</button></div></div>) : (<div className="grid gap-3">
      <p className="text-sm text-muted">Any language is fine here. The ad comes out in {langName}.</p>
      <Field label="Name of your business" value={ad.name} max={40} onChange={(v) => set({ name: v })} placeholder="Mesob Store" />
      <Field label="What you sell, and for whom" rows={3} max={1500} value={ad.form.about} onChange={(v) => setForm({ about: v })} placeholder={ad.sell === "app" ? "An app that does the bookkeeping for truck drivers." : "Fresh Asmara coffee and spices, for families in Columbus."} />
      <Field label="Price or offer" help="only if you have one" value={ad.form.offer} max={400} onChange={(v) => setForm({ offer: v })} placeholder="30 days free · $14 a bag" />
      <Field label="Numbers to show" help="big moving graphics; only true ones" rows={3} max={600} value={ad.form.numbers} onChange={(v) => setForm({ numbers: v })} placeholder={ad.sell === "app" ? "775 miles this quarter: Ohio 358, Indiana 218\nFuel $1,120, repairs $780" : "Small bag $9, large $22\n96% of buyers come back"} />
      <Field label="Where do people go?" value={ad.form.contact} max={200} onChange={(v) => setForm({ contact: v })} placeholder="mystore.com, or a phone number, or your address" />
      <details open={Boolean(ad.form.script)}><summary className="cursor-pointer font-bold text-brand">➕ I have my own script, or a customer review</summary><div className="mt-3 grid gap-3">
        {easy && ad.parts.length > 0 ? <p className="text-muted">🗣️ Your words are in the box “What the voice says”, next to your ad.</p>
          : <Field label="My own words" help="the voice says every word" rows={4} max={2500} value={typing ?? ad.form.script} onChange={typeWords} onBlur={endWords} placeholder="Paste your script. Not one word is left out." />}
        <Field label="A real review" value={ad.form.review} max={80} onChange={(v) => setForm({ review: v })} placeholder="Word for word" />
        <Field label="Who said it?" value={ad.form.reviewer} max={60} onChange={(v) => setForm({ reviewer: v })} placeholder="Real name" />
        {ad.form.review && <label className="flex gap-2 font-bold"><input type="checkbox" checked={ad.review_ok} onChange={(e) => set({ review_ok: e.target.checked })} /> This review is real, and I may use the name.</label>}</div></details>
      {easy && <button type="button" className="btn-brand justify-self-start" onClick={factsRight}>✅ This is right</button>}</div>) },
    { k: "logo", short: "Logo", title: theLogo ? "Is this the right logo for this ad?" : "Do you have a logo?", ok: true, say: ad.noLogo || !theLogo ? "no logo" : "your logo", body: (<div className="flex flex-wrap items-center gap-3">
      {theLogo && <img src={theLogo} alt="the logo of this ad" className="h-28 max-w-64 rounded-xl bg-white object-contain p-2" />}
      {theLogo && <button type="button" className="btn-brand" onClick={() => { set({ noLogo: false }); done("logo"); }}>✅ Yes, this one</button>}
      <label className={`${theLogo ? "btn-line" : "btn-brand"} cursor-pointer`}>{busy === "upload" ? "Uploading…" : theLogo ? "🔁 No, another logo" : "⬆️ Add my logo"}<input type="file" accept="image/*" className="hidden" disabled={busy === "upload"} onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) ownLogo(f); }} /></label>
      <button type="button" className="btn-line" onClick={() => { set({ noLogo: true }); done("logo"); }}>🚫 No logo</button></div>) },
    { k: "pics", short: "Pictures", title: ad.sell === "app" ? "Add screenshots of your app" : "Add photos of your product", ok: true, say: ad.pics.length ? `📷 ${ad.pics.length} picture${ad.pics.length === 1 ? "" : "s"}` : "no pictures", body: (<>
      <p className="mb-3 text-muted">{ad.sell === "app" ? "Only your real screens. We never draw an app screen for you." : "Your real photos sell best. No photos? Moving words and numbers work too."}</p>
      <div className="flex flex-wrap gap-3">{ad.pics.map((p, i) => (
        <div key={p.key} className="w-40"><div className="relative">{p.url ? <img src={p.url} alt="" className="h-28 w-40 rounded-xl border-2 border-line object-cover object-top" /> : <div className="h-28 w-40 rounded-xl bg-soft" />}
          <button type="button" aria-label="Remove this picture" className="absolute right-1 top-1 rounded-full bg-black/80 px-2 font-extrabold text-white" onClick={() => set((a) => ({ pics: a.pics.filter((x) => x.key !== p.key), parts: a.parts.map((x) => (x.pic === p.key ? { ...x, pic: null, type: ["photo", "screen"].includes(x.type) ? "hook" : x.type } : x)) }))}>✕</button></div>
          <input className="input mt-1 w-full py-1 text-sm" placeholder="What is it?" aria-label="What is on this picture?" value={p.label} maxLength={80} onChange={(e) => set((a) => ({ pics: a.pics.map((x, k) => (k === i ? { ...x, label: e.target.value } : x)) }))} /></div>))}
        {ad.pics.length < 8 && <label className="flex h-28 w-40 cursor-pointer items-center justify-center rounded-xl border-2 border-dashed border-line text-center font-extrabold text-brand">{busy === "upload" ? "Uploading…" : "📷 Add pictures"}<input type="file" accept="image/*" multiple className="hidden" disabled={busy === "upload"} onChange={(e) => { addPics(e.target.files); e.target.value = ""; }} /></label>}</div>
      {easy && <button type="button" className="btn-brand mt-4" disabled={busy === "upload"} onClick={() => done("pics")}>{ad.pics.length ? "✅ Continue" : "Continue without pictures"}</button>}</>) },
    { k: "avatar", short: "Presenter", title: "Do you need a presenter?", ok: true, say: ad.avatar ? `🧑‍💼 ${face?.who || "yes"} · ${ad.when === "whole" ? "the whole ad" : ad.when === "custom" ? "parts I picked" : "start + end"}` : "no presenter", body: (<>
      <p className="mb-3 text-muted">A real-looking person who talks in your language, who opens and closes your ad on the full screen. In between people see your pictures and numbers, and the same voice goes on. These people are invented by AI, and the ad always says “AI presenter” (the law asks for it).</p>
      <div className="grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        <button type="button" className={`flex min-h-24 items-center justify-center rounded-xl border-2 p-2 text-center font-extrabold ${!ad.avatar ? "border-brand bg-soft" : "border-line"}`} onClick={() => { pickFace(null); if (easy) done("avatar"); }}>🚫 No presenter</button>
        {(faces || []).map((f) => (<button key={f.id} type="button" className={`overflow-hidden rounded-xl border-2 ${ad.avatar === f.id ? "border-brand ring-4 ring-brand/40" : "border-line"}`} onClick={() => pickFace(f)}>
          <img src={f.url} alt={f.who} className="aspect-[3/4] w-full object-cover object-top" /><span className="block p-1 text-sm font-bold">{f.who}</span></button>))}
      </div>
      {faces && !faces.length && <p className="mt-2 text-sm text-muted">{signedIn() ? "The presenters did not load. " : "Log in to see the presenters. "}{signedIn() && <button type="button" className="font-bold text-brand underline" onClick={loadFaces}>Try again</button>}</p>}
      {ad.avatar && <div className="mt-4 grid gap-2">
        <p className="font-bold">When does the presenter talk?</p>
        <div className="flex flex-wrap gap-2">{[["ends", "👋 Opens and closes the ad"], ["whole", "🗣️ The whole ad"], ...(easy && ad.when !== "custom" ? [] : [["custom", "☑️ Parts I pick"]])].map(([id, name]) => { const g = guess(id === "custom" ? "ends" : id); return (
          <button key={id} type="button" className={`chip ${ad.when === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => set((a) => ({ when: id, parts: id === "custom" ? withFaces(a.parts, a.when, a.speed) : a.parts }))}>{name}{id !== "custom" && ` · + ${owner ? `👑 our cost ${money(Math.round((g.cost - adQuote(priced({ avatar: null }), 0, null, had).cost) * 100) / 100)}` : money(g.avatarUsd)} · about ${Math.max(5, g.readyMinutes)} min to make`}</button>); })}</div>
        {!easy && <div className="flex flex-wrap gap-2"><span className="self-center font-bold">When you see the face:</span>{[[true, "🖥️ Full screen"], [false, "◧ Beside the numbers"]].map(([v, name]) => <button key={name} type="button" className={`chip ${full === v ? "border-brand bg-soft text-brand" : ""}`} onClick={() => set({ faceFull: v })}>{name}</button>)}</div>}
        <div className="flex flex-wrap gap-2"><span className="self-center font-bold">Side on the wide video:</span>{[["left", "◀ Left"], ["right", "Right ▶"]].map(([id, name]) => <button key={id} type="button" className={`chip ${ad.side === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => set({ side: id })}>{name}</button>)}</div>
        {easy && !ad.asked.avatar && <button type="button" className="btn-brand justify-self-start" onClick={() => done("avatar")}>✅ Continue</button>}</div>}</>) },
    { k: "voice", short: "Voice", title: "Whose voice?", ok: true, say: `🎙️ ${voice?.name || ""}`, body: (<>
      <p className="text-muted">Press ▶ to listen, tap a name to choose.</p>
      <div className="mt-3 flex flex-wrap gap-3">{canSpeak.map((v) => (<span key={v.id} className="inline-flex items-center gap-1"><button type="button" className={`chip ${voiceId === v.id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => set({ voice: v.id })}>{v.sex === "m" ? "👨 " : "👩 "}{v.name}</button><VoicePlay voice={v} lang={L} kind="ad" refresh={refreshVoices} /></span>))}</div>
      {easy && !ad.asked.voice && <button type="button" className="btn-brand mt-4" onClick={() => { set({ voice: voiceId }); done("voice"); if (script) write(); }}>{script ? "✅ Continue and make my ad's pictures (free)" : "✅ Continue"}</button>}</>) },
    { k: "length", short: "Length", title: script ? "Your own words" : "How long?", ok: ad.parts.length > 0, say: script ? "as long as your script" : `${ad.length} seconds`, body: (<>
      {script ? <p>🗣️ The voice says every word of your script: about {Math.round(letters(script) * 0.101 / ad.speed + 5)} seconds.</p> : <div className="flex flex-wrap gap-2">{LENGTHS.map(([n, name, note]) => <button key={n} type="button" className={`chip ${ad.length === n ? "border-brand bg-soft text-brand" : ""}`} onClick={() => set({ length: n })}>{name} · {note}</button>)}</div>}
      <button type="button" className="btn-brand mt-4" disabled={Boolean(busy)} onClick={() => { if (ad.parts.length && !window.confirm("Write a new ad? The words you changed are replaced.")) return; write({ fresh: true }); }}>{busy === "write" ? `✍️ Writing your ad… ${pct}%` : ad.parts.length ? "✍️ Write it again" : "✍️ Write my ad (free)"}</button></>) },
  ];
  const wait = !busy && typing === null && ((ad.wordsLang && ad.wordsLang !== L) || (script && ad.parts.some((p) => p.live)));
  const next = steps.findIndex((s) => !ad.asked[s.k]);
  const finished = easy && ad.parts.length > 0 && (edit || next < 0); // Easy, all answered: only the ad, your words and Make it
  const shown = finished && !seeAnswers ? [] : easy && !edit ? (next < 0 ? steps : steps.slice(0, next + 1)) : steps;
  let t = 0;
  const starts = parts.map((p) => { const x = t; t += adPartSeconds(p, ad.speed); return x; });

  return (
    <div className="grid gap-5 text-base">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-3xl font-bold">{edit ? `✏️ Change “${edit.job.title || "your ad"}”` : "📣 Your professional ad"}</h1>
          <p className="text-muted">{edit ? "Change the words, numbers or pictures. Presenter shots that stay the same are not paid again." : <>Moving graphics, your pictures, a presenter. You see it moving <b>before</b> you pay.{" "}<button type="button" className="font-bold text-brand underline" onClick={onKind}>Make something else</button></>}</p></div>
        <div className="flex flex-wrap items-center gap-3">{!edit && oldAd && <button type="button" className="text-sm font-bold text-brand underline" onClick={() => { try { const o = localStorage.getItem(`${SAVE}-old`); localStorage.setItem(`${SAVE}-old`, JSON.stringify(ad)); localStorage.setItem(SAVE, o); } catch (e) { /* fine */ } window.location.href = "/studio/create/?kind=ad"; }}>↩ Bring back my earlier ad</button>}{!edit && <button type="button" className="text-sm font-bold text-brand underline" onClick={onOld}>🎨 Ad with AI pictures instead</button>}{modeSwitch}</div>
      </div>
      {err && <div role="alert" className="sticky top-2 z-30 flex items-start justify-between gap-3 rounded-2xl border-2 border-accent bg-soft p-4 font-bold shadow-xl"><span>⚠️ {err}</span><button type="button" aria-label="Close" onClick={() => setErr("")}>✕</button></div>}
      {shown.map((s, i) => { const isOpen = !easy || edit ? (edit ? open === s.k : true) : i === next || open === s.k; return isOpen
        ? <Box key={s.k} id={`ad-${s.k}`} now={easy && !edit && i === next} title={easy && i === next ? `👉 ${s.title}` : s.title}>{s.body}{(edit || (easy && i !== next)) && <button type="button" className="mt-3 block text-sm font-bold text-muted underline" onClick={() => setOpen(null)}>Close</button>}</Box>
        : <button key={s.k} type="button" className="flex items-center justify-between gap-3 rounded-2xl border border-line px-4 py-2 text-left" onClick={() => setOpen(s.k)}><span className="min-w-0"><span className="text-sm text-muted">{s.short || s.title}</span><br /><b className="break-words">✅ {s.say}</b></span><span className="shrink-0 font-bold text-brand">✏️ Change</span></button>; })}

      {finished && <button type="button" aria-expanded={seeAnswers} className="flex items-center justify-between gap-3 rounded-2xl border border-line px-4 py-2 text-left" onClick={() => { setSeeAnswers(!seeAnswers); setOpen(null); }}>
        <span className="min-w-0"><span className="text-sm text-muted">Your answers</span><br /><b className="break-words">✅ {[ad.name, langName, ad.avatar ? face?.who || "presenter" : "no presenter", voice?.name].filter(Boolean).join(" · ")}</b></span><span className="shrink-0 font-bold text-brand">{seeAnswers ? "Close" : "✏️ Change"}</span></button>}
      {ad.parts.length > 0 && busy === "write" && <p role="status" className="sticky top-2 z-20 rounded-2xl border-2 border-brand bg-soft p-4 font-bold shadow-xl">✨ Your words are in. Our AI is making the pictures for them… {pct}%</p>}
      {ad.parts.length > 0 && wait && <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-sun p-4"><b>{ad.wordsLang && ad.wordsLang !== L ? `The words of your ad are not in ${langName} yet.` : "Your words are in the ad. The pictures for the new lines are still missing."}</b><button type="button" className="btn-brand" onClick={() => write()}>🔁 Try again (free)</button></div>}
      {ad.parts.length > 0 && (
        <div id="ad-preview" className="grid items-start gap-5 md:grid-cols-[1fr_330px] lg:grid-cols-[1fr_420px]">
          <div className="grid gap-4">
          {easy && <Box title="🗣️ What the voice says" help="Change any word, and your ad changes with you. One line = one picture.">
            <textarea data-words="1" aria-label="What the voice says" className="input w-full font-geez text-lg leading-8" rows={Math.min(16, Math.max(6, adLines(typing ?? joined(ad.parts)).length + 3))} maxLength={2500} value={typing ?? joined(ad.parts)}
              onFocus={(e) => setTyping(e.target.value)} onSelect={(e) => typing !== null && showLine(e.target.value, e.target.selectionStart)} onChange={(e) => typeWords(e.target.value, e.target)} onBlur={endWords} />
            {["ti", "am"].includes(L) && <p className="mt-1 text-sm text-muted">English names like Meksova are fine: the voice says them right.</p>}</Box>}
          <Fold easy={easy} title={easy ? "✏️ Words on the screen, numbers and pictures" : "📝 The parts of your ad"} help={all ? "Every word and number can be changed. The preview follows you." : "Only if you want to change them."}>
            <div className="grid gap-3">{parts.map((p, i) => (
              <div key={i} className="rounded-xl border-2 border-line p-3">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <b>{i + 1}.</b>{all ? <select className="input !w-auto min-w-0 max-w-[70%] py-1" aria-label={`Kind of part ${i + 1}`} value={p.type} onChange={(e) => setPart(i, { type: e.target.value })}>{Object.entries(TYPES).map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select> : <b>{TYPES[p.type]}</b>}
                  {p.face && <span className="rounded-full bg-soft px-2 text-sm font-bold">🧑‍💼 presenter</span>}
                  <span className="ml-auto flex gap-2 text-sm font-bold"><button type="button" className="text-brand" onClick={() => setAt(at === i ? null : i)}>{at === i ? "▶ Play all" : "👁 Show"}</button>
                    {all && i > 0 && <button type="button" aria-label="Move up" onClick={() => move(i, -1)}>↑</button>}{all && i < parts.length - 1 && <button type="button" aria-label="Move down" onClick={() => move(i, 1)}>↓</button>}
                    {parts.length > 1 && <button type="button" aria-label={`Remove part ${i + 1}`} className="text-accent" onClick={() => { setAt(null); set((a) => ({ parts: a.parts.filter((_, k) => k !== i) })); }}>✕ Remove</button>}</span>
                </div>
                <label className="block text-sm font-bold text-muted">🎙️ The voice says<textarea className="input mt-1 w-full font-geez text-base text-ink" rows={2} maxLength={500} value={p.say} onChange={(e) => setPart(i, { say: e.target.value })} /></label>
                <label className="mt-2 block text-sm font-bold text-muted">Big words on the screen <span className="font-normal">(a word between * stars * gets your color)</span><input className="input mt-1 w-full font-geez text-base text-ink" maxLength={80} value={p.title} onChange={(e) => setPart(i, { title: e.target.value })} /></label>
                {all && <div className="mt-2 grid gap-2 sm:grid-cols-2">
                  {[["big", p.type === "price" ? "Price now" : p.type === "ring" ? "Percent" : "Big number"], ["old", "Price before"], ["label", "Small words"], ["who", "Who said it (real name)"], ["button", "Button: website or phone"]].filter(([k]) => HAS[k].includes(p.type)).map(([k, name]) =>
                    <label key={k} className="block text-sm font-bold text-muted">{name}<input className="input mt-1 w-full text-base text-ink" maxLength={{ big: 24, old: 16, label: 90, who: 60, button: 44 }[k]} value={p[k] || ""} onChange={(e) => setPart(i, { [k]: e.target.value })} /></label>)}
                  {HAS.pic.includes(p.type) && <label className="block text-sm font-bold text-muted">Picture<select className="input mt-1 w-full text-base text-ink" value={p.pic || ""} onChange={(e) => setPart(i, { pic: e.target.value || null })}><option value="">no picture</option>{ad.pics.map((x, k) => <option key={x.key} value={x.key}>{x.label || `Picture ${k + 1}`}</option>)}</select></label>}
                  {p.type === "screen" && <label className="block text-sm font-bold text-muted">Inside a<select className="input mt-1 w-full text-base text-ink" value={p.frame} onChange={(e) => setPart(i, { frame: e.target.value })}><option value="phone">phone</option><option value="laptop">laptop</option></select></label>}
                  {ad.avatar && ad.when === "custom" && <label className="flex items-center gap-2 font-bold"><input type="checkbox" checked={p.face} onChange={(e) => setPart(i, { face: e.target.checked })} /> 🧑‍💼 The presenter says it</label>}
                  {edit && p.say && <button type="button" className={`chip justify-self-start ${p.take !== (edit.job.pro_ad.parts.find((x) => x.say === p.say)?.take || 0) ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setPart(i, { take: (p.take || 0) + 1 })}>🔁 Read this line again</button>}
                </div>}
                {all && p.type === "steps" && <div className="mt-2"><MarkPicker value={p} onChange={(v) => setPart(i, v)} /></div>}
                {all && p.type === "map" && <div className="mt-2"><PlacesPicker value={p} lang={L} easy={easy} onChange={(v) => setPart(i, v)} /></div>}
                {all && HAS.rows.includes(p.type) && <div className="mt-2 grid gap-2"><p className="text-sm font-bold text-muted">{p.type === "count" && ad.motif === "truck" ? "Road signs" : "Lines"}</p>{(p.rows || []).map((r, k) => (
                  <div key={k} className="flex gap-2"><input className="input min-w-0 flex-1" aria-label="Name" placeholder="Fuel" maxLength={44} value={r.name} onChange={(e) => setPart(i, { rows: p.rows.map((x, z) => (z === k ? { ...x, name: e.target.value } : x)) })} />
                    {!["checks", "steps"].includes(p.type) && <input className="input w-28" aria-label="Number" placeholder="$1,120" maxLength={16} value={r.value} onChange={(e) => setPart(i, { rows: p.rows.map((x, z) => (z === k ? { ...x, value: e.target.value } : x)) })} />}
                    <button type="button" aria-label="Remove this line" onClick={() => setPart(i, { rows: p.rows.filter((_, z) => z !== k) })}>✕</button></div>))}
                  {(p.rows || []).length < 6 && <button type="button" className="chip justify-self-start" onClick={() => setPart(i, { rows: [...(p.rows || []), { name: "", value: "" }] })}>＋ Add a line</button>}</div>}
              </div>))}</div>
            <div className="mt-3 flex flex-wrap gap-2">{all && parts.length < 14 && <button type="button" className="chip" onClick={() => set((a) => ({ parts: [...a.parts.slice(0, -1), clean({ type: "count", title: "New part" }), ...a.parts.slice(-1)] }))}>＋ Add a part</button>}
              {easy && <button type="button" className="chip" onClick={() => setAll(!all)}>{all ? "Show less" : "⚙️ Change numbers and pictures"}</button>}</div>
          </Fold></div>
          <div className="order-first grid gap-4 md:order-none md:sticky md:top-4">
            <Box title="▶ Your ad, moving">
              <div className="mb-3 flex gap-2">{[["tall", "📱 Facebook, TikTok"], ["wide", "🖥️ YouTube"]].map(([id, name]) => <button key={id} type="button" className={`chip ${shape === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setShape(id)}>{name}</button>)}</div>
              <MovingPage title="Your moving ad" spec={spec} shape={shape} at={at === null || !parts[at] ? undefined : starts[at] + adPartSeconds(parts[at], ad.speed) * 0.82} />
              <p className="mt-2 text-sm text-muted">🔇 Free preview, no sound. {ad.avatar ? `Your presenter starts to talk and move when the ad is made.${ad.when === "ends" ? " The voice goes on through the whole ad." : ""} ` : ""}You get both shapes.</p>
              <Fold plain easy={easy} title="🎨 Color, music and logo"><div className="mt-3 grid gap-2">
                <div className="flex flex-wrap items-center gap-2"><b className="text-sm">Look</b><select className="input !w-auto py-1" aria-label="Look" value={ad.motif} onChange={(e) => set({ motif: e.target.value })}>{MOTIFS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select>
                  <label className="flex items-center gap-1 text-sm font-bold">Color<input type="color" className="h-8 w-10" value={ad.color || autoColor || "#E5383B"} onChange={(e) => set({ color: e.target.value })} /></label></div>
                <div className="flex flex-wrap items-center gap-2"><b className="text-sm">🎵 Music</b>{[["upbeat", "Lively"], ["calm", "Calm"], ["none", "None"]].map(([id, name]) => <button key={id} type="button" className={`chip py-1 ${ad.music === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => set({ music: id })}>{name}</button>)}</div>
                <p className="text-xs text-muted">Our own music, made for your ad: safe for paid ads.</p>
                <label className="flex items-center gap-2 text-sm font-bold"><input type="checkbox" checked={ad.caps} onChange={(e) => set({ caps: e.target.checked })} /> Words of the voice on the screen (most people watch without sound)</label>
                <div className="flex flex-wrap items-center gap-3 text-sm font-bold">🏷️ {theLogo && !ad.noLogo ? <img src={theLogo} alt="your logo" className="h-9 max-w-28 rounded bg-white/90 object-contain p-1" /> : "no logo"}
                  <label className="cursor-pointer text-brand underline">{theLogo ? "Change" : "Add my logo"}<input type="file" accept="image/*" className="hidden" onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) ownLogo(f); }} /></label>
                  {theLogo && <button type="button" className="text-muted underline" onClick={() => set({ noLogo: !ad.noLogo })}>{ad.noLogo ? "Use my logo" : "No logo"}</button>}</div>
              </div></Fold>
            </Box>
            <Box id="ad-make" title={edit ? "Make the changed ad" : "Make my ad"}>
              {adReady > 0 && !busy && !wait && typing === null && <p role="status" className="mb-3 rounded-xl border-2 border-good bg-soft p-3 font-bold">✅ Your ad is ready. Play it, then press <b>Make it</b>.</p>}
              <div className="grid gap-1"><p className="flex justify-between"><span>{edit ? "The new film" : "The ad"} · {q.seconds} seconds, both shapes</span><b>{money(q.filmUsd)}</b></p>
                {ad.avatar && <p className="flex justify-between"><span>🧑‍💼 AI presenter{q.talk ? `, talks ${q.talk} seconds` : ", kept from your ad"}</span><b>+ {money(q.avatarUsd)}</b></p>}
                {!owner && q.price < q.listPrice && <p className="flex justify-between text-good"><span>🎁 Your discount</span><b>− {money(Math.round((q.listPrice - q.price) * 100) / 100)}</b></p>}
                {credit > 0 && <p className="flex justify-between text-good"><span>⭐ Your credit</span><b>− {money(credit)}</b></p>}
                {owner && <p className="rounded-xl bg-soft p-2 text-sm font-bold">👑 You pay $0 · customer {money(q.price)} − our cost {money(q.cost)} − Stripe {money(cardFee(q.price))} = profit {signed(profitOf(q.price, q.cost))}</p>}
                <label className="mt-1 flex items-center gap-2 text-sm font-bold"><input type="checkbox" checked={ad.quality === "4k"} onChange={(e) => set({ quality: e.target.checked ? "4k" : "hd" })} /> 📺 The YouTube film in 4K ({fourK > 0 ? `+ ${money(fourK)}` : "no extra cost"})</label></div>
              <button type="button" className="btn-brand mt-3 w-full text-lg" disabled={Boolean(busy)} onClick={make}>{busy === "make" ? "⏳ One moment…" : busy === "write" ? `⏳ Finishing your words… ${pct}%` : `✨ Make it · ${owner ? "👑 free for you" : credit ? (toPay ? `pay ${money(toPay)}` : "paid with your credit") : money(q.price)}`}</button>
              <p className="mt-2 text-sm text-muted">Ready in about {q.readyMinutes} minutes. {!owner && toPay > 0 && <>Sales tax may come on top. Your bank shows {CARD_STATEMENT}.</>}</p>
            </Box>
          </div>
        </div>
      )}
    </div>
  );
}

const readAs = (b) => new Promise((z, no) => { const r = new FileReader(); r.onload = () => z(r.result); r.onerror = no; r.readAsDataURL(b); });

// a huge photo from a phone becomes at most 2400 pixels (the film never needs more); a small one stays as it is
async function smaller(f) {
  try {
    const b = await createImageBitmap(f);
    if (Math.max(b.width, b.height) <= 2400 && f.size < 4e6 && /jpeg|png|webp/.test(f.type)) return f;
    const k = Math.min(1, 2400 / Math.max(b.width, b.height)), c = document.createElement("canvas");
    c.width = Math.round(b.width * k); c.height = Math.round(b.height * k);
    c.getContext("2d").drawImage(b, 0, 0, c.width, c.height);
    const out = await new Promise((z) => c.toBlob(z, f.type === "image/png" ? "image/png" : "image/jpeg", 0.92));
    return out || f;
  } catch (e) { throw new Error("this file can't be opened as a picture"); }
}

// the strongest real color of a logo ("" = black, white, gray, or a picture the browser may not read)
function logoColor(url) {
  return new Promise((z) => {
    const m = new Image();
    if (/^https?:/.test(url)) m.crossOrigin = "anonymous";
    m.onerror = () => z("");
    m.onload = () => {
      try {
        const c = document.createElement("canvas"); c.width = c.height = 72;
        const g = c.getContext("2d"); g.drawImage(m, 0, 0, 72, 72);
        const d = g.getImageData(0, 0, 72, 72).data, bins = {};
        for (let i = 0; i < d.length; i += 4) {
          const [r, gg, b, a] = [d[i], d[i + 1], d[i + 2], d[i + 3]], mx = Math.max(r, gg, b), mn = Math.min(r, gg, b), s = mx ? (mx - mn) / mx : 0;
          if (a < 128 || s < 0.35 || mx < 51) continue;
          const h = mx === r ? ((gg - b) / (mx - mn) + 6) % 6 : mx === gg ? (b - r) / (mx - mn) + 2 : (r - gg) / (mx - mn) + 4;
          const x = (bins[Math.round(h * 4) % 24] ||= [0, 0, 0, 0]), w = (s * mx) / 255;
          x[0] += w; x[1] += r * w; x[2] += gg * w; x[3] += b * w;
        }
        const best = Object.values(bins).sort((p, q) => q[0] - p[0])[0];
        z(best && best[0] > 40 ? `#${best.slice(1).map((v) => Math.round(v / best[0]).toString(16).padStart(2, "0")).join("")}` : "");
      } catch (e) { z(""); }
    };
    m.src = url;
  });
}
