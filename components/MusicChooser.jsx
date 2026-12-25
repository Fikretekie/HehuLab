"use client";

import { createContext, useContext, useEffect, useRef, useState } from "react";
import { MUSIC_FOLDERS, MOOD_NAMES, uploadMyMusic } from "./studioApi";

// 📤 Dec 21: a page that offers "Upload my own song" wraps the music rows in <MyMusicContext.Provider value={add}>
// (add(track) puts the new song in the page's list); without it the choice simply isn't shown.
export const MyMusicContext = createContext(null);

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
  const addMine = useContext(MyMusicContext);
  const [box, setBox] = useState(false);
  const mine = tracks.filter((t) => t.mine);
  return (
    <div className="min-w-0 flex-1">
      <select className="input w-full py-2" value={value}
        onChange={(e) => (e.target.value === "__upload" ? setBox(true) : onChange(tracks.find((t) => t.id === e.target.value)))}>
        {mine.length > 0 && <optgroup label="📤 My own music">{mine.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}</optgroup>}
        {MUSIC_FOLDERS.map((f) => {
          const list = tracks.filter((t) => !t.mine && t.folders?.[0] === f.id);
          return list.length ? <optgroup key={f.id} label={f.name}>{list.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}</optgroup> : null;
        })}
        {tracks.filter((t) => !t.mine && !t.folders?.length).map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
        {addMine && <option value="__upload">📤 Upload my own song…</option>}
      </select>
      {box && addMine && <MyMusicBox onClose={() => setBox(false)} onDone={(t) => { addMine(t); onChange(t); setBox(false); }} />}
    </div>
  );
}

// 📤 Dec 21 (Fik): upload one song (MP3 / M4A / WAV, up to 200 MB) — it becomes "📤 My own music" in every row
function MyMusicBox({ onClose, onDone }) {
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [rights, setRights] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const go = async () => {
    setBusy(true); setErr("");
    try { onDone(await uploadMyMusic(file, title.trim())); } catch (e) { setErr(e.message || "Could not upload."); setBusy(false); }
  };
  return (
    <div className="mt-2 grid gap-2 rounded-xl border-2 border-brand bg-soft p-3 text-sm">
      <p className="font-extrabold">📤 Use my own song</p>
      <input type="file" accept="audio/mpeg,audio/mp4,audio/x-m4a,audio/wav,.mp3,.m4a,.wav"
        onChange={(e) => { const f = e.target.files[0]; setFile(f || null); if (f && !title) setTitle(f.name.replace(/\.[^.]+$/, "")); }} />
      <input className="input py-1.5" placeholder="Name of the song" value={title} maxLength={80} onChange={(e) => setTitle(e.target.value)} />
      <label className="flex items-start gap-2"><input type="checkbox" checked={rights} onChange={(e) => setRights(e.target.checked)} className="mt-1" />
        <span>I made this music, or I have the rights to use it in my videos. <span className="text-muted">(Songs from the radio or YouTube are usually not allowed — YouTube may block the video.)</span></span></label>
      {err && <p className="font-bold text-accent">⚠️ {err}</p>}
      <div className="flex gap-2">
        <button type="button" className="btn-brand py-1.5" disabled={!file || !rights || busy} onClick={go}>{busy ? "⏳ Uploading…" : "Upload and use it"}</button>
        <button type="button" className="btn-line py-1.5" onClick={onClose}>Cancel</button>
      </div>
      <p className="text-xs text-muted">Only you can see your songs. They play quietly under the voice, like our music.</p>
    </div>
  );
}

// plan = {intro, sections: [{from, to, mood, id, title}]} · onChange(newPlan)
// 🧁 Dec 20 (Fik: "I can't tell what is selected, how do I put one song on scenes 1 to 10?"): every row says plainly
// which scenes it covers, "until scene N" moves the border between two songs, ✂️ splits a part so a new song can
// start, and the ⚡ moment rows no longer look "selected" (no yellow frame).
export function MusicParts({ tracks, plan, onChange, onAgain, hasEnds }) {
  const url = (id) => tracks.find((t) => t.id === id)?.url;
  const secs = plan.sections || [];
  const last = secs.length ? secs[secs.length - 1].to : 0;
  const join = (list) => { // the same song twice in a row = one part
    const out = [];
    for (const x of list) { if (out.length && out[out.length - 1].id === x.id) out[out.length - 1].to = x.to; else out.push({ ...x }); }
    return out;
  };
  const setPart = (k, t) => onChange({ ...plan, sections: join(secs.map((x, i) => (i === k ? { ...x, id: t.id, title: t.title } : x))) });
  // ✕ Dec 18 (Fik): take a song out — the song before it plays on (the first part: the next one starts earlier)
  const dropPart = (k) => {
    const sec = secs.map((x) => ({ ...x }));
    if (sec.length < 2) return;
    if (k > 0) sec[k - 1].to = sec[k].to; else sec[1].from = sec[0].from;
    sec.splice(k, 1);
    onChange({ ...plan, sections: join(sec) });
  };
  // ↔️ this song plays until scene `to`; the next song starts right after
  const setEnd = (k, to) => {
    const sec = secs.map((x) => ({ ...x }));
    sec[k].to = to;
    if (sec[k + 1]) sec[k + 1].from = to + 1;
    onChange({ ...plan, sections: sec });
  };
  // ✂️ a new song from the middle of this part (a different song from the same folder, so you hear the change)
  const split = (k) => {
    const x = secs[k];
    if (x.to <= x.from) return;
    const at = Math.floor((x.from + x.to + 1) / 2);
    const cur = tracks.find((t) => t.id === x.id);
    const other = tracks.find((t) => t.id !== x.id && t.folders?.[0] && t.folders?.[0] === cur?.folders?.[0]) || tracks.find((t) => t.id !== x.id) || cur;
    const sec = [...secs.slice(0, k), { ...x, to: at - 1 }, { ...x, from: at, id: other.id, title: other.title }, ...secs.slice(k + 1)];
    onChange({ ...plan, sections: sec });
  };
  const dropMoment = (m) => onChange({ ...plan, moments: plan.moments.filter((x) => x.at !== m.at),
    no_cue: m.auto ? [...new Set([...(plan.no_cue || []), m.at])] : plan.no_cue || [] }); // a removed cue never comes back
  const X = ({ onClick, title = "Take this song out" }) => <button type="button" onClick={onClick} title={title} className="rounded-full px-2 text-lg font-bold text-muted hover:text-accent">✕</button>;
  const Row = ({ label, note, children }) => (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line p-2">
      <span className="w-48 text-sm font-extrabold">{label}{note && <span className="block text-xs font-semibold text-muted">{note}</span>}</span>
      {children}
    </div>
  );
  return (
    <div className="grid gap-2">
      {hasEnds && plan.intro && (
        <Row label="🎬 Opening card" note="the title at the start">
          <PlayButton url={url(plan.intro.id)} />
          <TrackSelect tracks={tracks} value={plan.intro.id} onChange={(t) => onChange({ ...plan, intro: { id: t.id, title: t.title } })} />
        </Row>
      )}
      {secs.map((x, k) => (
        <Row key={k} label={x.from === x.to ? `🎵 Scene ${x.from + 1}` : `🎵 Scenes ${x.from + 1} to ${x.to + 1}`} note={x.mood ? MOOD_NAMES[x.mood] || x.mood : ""}>
          <PlayButton url={url(x.id)} />
          <TrackSelect tracks={tracks} value={x.id} onChange={(t) => setPart(k, t)} />
          <span className="flex items-center gap-1 text-xs font-bold text-muted">
            until scene
            {k < secs.length - 1
              ? <select className="rounded-lg border border-line bg-transparent px-1 py-1 text-sm font-bold text-ink" value={x.to}
                  onChange={(e) => setEnd(k, Number(e.target.value))}>
                  {Array.from({ length: secs[k + 1].to - x.from }, (_, i) => x.from + i).map((n) => <option key={n} value={n}>{n + 1}</option>)}
                </select>
              : <b className="px-1 text-sm text-ink">{last + 1} (the end)</b>}
          </span>
          {x.to > x.from && <button type="button" title="Start a different song in the middle of these scenes" onClick={() => split(k)}
            className="rounded-full border border-line px-2 py-1 text-xs font-bold text-muted hover:border-brand hover:text-brand">✂️ New song from the middle</button>}
          {secs.length > 1 && <X onClick={() => dropPart(k)} title="Take this song out — the song before it plays on" />}
        </Row>
      ))}
      {(plan.moments || []).map((m) => ( // ⚡ Dec 17: each special moment's own song (just over that scene)
        <Row key={`m${m.at}`}
          label={m.auto ? `🎵 ${{ action: "Action", suspense: "Suspense", sad: "Sad" }[m.mood] || "Short"} music · scene ${m.at + 1}${m.to > m.at ? `–${m.to + 1}` : ""}` : `⚡ Moment · scene ${m.at + 1}`}
          note="only over this scene, then the song above comes back">
          <PlayButton url={url(m.id)} />
          <TrackSelect tracks={tracks} value={m.id}
            onChange={(t) => onChange({ ...plan, moments: plan.moments.map((y) => (y.at === m.at ? { ...y, id: t.id, title: t.title } : y)) })} />
          <X onClick={() => dropMoment(m)} title="No special song here" />
        </Row>
      ))}
      {hasEnds && (plan.outro || plan.intro) && ( // 🏁 Dec 17: the ending has its own song (from the 🏁 Outro folder)
        <Row label="🏁 Ending card" note="the last picture">
          <PlayButton url={url((plan.outro || plan.intro).id)} />
          <TrackSelect tracks={tracks} value={(plan.outro || plan.intro).id} onChange={(t) => onChange({ ...plan, outro: { id: t.id, title: t.title } })} />
        </Row>
      )}
      <p className="text-xs text-muted">The song shown in each box is the one that plays. ▶ = listen · change the song in the box · ✕ = take it out.</p>
      {onAgain && <button type="button" className="w-fit text-sm font-extrabold text-brand" onClick={onAgain}>🤖 Let the AI pick all songs again</button>}
    </div>
  );
}
