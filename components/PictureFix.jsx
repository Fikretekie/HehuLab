"use client";

import { useEffect, useState } from "react";

// ✏️ Dec 25 (Fik, RSF test: "there should be an edit image from Google or upload in the FINAL pictures too"): the one box to
// change a picture — say what is wrong (our AI draws it again), 🔍 Google, 📋 paste (Ctrl+V works) or ⬆️ upload. It opens from every
// picture: the Easy chat's "Your video", the big viewer, the Editor's pictures and every scene card.
const WRONG = [["🙂 Wrong face", "the people's faces are wrong — they must look like the people of the story's real place"],
  ["🚫 Remove a person", "remove the person who does not belong in this scene: "], ["🏞️ Wrong place", "the place is wrong — it must look like the real place in the story"],
  ["👕 Wrong clothes", "the clothes and uniforms are wrong — they must fit the story's real people and time"], ["✋ Strange hands or pose", "the hands and the poses look strange — make them natural"]];

// ⏳ Dec 25 (Fik): the loading ON the picture while its new version is drawn (the old picture stays under it)
export function PictureLoading({ words = "Drawing the new picture…" }) {
  return (
    <span role="status" className="absolute inset-0 z-10 flex flex-col items-center justify-center gap-2 bg-black/65 p-1 text-center text-sm font-extrabold text-white">
      <span className="h-8 w-8 animate-spin rounded-full border-4 border-sun border-t-transparent" />{words}
    </span>
  );
}

export default function PictureFix({ n, q, onWords, onOwn, onDone, price }) {
  const [what, setWhat] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const own = async (file) => {
    if (!file) return;
    if (!String(file.type || "").startsWith("image/")) return setErr("This file is not a picture. Please use a JPG, PNG or WEBP picture.");
    setBusy(true); setErr("");
    try { await onOwn(n, file); onDone?.(); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  useEffect(() => { // Ctrl+V anywhere while this box is open
    const paste = (e) => {
      const f = [...(e.clipboardData?.files || [])].find((x) => x.type.startsWith("image/"));
      if (f) { e.preventDefault(); own(f); }
    };
    window.addEventListener("paste", paste);
    return () => window.removeEventListener("paste", paste);
  });
  const words = async () => {
    if (!what.trim()) return setErr("Write what is wrong first, or tap one of the buttons.");
    setBusy(true); setErr("");
    try { await onWords(n, what.trim()); onDone?.(); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  return (
    <div className="rounded-2xl border-2 border-sun bg-white p-4 text-left text-ink" onClick={(e) => e.stopPropagation()}>
      <p className="text-lg font-extrabold">✏️ Change the picture of scene {n}</p>
      <p className="mt-3 text-sm font-extrabold">1. Use your own picture <span className="font-semibold text-muted">(free)</span></p>
      <div className="mt-2 flex flex-wrap gap-2">
        <a className="btn-line py-2 text-sm" target="_blank" rel="noreferrer" href={`https://www.google.com/search?udm=2&q=${encodeURIComponent(q || "")}`}>🔍 Find it on Google</a>
        <button type="button" className="btn-line py-2 text-sm" disabled={busy} onClick={async () => {
          try {
            for (const it of await navigator.clipboard.read()) {
              const t = it.types.find((x) => x.startsWith("image/"));
              if (t) return own(new File([await it.getType(t)], "paste.png", { type: t }));
            }
            setErr("No picture copied yet. On Google: click a picture, right-click it → Copy image, then come back and press 📋 Paste.");
          } catch (e) { setErr("Your browser blocked the button. Press Ctrl + V instead, or use ⬆️ Upload."); }
        }}>📋 Paste the picture</button>
        <label className="btn-line cursor-pointer py-2 text-sm">⬆️ Upload a picture
          <input type="file" accept="image/*" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; own(f); }} /></label>
      </div>
      <p className="mt-1 text-xs text-muted">It is shown in your video, so use only a picture you have the right to use.</p>
      <p className="mt-4 text-sm font-extrabold">2. Or our AI draws it again {price && <span className="font-semibold text-muted">({price})</span>}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        {WRONG.map(([label, why]) => <button key={label} type="button" className={`rounded-full border-2 px-3 py-1 text-sm font-bold ${what.startsWith(why) ? "border-sun bg-sun/20" : "border-line hover:border-sun"}`} onClick={() => { setWhat(why); setErr(""); }}>{label}</button>)}
      </div>
      <div className="mt-2 flex flex-wrap gap-2">
        <input className="input min-w-[220px] flex-1 py-2" maxLength={300} value={what} placeholder="What is wrong? Any language, e.g. remove the man with the microphone"
          onChange={(e) => { setWhat(e.target.value); setErr(""); }} onKeyDown={(e) => e.key === "Enter" && !busy && words()} />
        <button type="button" className="btn-brand py-2" disabled={busy} onClick={words}>{busy ? "⏳ Working…" : "🎨 Draw it again"}</button>
      </div>
      {err && <p role="alert" className="mt-3 rounded-xl border-2 border-accent bg-accent/15 px-3 py-2 text-sm font-extrabold text-accent">⚠️ {err}</p>}
    </div>
  );
}
