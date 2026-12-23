"use client";

// 📷 Dec 23 (Fik, RSF: "the soldiers look like Indian or Pakistani soldiers"): the AI asks for a sample picture of every
// real group, place or leader in the story (3 questions at most). Soldiers and places = a private guide for our AI.
// A real leader = the customer's own photo, shown as it is. Skip always shows a warning first.
// The same card is used in the Easy chat, on the Editor storyboard and for pictures that are drawn already.
import { useState } from "react";
import { uploadPicture } from "./studioApi";

const ICON = { people: "👥", place: "📍", leader: "🙋" };
const HELP = {
  people: "Our AI copies the clothes, headwear and cars, with new faces. Your picture is not shown in the video.",
  place: "Our AI copies the land and the buildings. Your picture is not shown in the video.",
  leader: "Real people are never drawn by AI. Your photo is shown in the video as it is.",
};
export const MAX_SAMPLES = 3;
const most = (g) => (g.type === "people" ? 2 : 1); // 1 is enough; a group may have a second one
const answered = (g) => (g.pics || []).length > 0 || g.skipped;

async function shrink(file) { // a phone photo → at most 1600 px (quick to upload, enough for the AI)
  let bmp;
  try { bmp = await createImageBitmap(file); } catch (e) { throw new Error("This picture cannot be opened. Please use a JPG or PNG picture."); }
  const k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
  const x = c.getContext("2d");
  x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height);
  x.drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error("Please try another picture."))), "image/jpeg", 0.9));
}

export default function SamplePictures({ items, change, onDone, doneLabel, busy, canAdd }) {
  const [up, setUp] = useState(-1);
  const [err, setErr] = useState("");
  const [name, setName] = useState("");
  const set = (i, patch) => change((l) => l.map((g, k) => (k === i ? { ...g, ...(typeof patch === "function" ? patch(g) : patch) } : g)));
  async function add(i, file) {
    if (!file) return;
    setUp(i); setErr("");
    try {
      const small = await shrink(file);
      const key = await uploadPicture(small);
      set(i, (g) => ({ skipped: false, warn: false, pics: [...(g.pics || []), { key, url: URL.createObjectURL(small) }].slice(-most(g)) }));
    } catch (e) { setErr(e.message); }
    setUp(-1);
  }
  const left = items.filter((g) => !answered(g)).length;
  return (
    <div className="grid gap-3 rounded-2xl border-2 border-brand p-4">
      <div>
        <p className="font-extrabold">📷 Sample pictures</p>
        <p className="text-sm text-muted">Show our AI how it really looks. One picture each is enough. Use only pictures you may use.</p>
      </div>
      {items.map((g, i) => (
        <div key={`${g.type}-${g.name}`} className="rounded-xl bg-soft p-3">
          <p className="font-geez font-bold">{ICON[g.type]} {g.q || g.name}</p>
          <p className="text-xs text-muted">{HELP[g.type]}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {(g.pics || []).map((p) => (
              <span key={p.key} className="relative block h-20 w-28 overflow-hidden rounded-lg bg-black/30">
                {p.url && <img src={p.url} alt={g.name} className="h-full w-full object-cover" />}
                <button type="button" aria-label="Remove this picture" className="absolute right-1 top-1 rounded-full bg-black/70 px-2 text-sm font-bold text-white"
                  onClick={() => set(i, (o) => ({ pics: o.pics.filter((x) => x.key !== p.key) }))}>✕</button>
              </span>
            ))}
            {(g.pics || []).length < most(g) && !g.warn && (
              <label className={`cursor-pointer py-1.5 text-sm ${(g.pics || []).length ? "btn-line" : "btn-brand"}`}>
                {up === i ? "⏳ Uploading…" : (g.pics || []).length ? "＋ One more (optional)" : "📷 Add a picture"}
                <input type="file" accept="image/*" className="hidden" disabled={up >= 0} onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; add(i, f); }} />
              </label>
            )}
            {!answered(g) && !g.warn && <button type="button" className="px-2 py-1.5 text-sm font-bold text-muted underline" onClick={() => set(i, { warn: true })}>Skip</button>}
            {g.skipped && !(g.pics || []).length && <span className="text-sm font-bold text-muted">Skipped</span>}
          </div>
          {g.warn && !(g.pics || []).length && ( // ⚠️ Fik: a warning before the skip
            <div className="mt-2 rounded-xl border-2 border-sun p-3 text-sm">
              <p className="font-bold">{g.type === "leader" ? `⚠️ Without a real photo, ${g.name} will not be shown. The scene shows the place instead.`
                : `⚠️ Without a sample picture, our AI cannot draw ${g.name} precisely. It may look wrong, like another country.`}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <label className="btn-brand cursor-pointer py-1.5">📷 Add a picture
                  <input type="file" accept="image/*" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; add(i, f); }} />
                </label>
                <button type="button" className="btn-line py-1.5" onClick={() => set(i, { warn: false, skipped: true })}>Skip anyway</button>
              </div>
            </div>
          )}
          {g.type === "leader" && (g.pics || []).length > 0 && (
            <input className="input mt-2 py-1.5 text-sm" maxLength={30} value={g.credit || ""} onChange={(e) => set(i, { credit: e.target.value })}
              placeholder="Who took the photo? (optional, shown small on screen)" />
          )}
        </div>
      ))}
      {canAdd && items.length < MAX_SAMPLES && (
        <div className="flex flex-wrap gap-2">
          <input className="input min-w-0 flex-1 py-1.5 text-sm font-geez" value={name} maxLength={60} onChange={(e) => setName(e.target.value)} placeholder="Something else? e.g. RSF soldiers" />
          {[["people", "👥 People"], ["place", "📍 Place"]].map(([type, label]) => (
            <button key={type} type="button" className="btn-line py-1.5 text-sm" disabled={!name.trim() || items.some((g) => g.name.toLowerCase() === name.trim().toLowerCase())}
              onClick={() => { change((l) => [...l, { type, name: name.trim(), q: name.trim(), pics: [], credit: "" }]); setName(""); }}>{label}</button>
          ))}
        </div>
      )}
      {err && <p className="text-sm font-bold text-accent">⚠️ {err}</p>}
      <button type="button" className="btn-brand py-2 disabled:opacity-40" disabled={busy || up >= 0 || left > 0 || (canAdd && !items.some((g) => (g.pics || []).length))} onClick={onDone}>
        {left > 0 ? `Add or skip ${left} more` : doneLabel}</button>
    </div>
  );
}
