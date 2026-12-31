"use client";
import { useRef } from "react";
import { thumbName } from "./studioApi";

// 📣 Dec 31 (Fik: "the thumbnail and the short video first, so that we can start advertising while the real video is building")
// Shown above the progress card, on the Make screen and on the video's own page.
export default function EarlyShort({ job }) {
  const kept = useRef({}); // the page asks for news every 5 seconds and gets new links: the first ones stay, or the video would start again each time
  if (!job?.early_ready) return null;
  const files = (job.downloads || []).map((d) => {
    const k = `${job.id}/${d.name}`, old = kept.current[k];
    if (!old || Date.now() - old.at > 100 * 60000) kept.current[k] = { at: Date.now(), d };
    return kept.current[k].d;
  });
  const thumbs = files.filter((d) => /^thumb_\d(_\w+)?\.jpg$/.test(d.name)), short = files.find((d) => d.name === "short.mp4");
  if (!thumbs.length && !short) return null;
  return (
    <section data-early className="card mb-4 border-2 border-sun p-4">
      <h2 className="text-xl font-bold">📣 {short ? "Start advertising now" : "Your thumbnails are ready"}</h2>
      <p className="mt-1 text-muted">{short ? "Your Short is ready. It ends with “Coming soon”. When the film is ready you get a new one that says “Watch the full video”." : "Your Short comes next, then the film."}</p>
      <div className="mt-3 flex flex-wrap items-start gap-4">
        {short && (
          <div className="w-40 shrink-0">
            <video controls playsInline preload="metadata" src={(short.play || short.url) + "#t=1.5"} className="w-full rounded-xl bg-black" style={{ aspectRatio: "9 / 16" }} />
            <a href={short.url} download className="btn-brand mt-2 block text-center">⬇️ Download</a>
          </div>
        )}
        <div className="grid min-w-[220px] flex-1 grid-cols-2 gap-2 md:grid-cols-3">
          {thumbs.map((d) => (
            <a key={d.name} href={d.url} download aria-label={`Download ${d.name}`} className="block">
              <img src={d.play || d.url} alt={thumbName(d.name)} className="w-full rounded-lg" />
              <span className="text-sm text-muted">⬇️ {thumbName(d.name)}</span>
            </a>
          ))}
        </div>
      </div>
    </section>
  );
}
