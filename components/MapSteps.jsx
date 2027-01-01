"use client";
import { useEffect, useRef, useState } from "react";
import { LostPlaces } from "./PlaceMap";
import { findPlace, placesSide, teachPlace, MAP_LANGS, nameFits, placeNames } from "./studioApi";

// 🥇🗺️ Dec 27 (Fik): steps with shiny markers (number, arrow, pin, dot · gold, silver, crystal) and the moving map with the kilometers.
// The same choices in the ad maker and in the Screen graphics of every other video. MovingPage = the page the video machine films, live and free.
export const MARKS = [["number", "① Number"], ["arrow", "➡️ Arrow"], ["pin", "📍 Pin"], ["dot", "⚫ Big dot"]];
export const METALS = [["gold", "🥇 Gold"], ["silver", "🥈 Silver"], ["crystal", "💎 Crystal"]];

export function MovingPage({ spec, shape = "wide", at, title = "Moving preview" }) {
  const ref = useRef(null), ready = useRef(false), last = useRef("");
  const send = () => { if (ready.current && ref.current?.contentWindow) ref.current.contentWindow.postMessage({ ad: spec, shape, at }, window.location.origin); };
  useEffect(() => {
    const f = (e) => { if (e.origin === window.location.origin && e.data?.adReady && e.source === ref.current?.contentWindow) { ready.current = true; last.current = ""; send(); } };
    window.addEventListener("message", f);
    return () => window.removeEventListener("message", f);
  });
  useEffect(() => {
    const now = JSON.stringify([spec, shape, at]);
    if (now === last.current) return undefined;
    const t = setTimeout(() => { last.current = now; send(); }, 350);
    return () => clearTimeout(t);
  });
  return <iframe ref={ref} src="/ad/film.html" title={title} className={`mx-auto block rounded-2xl border-2 border-line bg-black ${shape === "tall" ? "aspect-[9/16] w-full max-w-[300px]" : "aspect-video w-full"}`} />;
}

export const graphicSpec = (g, lang, color) => ({ name: "", color: color || "#FF3B3B", side: "right", lang, caps: false, pics: {}, parts: [{ ...g, from: 0, to: g.type === "map" ? 7 : 6, say: "", rows: (g.items || []).map((x) => ({ name: x.text, value: "" })) }] });

export function MarkPicker({ value, onChange }) {
  return (<div className="flex flex-wrap gap-1.5">{MARKS.map(([id, name]) => <button key={id} type="button" className={`chip px-2 py-0.5 text-sm ${(value.mark || "number") === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => onChange({ mark: id })}>{name}</button>)}
    <span className="mx-1 text-muted">·</span>{METALS.map(([id, name]) => <button key={id} type="button" className={`chip px-2 py-0.5 text-sm ${(value.metal || "gold") === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => onChange({ metal: id })}>{name}</button>)}</div>);
}

export function PlacesPicker({ value, onChange, lang = "en", easy = false }) { // value: {places, distance, unit, lang (only when it is not the film's)}
  const [q, setQ] = useState(""), [say, setSay] = useState(""), [wait, setWait] = useState(false);
  const places = value.places || [], L = value.lang || lang, odd = places.filter((p) => p.name.trim() && !nameFits(p.name, L));
  const write = async (id) => { // 🔤 Dec 31 (Fik: "every map in the film's language")
    setWait(true); setSay("");
    try { const r = places.length ? await placeNames(places.map((p) => p.name), id, "", id !== L) : { names: [], left: [] }; onChange({ lang: id === lang ? null : id, places: places.map((p, i) => ({ ...p, name: r.names[i] || p.name })) }); if (r.left.length) setSay(`Please write ${r.left.join(", ")} yourself.`); } catch (e) { setSay(e.message); }
    setWait(false);
  };
  const [lost, setLost] = useState([]); // 🗺️ Dec 31: not found = tap the map
  const add = async () => {
    if (!q.trim() || wait) return;
    setWait(true); setSay("");
    try {
      const r = await findPlace(q, L);
      if (r.found) { onChange({ places: await placesSide([...places, { name: r.name || q.split(",")[0].trim(), lat: r.lat, lon: r.lon, cc: r.cc }]) }); setQ(""); }
      else { setLost([{ n: 0, name: q.split(",")[0].trim().slice(0, 30) }]); setQ(""); }
    } catch (e) { setSay(e.message); }
    setWait(false);
  };
  return (
    <div className="grid gap-2 text-sm">
      <p className="font-bold text-muted">The line goes from place to place, in this order. You can change a name; the position stays.</p>
      {!easy && <label className="font-bold text-muted">🔤 Language of the names <select className="input !w-auto py-1" disabled={wait} value={L} onChange={(e) => write(e.target.value)}>{MAP_LANGS.map(([id, name]) => <option key={id} value={id}>{name}{id === lang ? " (like the film)" : ""}</option>)}</select></label>}
      {odd.length > 0 && <button type="button" className="chip justify-self-start border-sun font-bold" disabled={wait} onClick={() => write(L)}>{wait ? "⏳ One moment…" : `🔤 Write ${odd.map((p) => p.name).join(", ")} in ${MAP_LANGS.find(([k]) => k === L)?.[1] || "this language"}`}</button>}
      {places.map((p, k) => (<div key={k} className="flex gap-2"><span className="self-center font-bold">{k + 1}.</span><input className="input min-w-0 flex-1 py-1 font-geez" aria-label={`Place ${k + 1}`} maxLength={30} value={p.name} onChange={(e) => onChange({ places: places.map((x, z) => (z === k ? { ...x, name: e.target.value } : x)) })} />
        <button type="button" aria-label="Remove this place" onClick={() => onChange({ places: places.filter((_, z) => z !== k) })}>✕</button></div>))}
      {places.length < 5 && <div className="flex gap-2"><input className="input min-w-0 flex-1 py-1" placeholder="Add a place, any language: ካርቱም, Sudan" maxLength={80} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} /><button type="button" className="btn-line px-3 py-1" disabled={wait} onClick={add}>{wait ? "…" : "＋ Add"}</button></div>}
      <LostPlaces lost={lost} near={places.filter((p) => p.name)} found={places.length} lang={L} onSkip={() => setLost([])} onFix={async (x, p) => { onChange({ places: await placesSide([...places, p].slice(0, 5)) }); setLost([]); teachPlace(p); }} />
      {say && <p className="font-bold text-accent">⚠️ {say}</p>}
      {places.length > 1 && <label className="flex flex-wrap items-center gap-2 font-bold">Distance<input className="input w-28 py-1" type="number" min="0" placeholder="auto" value={value.distance || ""} onChange={(e) => onChange({ distance: Number(e.target.value) || null })} />
        <select className="input !w-auto py-1" aria-label="Unit" value={value.unit || "km"} onChange={(e) => onChange({ unit: e.target.value })}><option value="km">km</option><option value="miles">miles</option></select><span className="font-semibold text-muted">empty = we calculate the straight line (≈)</span></label>}
    </div>);
}

// the box under one graphic in the list (Screen graphics)
export default function MapSteps({ g, onChange, lang, color, easy = false }) {
  const [see, setSee] = useState(false);
  const items = g.items || [];
  return (
    <div className="mt-2 grid gap-2">
      {g.type === "steps" ? (<><MarkPicker value={g} onChange={onChange} />
        {items.map((x, k) => (<div key={k} className="flex gap-2"><span className="self-center font-bold">{k + 1}.</span><input className="input min-w-0 flex-1 py-1 font-geez text-sm" aria-label={`Step ${k + 1}`} maxLength={60} value={x.text} onChange={(e) => onChange({ items: items.map((y, z) => (z === k ? { ...y, text: e.target.value } : y)) })} />
          {items.length > 2 && <button type="button" aria-label="Remove this step" onClick={() => onChange({ items: items.filter((_, z) => z !== k) })}>✕</button>}</div>))}
        {items.length < 5 && <button type="button" className="chip justify-self-start" onClick={() => onChange({ items: [...items, { text: "", say: "" }] })}>＋ Add a step</button>}</>)
        : <PlacesPicker value={g} onChange={onChange} lang={lang} easy={easy} />}
      <button type="button" className="justify-self-start text-sm font-bold text-brand underline" onClick={() => setSee(!see)}>{see ? "Close the preview" : "▶ See it moving"}</button>
      {see && <div className="max-w-xl"><MovingPage spec={graphicSpec(g, lang, color)} /></div>}
    </div>);
}
