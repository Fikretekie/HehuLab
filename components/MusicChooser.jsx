"use client";

import { useEffect, useRef, useState } from "react";
import { MUSIC_FOLDERS, MOOD_NAMES } from "./studioApi";

// 🎵 Pieces for picking music: a ▶ preview button, and the list of music parts of a video ("Scenes 1–4 · 😊 happy").

let current = null; // only one song plays at a time on the page
export function PlayButton({ url }) {
  const [on, setOn] = useState(false);
  const audio = useRef(null);
  useEffect(() => () => audio.current?.pause(), []);
  const toggle = () => {
    if (on) { audio.current?.pause(); setOn(false); return; }
    current?.stop();
    audio.current = new Audio(url);
    audio.current.play().catch(() => {});
    audio.current.onended = () => setOn(false);
    current = { stop: () => { audio.current?.pause(); setOn(false); } };
    setOn(true);
  };
  return (
    <button type="button" onClick={toggle} className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-sun text-ink" aria-label="Listen">
      {on ? "⏸" : "▶"}
    </button>
  );
}

export function TrackSelect({ tracks, value, onChange }) {
  return (
    <select className="input min-w-0 flex-1 py-2" value={value} onChange={(e) => onChange(tracks.find((t) => t.id === e.target.value))}>
      {MUSIC_FOLDERS.map((f) => {
        const list = tracks.filter((t) => t.folders?.[0] === f.id);
        return list.length ? <optgroup key={f.id} label={f.name}>{list.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}</optgroup> : null;
      })}
      {tracks.filter((t) => !t.folders?.length).map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
    </select>
  );
}

// plan = {intro, sections: [{from, to, mood, id, title}]} · onChange(newPlan)
export function MusicParts({ tracks, plan, onChange, onAgain, hasEnds }) {
  const url = (id) => tracks.find((t) => t.id === id)?.url;
  const setPart = (k, t) => onChange({ ...plan, sections: plan.sections.map((s, i) => (i === k ? { ...s, id: t.id, title: t.title } : s)) });
  return (
    <div className="grid gap-2">
      {hasEnds && plan.intro && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border-2 border-line p-2">
          <span className="w-44 text-sm font-extrabold">🎬 Opening music</span>
          <PlayButton url={url(plan.intro.id)} />
          <TrackSelect tracks={tracks} value={plan.intro.id} onChange={(t) => onChange({ ...plan, intro: { id: t.id, title: t.title } })} />
        </div>
      )}
      {plan.sections.map((s, k) => (
        <div key={k} className="flex flex-wrap items-center gap-2 rounded-xl border-2 border-line p-2">
          <span className="w-44 text-sm font-extrabold">
            {s.from === s.to ? `Scene ${s.from + 1}` : `Scenes ${s.from + 1}–${s.to + 1}`}
            {s.mood && <span className="block text-xs font-bold text-muted">{MOOD_NAMES[s.mood] || s.mood}</span>}
          </span>
          <PlayButton url={url(s.id)} />
          <TrackSelect tracks={tracks} value={s.id} onChange={(t) => setPart(k, t)} />
        </div>
      ))}
      {(plan.moments || []).map((m) => ( // ⚡ Dec 17: each special moment's own song (just over that scene)
        <div key={`m${m.at}`} className="flex flex-wrap items-center gap-2 rounded-xl border-2 border-sun p-2">
          <span className="w-44 text-sm font-extrabold">{m.auto ? `🎵 ${{ action: "Action", suspense: "Suspense", sad: "Sad" }[m.mood] || "Cue"} · scene ${m.at + 1}${m.to > m.at ? `–${m.to + 1}` : ""}` : `⚡ Moment · scene ${m.at + 1}`}</span>
          <PlayButton url={url(m.id)} />
          <TrackSelect tracks={tracks} value={m.id}
            onChange={(t) => onChange({ ...plan, moments: plan.moments.map((x) => (x.at === m.at ? { ...x, id: t.id, title: t.title } : x)) })} />
        </div>
      ))}
      {hasEnds && (plan.outro || plan.intro) && ( // 🏁 Dec 17: the ending has its own song (from the 🏁 Outro folder)
        <div className="flex flex-wrap items-center gap-2 rounded-xl border-2 border-line p-2">
          <span className="w-44 text-sm font-extrabold">🏁 Ending music</span>
          <PlayButton url={url((plan.outro || plan.intro).id)} />
          <TrackSelect tracks={tracks} value={(plan.outro || plan.intro).id} onChange={(t) => onChange({ ...plan, outro: { id: t.id, title: t.title } })} />
        </div>
      )}
      {onAgain && <button type="button" className="w-fit text-sm font-extrabold text-brand" onClick={onAgain}>🤖 Pick other songs</button>}
    </div>
  );
}
