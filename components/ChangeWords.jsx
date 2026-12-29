"use client";
import { useState } from "react";
import { cutAt, joinNames } from "./sentences";

// 🔤 Dec 29 (Fik: "RSF is very slow, because of the dot"): one word or name changed in EVERY scene at once: the voice words, the English line, the headline
// and the words on that scene's graphic. First it shows where, with the price; nothing changes before the tap.
const esc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const LATIN = /^[\u0000-\u024f\s\p{P}\d]+$/u;
// Latin letters: only the whole word ("he" never changes "the"). Ge'ez: also with a letter in front or behind (ንኣስመራ).
const finder = (from) => (LATIN.test(from) ? new RegExp(`(?<![\\p{L}\\p{N}])${esc(from)}(?![\\p{L}\\p{N}])`, "gu") : new RegExp(esc(from), "gu"));
const deep = (v, f) => (typeof v === "string" ? f(v) : Array.isArray(v) ? v.map((x) => deep(x, f)) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, ["type", "spot", "mark", "metal", "side", "role"].includes(k) && typeof x === "string" && v.type ? x : deep(x, f)])) : v);
const FIELDS = ["text", "sub", "headline"];

export function changeWord(scene, from, to) { // the scene with the new word, or null when the word is not in it
  const a = String(from || "").trim(), b = String(to || "").trim();
  if (!a || a === b) return null;
  const re = finder(a), f = (t) => t.replace(re, () => b);
  const has = FIELDS.some((k) => typeof scene[k] === "string" && scene[k].search(re) >= 0);
  if (!has) return null;
  const out = { ...scene };
  FIELDS.forEach((k) => { if (typeof out[k] === "string") out[k] = f(out[k]); });
  if (out.gfx) out.gfx = deep(out.gfx, f);
  if (out.gfxOff) out.gfxOff = deep(out.gfxOff, f);
  return out;
}

// names written with dots between the letters (ኣር.ኤስ.ኤፍ, U.N.): the voice used to stop at every dot
export function dottedNames(scenes) {
  const all = new Set();
  scenes.forEach((s) => ((s.text || "").match(/(?<![\p{L}\p{N}])\p{L}{1,4}(?:\.\s?\p{L}{1,4}){1,5}(?![\p{L}\p{N}])/gu) || []).forEach((w) => {
    if (w.split(/\.\s?/).length > 2 || /^\p{Lu}\.\s?\p{Lu}$/u.test(w)) all.add(w);
  }));
  const short = [...all].sort((a, b) => a.length - b.length).filter((w, i, l) => !l.slice(0, i).some((x) => w.includes(x))); // ንኣር.ኤስ.ኤፍ is the same name with a letter in front
  return short.map((w) => ({ from: w, to: LATIN.test(w) ? w.replace(/\.\s?/g, "") : w.replace(/\.\s?/g, " "), k: scenes.filter((s) => (s.text || "").search(finder(w)) >= 0).length })).sort((a, b) => b.k - a.k).slice(0, 4);
}

export default function ChangeWords({ scenes, onApply, priceOf = null, startOpen = false }) {
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [off, setOff] = useState({});
  const [done, setDone] = useState(null); // { note, back }
  const hits = from.trim() ? scenes.map((s, i) => ({ i, now: changeWord(s, from, to || "\u0000") })).filter((x) => x.now) : [];
  const go = hits.filter((x) => !off[x.i]);
  const ready = to.trim() && to.trim() !== from.trim() && go.length > 0;
  const next = () => scenes.map((s, i) => (go.some((x) => x.i === i) ? changeWord(s, from, to) || s : s));
  const names = dottedNames(scenes);
  // 🔗 Dec 29: a name that starts in one scene and ends in the next: one tap puts it back together, in every place
  const cuts = cutAt(scenes), joined = cuts.length ? joinNames(scenes) : null, nJoin = joined ? joined.filter((x, i) => x !== scenes[i]).length : 0;
  const [joinBack, setJoinBack] = useState(null);
  const around = (t) => { // a few words before and after
    const at = t.search(finder(from.trim()));
    if (at < 0) return [t.slice(0, 50), "", ""];
    const w = t.match(finder(from.trim()))[0];
    return [(at > 22 ? "…" : "") + t.slice(Math.max(0, at - 22), at), w, t.slice(at + w.length, at + w.length + 26) + (t.length > at + w.length + 26 ? "…" : "")];
  };
  const box = (
    <details className="rounded-2xl border-2 border-line p-4" open={startOpen || undefined}>
      <summary className="cursor-pointer font-extrabold">🔤 Change a word in all scenes</summary>
      {names.length > 0 && (
        <div className="mt-3 text-sm">
          <p className="font-bold text-muted">Names with dots: the voice can stop at every dot. Tap one to write it without:</p>
          <div className="mt-1 flex flex-wrap gap-2">{names.map((x) => (
            <button key={x.from} type="button" className="chip font-geez" onClick={() => { setFrom(x.from); setTo(x.to); setOff({}); setDone(null); }}>{x.from} → {x.to} <span className="font-body text-xs text-muted">({x.k} scene{x.k > 1 ? "s" : ""})</span></button>))}</div>
        </div>
      )}
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <label className="text-sm font-bold text-muted">The word now<input className="input mt-1 font-geez text-base text-ink" maxLength={80} value={from} onChange={(e) => { setFrom(e.target.value); setOff({}); setDone(null); }} /></label>
        <label className="text-sm font-bold text-muted">The new word<input className="input mt-1 font-geez text-base text-ink" maxLength={80} value={to} onChange={(e) => { setTo(e.target.value); setDone(null); }} /></label>
      </div>
      {done ? (
        <p className="mt-3 flex flex-wrap items-center gap-3 font-bold text-good">✅ {done.note}
          <button type="button" className="btn-line py-1 text-sm" onClick={() => { onApply(done.back, true); setDone(null); }}>↩ Undo</button></p>
      ) : from.trim() && !hits.length ? <p className="mt-3 text-sm font-bold text-accent">⚠️ “{from.trim()}” is not in your scenes. Check the letters and the dots.</p>
        : hits.length > 0 && (
          <>
            <p className="mt-3 text-sm font-extrabold">Found in {hits.length} scene{hits.length > 1 ? "s" : ""}. Untick a scene to leave it as it is:</p>
            <ul className="mt-1 grid max-h-52 gap-1 overflow-y-auto text-sm">{hits.map((x) => {
              const s = scenes[x.i], [a, w, b] = around(FIELDS.map((k) => s[k]).find((t) => typeof t === "string" && t.search(finder(from.trim())) >= 0) || "");
              return (
                <li key={x.i}><label className="flex cursor-pointer items-start gap-2">
                  <input type="checkbox" className="mt-1 h-4 w-4 shrink-0" checked={!off[x.i]} onChange={() => setOff((o) => ({ ...o, [x.i]: !o[x.i] }))} />
                  <span className="min-w-0 break-words"><b>Scene {x.i + 1}</b> <span className="font-geez">{a}<s className="text-accent">{w}</s>{to.trim() && <b className="text-good"> {to.trim()}</b>}{b}</span></span></label></li>);
            })}</ul>
            <button type="button" className="btn-brand mt-3 py-2" disabled={!ready} onClick={() => { const back = scenes; const n = go.length; onApply(next()); setDone({ note: `Changed in ${n} scene${n > 1 ? "s" : ""}. Your pictures stay.`, back }); }}>🔤 Change {go.length} scene{go.length === 1 ? "" : "s"}</button>
            {ready && priceOf && <p className="mt-2 text-sm font-bold text-muted">{priceOf(next())}</p>}
          </>
        )}
    </details>
  );
  return (
    <>
      {cuts.length > 0 ? (
        <div className="rounded-2xl border-2 border-sun bg-soft p-4">
          <p className="text-lg font-extrabold">⚠️ A name is cut between two scenes in {cuts.length} place{cuts.length > 1 ? "s" : ""}</p>
          <p className="mt-1 text-sm">The voice stops in the middle of the name. Scenes {cuts.map((i) => `${i + 1}–${i + 2}`).join(" · ")}</p>
          <button type="button" className="btn-brand mt-3 py-2" onClick={() => { setJoinBack({ back: scenes, n: cuts.length }); onApply(joined); }}>🔗 Fix all {cuts.length} for me</button>
          <p className="mt-2 text-sm font-bold text-muted">The whole name goes into one scene, without dots. Your pictures stay. {priceOf ? priceOf(joined) : `${nJoin} scenes change.`}</p>
        </div>
      ) : joinBack && (
        <p className="flex flex-wrap items-center gap-3 rounded-2xl border-2 border-good p-4 font-bold text-good">✅ Fixed in {joinBack.n} place{joinBack.n > 1 ? "s" : ""}. Your pictures stay.
          <button type="button" className="btn-line py-1 text-sm" onClick={() => { onApply(joinBack.back, true); setJoinBack(null); }}>↩ Undo</button></p>
      )}
      {box}
    </>
  );
}
