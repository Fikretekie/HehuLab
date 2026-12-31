"use client";

import { useEffect, useState } from "react";
import EarlyShort from "./EarlyShort";

// ⏳ While the video is made: clear steps with ✓, the time so far, and a plain message if something goes wrong.
const MAKING_STEPS = [
  ["📤", "Uploading your pictures", "a few seconds"],
  ["🖥️", "Starting the studio machine", "up to 10 minutes if it was off"],
  ["🎙️", "Making the voice", "about 2 minutes for each minute of film"],
  ["🎥", "Making the AI motion", "about 5 minutes per moving scene"],
  ["🎬", "Putting it together", "logo, subtitles, music"],
];
const STEP_3D = ["🛠️", "Drawing the 3D films", ""]; // 🛠️ Dec 31: often the longest part, and nobody could see it
function makingStage(job) {
  if (job.status === "uploading" || job.status === "paying") return 0;
  if (job.status === "queued" || !job.status) return 1;
  if (job.status === "done") return 9;
  const p = job.progress || 0, three = job.films_3d > 0;
  if (three && (/^3D film/.test(job.message || "") || (p >= 45 && p < 60))) return 4;
  return p < 25 ? 2 : p < 60 ? 3 : three ? 5 : 4;
}
function liveAgo(t) {
  const s = Math.max(0, Math.floor(Date.now() / 1000 - t));
  return s < 60 ? `${s} s ago` : `${Math.floor(s / 60)} min ago`;
}
export default function MakingCard({ job, onRetry }) {
  const [, tick] = useState(0);
  const [again, setAgain] = useState(false); // ⏳ Dec 19: the Try again button shows that it started
  useEffect(() => { const t = setInterval(() => tick((x) => x + 1), 1000); return () => clearInterval(t); }, []);
  const failed = job.status === "failed", steps = job.films_3d > 0 ? [...MAKING_STEPS.slice(0, 4), [...STEP_3D.slice(0, 2), `${job.films_3d} 3D film${job.films_3d > 1 ? "s" : ""}, about ${Math.max(1, Math.round((job.shots_min || 20) / (job.shots_min > 45 ? 4 : 1)))} min`], MAKING_STEPS[4]] : MAKING_STEPS;
  const stage = makingStage(job);
  const from = job.started || (job.created ? Date.parse(job.created) : 0);
  const secs = from ? Math.max(0, Math.floor((Date.now() - from) / 1000)) : 0;
  const elapsed = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`;
  const left = job.ready_in_minutes > 0 && secs > 0 && ["queued", "running"].includes(job.status) ? Math.round(job.ready_in_minutes + (job.line?.starts_in_min || 0) * (job.status === "queued" ? 1 : 0) - secs / 60) : null; // ⏱️ our estimate, said as an estimate
  if (failed) {
    return (
      <div className="card border-2 border-accent p-6">
        <p className="mb-2 text-xl font-extrabold">😕 This video could not be made</p>
        <p className="mb-3 rounded-xl bg-soft p-3 font-semibold">{job.message || "Something went wrong."}</p>
        <p className="mb-4 text-sm text-muted">Nothing was charged. Your script, pictures and plan are saved — fix the problem above and press Try again.</p>
        {job.owner_error && ( // 👑 owner only (the API hides it from customers): the technical reason, to fix it
          <p className="mb-4 rounded-xl border border-line p-3 font-mono text-xs text-muted">👑 Technical reason: {job.owner_error}</p>
        )}
        <button className="btn-brand" disabled={again} onClick={async () => { setAgain(true); try { await onRetry(); } finally { setAgain(false); } }}>
          {again ? "⏳ Starting your video…" : "🔁 Try again · no new payment"}</button>
        {job.id && <p className="mt-3 text-xs text-muted">Order number (for help): {job.id}</p>}
      </div>
    );
  }
  return (<>
    <EarlyShort job={job} />
    <div className="card p-6">
      <div className="mb-4 flex items-baseline justify-between gap-3">
        <p className="text-xl font-extrabold">⏳ Making your video</p>
        <p className="text-right"><span className="font-display text-2xl font-bold tabular-nums">{elapsed}</span>{left !== null && <span data-time-left className="block text-sm font-bold text-muted">{left > 1 ? `about ${left < 90 ? `${left} min` : `${Math.round(left / 6) / 10} hours`} left` : "almost ready, a little longer than we thought"}</span>}</p>
      </div>
      <ol className="grid gap-2">
        {steps.map(([icon, name, note], i) => (
          <li key={name} className={`flex items-center gap-3 rounded-xl px-3 py-2 ${i === stage ? "bg-soft" : ""} ${i > stage ? "opacity-50" : ""}`}>
            <span className="w-6 text-center text-lg">{i < stage ? "✅" : i === stage ? <span className="inline-block animate-spin">⏳</span> : icon}</span>
            <span className="flex-1 font-bold">{name}</span>
            <span className="text-sm text-muted">{i === stage && job.message && i > 1 ? job.message
              : i === 1 && stage === 1 && job.line?.before > 0 ? `${job.line.before} video${job.line.before > 1 ? "s" : ""} before yours · starts in about ${Math.max(1, job.line.starts_in_min)} min`
              : i === 2 && job.film_seconds > 0 ? (stage > 2 ? "" : `about ${1 + Math.round((job.film_seconds / 60) * 1.8)} minutes for this film`)
              : note}</span>
          </li>
        ))}
      </ol>
      {(job.warnings || []).length > 0 && ( // ⚠️ Dec 19: a warning shows at once (e.g. "AI video could not be installed")
        <div className="mt-4 grid gap-1 rounded-xl border-2 border-sun p-3 text-sm font-bold">
          {job.warnings.slice(-3).map((w, k) => <p key={k}>{w}</p>)}
        </div>
      )}
      {(job.live || []).length > 0 && job.status === "running" && ( // ⏱️ Dec 19 (Fik): what the studio machine is doing right now
        <div className="mt-4 rounded-xl bg-soft p-3">
          <p className="mb-1 flex items-center gap-2 text-xs font-extrabold text-muted">
            <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-good" /> LIVE from the studio machine
            {job.live_at ? <span className="font-semibold">· updated {liveAgo(job.live_at)}</span> : null}
          </p>
          <ul className="grid gap-0.5 text-sm">
            {job.live.slice(-4).map((x, k, arr) => (
              <li key={k} className={k === arr.length - 1 ? "font-bold" : "text-muted"}>{x.m}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-soft">
        <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${Math.max(4, stage === 1 ? 8 : job.progress || 0)}%` }} />
      </div>
      {stage > 1 && <p className="mt-1 text-right text-sm font-bold tabular-nums">{Math.round(job.progress || 0)}%</p>}
      <p className="mt-3 text-sm text-muted">
        {stage === 0 ? "Please keep this page open until the pictures are uploaded."
          : "This page updates by itself. You can close it — we keep making it and email you when it's ready. Find it again in My videos."}
      </p>
    </div>
  </>);
}

