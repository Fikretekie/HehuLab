"use client";

// 🎞️ Dec 27 (Fik: "real footage is good… the AI finds and asks the customer: do you want to add or decline?"): free REAL clips.
// FreeClipOffer = the question's card in the Easy chat · FreeClipBox = one scene in the Editor (new videos and edits).
import { useRef, useState } from "react";
import { findFootage, takeFootage } from "./studioApi";

const mark = "text-xs font-bold text-muted";

function Clip({ c, startRef, onError }) {
  return <video ref={startRef} src={c.play} poster={c.thumb || c.url} controls muted playsInline preload="none" onError={onError} className="aspect-video w-full rounded-lg bg-black object-contain" />;
}
const Source = ({ c }) => (
  <p className={mark}>{c.credit}{c.seconds ? ` · ${Math.round(c.seconds)} s` : ""}{c.page ? <> · <a href={c.page} target="_blank" rel="noreferrer" className="text-brand underline">see the source ↗</a></> : null}</p>
);

export function FreeClipOffer({ offers, off, setOff, scenes }) {
  return (
    <div className="mt-3 grid gap-3 sm:grid-cols-2">
      {offers.map(({ n, clip: c }) => (
        <div key={c.id} className={`rounded-2xl border-2 p-3 ${off[c.id] ? "border-line opacity-60" : "border-good"}`}>
          <p className="mb-1 text-sm font-extrabold">{off[c.id] ? "✕ Not used" : "✅"} Scene {n} · {c.shows || c.title}</p>
          <Clip c={c} />
          <p className="mt-1 line-clamp-2 font-geez text-sm">“{scenes[n - 1]?.text || ""}”</p>
          <Source c={c} />
          <button type="button" className="mt-1 text-sm font-extrabold text-brand underline" onClick={() => setOff((o) => ({ ...o, [c.id]: !o[c.id] }))}>{off[c.id] ? "↩ Bring it back" : "✕ Remove this clip"}</button>
        </div>
      ))}
    </div>
  );
}

const nap = (ms) => new Promise((r) => setTimeout(r, ms));
export async function searchClips(body, alive = () => true) { // -> [{n, clip}] (about 20–60 seconds)
  let r = await findFootage(body), lost = 0;
  const id = r.id;
  for (let k = 0; k < 60 && r.status === "working" && alive(); k++) {
    await nap(2500);
    try { r = await findFootage(null, id); lost = 0; } catch (e) { if ((lost += 1) > 4) throw e; } // (a short lost connection is no failure)
  }
  if (r.status !== "done") throw new Error(r.error || "The free libraries did not answer right now. Please try again.");
  return { id, offers: r.offers || [], libs: r.libs || null };
}
export async function copyClip(id, clip) { // -> {footage, image, url}
  let r = await takeFootage({ id, clip }), lost = 0;
  const take = r.take;
  for (let k = 0; k < 80 && r.status === "working"; k++) {
    await nap(2000);
    try { r = await takeFootage(null, take); lost = 0; } catch (e) { if ((lost += 1) > 4) throw e; }
  }
  if (r.status !== "ready") throw new Error(r.error || "This clip could not be copied. Please pick another one.");
  return r;
}

export function FreeClipBox({ n, scene, search, onAdd, onRemove, onStart, gate, owner }) {
  const [open, setOpen] = useState(false);
  const [words, setWords] = useState("");
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [found, setFound] = useState(null);
  const vid = useRef(null);
  const f = scene.footage;
  const look = async () => {
    if (gate?.()) return;
    setBusy("find"); setErr(""); setFound(null);
    try { setFound(await searchClips({ ...search(), n, words: words.trim() })); } catch (e) { setErr(e.message); }
    setBusy("");
  };
  const use = async (c) => {
    setBusy(c.id); setErr("");
    try { const t = await copyClip(found.id, c.id); onAdd(t); setOpen(false); setFound(null); } catch (e) { setErr(e.message); }
    setBusy("");
  };
  if (f) {
    return (
      <div className="mt-3 rounded-2xl border-2 border-good p-3">
        <p className="text-sm font-extrabold">🎞️ Free real clip{f.title ? ` · ${f.title}` : ""}</p>
        {f.play && <div className="mt-2 max-w-sm"><Clip c={{ play: f.play, url: scene.pv?.url }} startRef={vid} /></div>}
        <Source c={f} />
        <div className="mt-2 flex flex-wrap gap-2">
          {f.play && f.seconds > 6 && <button type="button" className="btn-line py-1.5 text-sm" title="Play or move the clip to the good moment, then press this"
            onClick={() => onStart(Math.max(0, Math.round((vid.current?.currentTime || 0) * 10) / 10))}>✂️ Start at this moment</button>}
          <button type="button" className="btn-line py-1.5 text-sm" onClick={onRemove}>✕ Remove the clip</button>
        </div>
        <p className={`mt-1 ${mark}`}>In your video it starts at second {f.from || 0}, without its own sound. The source is shown in the corner.</p>
      </div>
    );
  }
  if (!open) return <button type="button" className="mt-2 block text-left text-sm font-extrabold text-brand" onClick={() => setOpen(true)}>🎞️ Find a free real clip</button>;
  return (
    <div className="mt-3 rounded-2xl border-2 border-line p-3">
      <p className="text-sm font-extrabold">🎞️ A free real clip for this scene <button type="button" aria-label="Close" className="float-right px-2 text-muted" onClick={() => setOpen(false)}>✕</button></p>
      <div className="mt-2 flex flex-wrap gap-2">
        <input className="input flex-1 py-2 text-sm font-geez" value={words} maxLength={100} onChange={(e) => setWords(e.target.value)} onKeyDown={(e) => e.key === "Enter" && !busy && look()} placeholder="What to look for (empty = our AI reads the scene)" />
        <button type="button" className="btn-brand py-2 text-sm" disabled={Boolean(busy)} onClick={look}>{busy === "find" ? "⏳ Searching…" : "🔍 Search"}</button>
      </div>
      {found && !found.offers.length && <p className="mt-2 text-sm font-bold">Nothing found. Try other words, like the name of the city or the country.</p>}
      {found?.libs && owner && <p className={`mt-1 ${mark}`}>👑 searched: {found.libs.join(", ")}</p>}
      {found?.offers.length > 0 && (
        <>
          <p className="mt-2 text-sm font-bold text-accent">Look at it first: it must really show what your story says.</p>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {found.offers.map(({ clip: c }) => (
              <div key={c.id} className="rounded-xl border-2 border-line p-2">
                <Clip c={c} />
                <p className="mt-1 line-clamp-2 text-sm font-bold">{c.title}</p>
                <Source c={c} />
                <button type="button" className="btn-brand mt-1 py-1.5 text-sm" disabled={Boolean(busy)} onClick={() => use(c)}>{busy === c.id ? "⏳ Adding…" : "✅ Use this · free"}</button>
              </div>
            ))}
          </div>
        </>
      )}
      {err && <p role="alert" className="mt-2 text-sm font-bold text-accent">⚠️ {err}</p>}
    </div>
  );
}
