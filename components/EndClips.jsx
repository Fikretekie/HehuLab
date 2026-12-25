"use client";

import { useState } from "react";
import { uploadOwnClip, VIDEO_ACCEPT } from "./studioApi";

// 📼🔔 Dec 24 (Fik): my own intro / outro VIDEO (YouTubers already have one) and the small Subscribe graphic.
// Used in the Editor (every video kind, new videos and edits); the Easy chat asks the same things as questions.
function OwnClip({ part, value, onChange, saved }) {
  const intro = part === "intro";
  const [ok, setOk] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [pct, setPct] = useState(0);
  const pick = async (f) => {
    if (!f) return;
    setBusy(true); setErr(""); setPct(0);
    try { onChange(await uploadOwnClip(f, setPct)); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  return (
    <div className="rounded-xl border-2 border-line p-3">
      <p className="text-sm font-bold">{intro ? "📼 My own intro video" : "📼 My own outro video"}</p>
      {value ? (
        <div className="mt-2">
          {value.play && <video src={value.play} controls preload="metadata" className="aspect-video w-full rounded-lg bg-black" />}
          <p className="mt-1 truncate text-xs text-muted">✅ {value.name || "my video"} · {value.seconds} s{value.cut ? ` · it is ${value.cut} s long, so we use its first minute` : ""}</p>
          <button type="button" className="mt-1 text-sm font-extrabold text-accent" onClick={() => onChange(null)}>Not on this video</button>
        </div>
      ) : (
        <>
          {saved?.key && <button type="button" className="btn-brand mt-2 block py-1.5 text-sm" onClick={() => onChange(saved)}>✅ Use my same {part} ({saved.seconds} s)</button>}
          <label className="mt-2 flex items-start gap-2 text-xs font-bold">
            <input type="checkbox" checked={ok} onChange={(e) => { setOk(e.target.checked); setErr(""); }} /> I made this video, or I have the rights to use it
          </label>
          <label className={`btn-line mt-2 inline-block py-1.5 text-sm ${ok && !busy ? "cursor-pointer" : "opacity-60"}`}
            onClick={(e) => { if (!ok) { e.preventDefault(); setErr("First tick the box above: I made this video, or I have the rights."); } }}>
            {busy ? `⏳ Uploading ${pct}%` : "⬆️ Upload (up to 1 minute, 1 GB)"}
            <input type="file" accept={VIDEO_ACCEPT} className="hidden" disabled={!ok || busy}
              onChange={(e) => { pick(e.target.files[0]); e.target.value = ""; }} />
          </label>
        </>
      )}
      {err && <p className="mt-1 text-xs font-bold text-accent">⚠️ {err}</p>}
    </div>
  );
}

export default function EndClips({ intro, outro, setIntro, setOutro, bell, setBell, channel, saved = {} }) {
  return (
    <div className="mt-5 grid gap-3 border-t-2 border-line pt-4">
      <p className="font-extrabold">📼 Your own intro and outro video <span className="text-sm font-semibold text-muted">(plays first / last, with its own sound · free)</span></p>
      <div className="grid gap-2 md:grid-cols-2">
        <OwnClip part="intro" value={intro} onChange={setIntro} saved={saved.intro} />
        <OwnClip part="outro" value={outro} onChange={setOutro} saved={saved.outro} />
      </div>
      <label className="flex items-start gap-2 text-sm font-bold">
        <input type="checkbox" className="mt-1" checked={bell} onChange={(e) => setBell(e.target.checked)} />
        <span>🔔 Small “Subscribe” graphic <span className="font-semibold text-muted">(once, about 6 seconds, near the start — never on a sad scene · free{channel ? ` · shows “${channel}”` : " · write your channel name above to show it"})</span></span>
      </label>
    </div>
  );
}
