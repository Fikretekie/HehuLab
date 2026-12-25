"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import SiteHeader from "../../../components/SiteHeader";
import MakingCard from "../../../components/MakingCard";
import { PRICES, money, cardFee, profitOf, signed, getJob, signedIn, jobAgain } from "../../../components/studioApi";

// 🎞️ One video's own page (Fik, Dec 9): /studio/video/?id=<order>. Right after "Make" the creator lands here and
// watches it being made, live (every 5 seconds). When it's ready: the player, the downloads and what to do next.

function when(iso) {
  return iso ? new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "";
}

export default function VideoPage() {
  const [id, setId] = useState("");
  const [job, setJob] = useState(null);
  const [error, setError] = useState("");
  const [logged, setLogged] = useState(true);
  const [paid, setPaid] = useState(false);
  const player = useRef(null); // 🎞️ Dec 18: which scene is playing
  const [now, setNow] = useState(0);

  useEffect(() => {
    const jid = new URLSearchParams(window.location.search).get("id") || "";
    setId(jid);
    setPaid(new URLSearchParams(window.location.search).has("paid"));
    if (!signedIn()) return setLogged(false);
    if (!jid) return setError("No video was chosen. Open it from My videos.");
    let stop = false;
    const load = async () => {
      try {
        const st = await getJob(jid);
        if (stop) return;
        setJob(st);
        setError("");
        if (["queued", "running", "awaiting_payment"].includes(st.status)) setTimeout(load, window.__studioPollMs || 5000);
      } catch (e) {
        if (stop) return;
        setError(e.message);
        setTimeout(load, 15000); // a short hiccup: try again
      }
    };
    load();
    return () => { stop = true; };
  }, []);

  const kind = job ? PRICES[job.kind === "voice" ? "voice" : job.style] || PRICES.news : null;
  const media = job?.downloads?.find((d) => /\.mp4$/.test(d.name) && d.name !== "short.mp4") || job?.downloads?.find((d) => /\.mp3$/.test(d.name));
  const thumbs = (job?.downloads || []).filter((d) => /^thumb_\d\.jpg$/.test(d.name));
  const photos = (job?.downloads || []).filter((d) => /\.(jpg|png)$/.test(d.name) && !thumbs.includes(d)); // test pictures, presenter photos
  const sounds = (job?.downloads || []).filter((d) => /\.mp3$/.test(d.name) && d !== media);
  const short = (job?.downloads || []).find((d) => d.name === "short.mp4"); // 📱 Dec 25: the 30-second Short to share
  const making = job && ["queued", "running"].includes(job.status);

  return (
    <>
      <SiteHeader area="studio" />
      <main className="min-h-screen bg-soft">
        <div className="mx-auto max-w-4xl px-6 py-10">
          <Link href="/studio/my/" className="font-bold text-brand">← My videos</Link>
          {!logged && (
            <div className="card mt-6 p-10 text-center text-lg">
              👤 Please <Link href="/studio/login/" className="font-extrabold text-brand">log in</Link> to see this video.
            </div>
          )}
          {job && (
            <div className="mb-6 mt-4">
              <h1 className="text-4xl font-bold">{kind.icon} {job.title || kind.label}</h1>
              <p className="mt-2 text-muted">
                {kind.label} · ordered {when(job.created)}
                {job.scenes ? ` · ${job.scenes} scenes${job.motion ? ` (${job.motion} with AI motion)` : ""}` : ""}
                {job.price_usd ? ` · ${money(job.price_usd)}` : ""} · #{id}
              </p>
              {job.cost_usd !== undefined && job.cost_usd !== null && ( // 👑 owner only: our cost + the profit (Dec 24: the real cost when it is done)
                <p className="mt-1 text-sm font-bold text-muted">
                  👑 {job.cost_real_usd != null ? `real cost ${money(job.cost_real_usd)} (${job.gpu_minutes} GPU minutes + pictures; we guessed ${money(job.cost_usd)})` : `our cost about ${money(job.cost_usd)}`}
                  {job.price_usd ? ` · customer price ${money(job.price_usd)} · card fee ${money(cardFee(job.price_usd))} · profit ${signed(profitOf(job.price_usd, job.cost_real_usd ?? job.cost_usd))}` : ""}
                </p>
              )}
            </div>
          )}
          {paid && <div className="card mb-6 p-5 text-lg font-bold text-good">🎉 Thank you! Your payment went through — your video is being made.</div>}
          {error && <div className="card mt-6 p-4 font-bold text-accent">⚠️ {error}</div>}
          {!job && logged && !error && <p className="mt-6 text-muted">Loading…</p>}

          {(making || job?.status === "failed") && (
            <MakingCard job={job} onRetry={async () => { // 🔁 Dec 19: the same order again (was: start a new video from scratch)
              try { await jobAgain(id); window.location.reload(); } catch (e) { setError(e.message); }
            }} />
          )}

          {job?.status === "awaiting_payment" && (
            <div className="card p-6 text-lg">💳 Waiting for the payment. Finish paying in <Link href="/studio/my/" className="font-bold text-brand">My videos</Link> and it starts right away.</div>
          )}

          {job?.status === "done" && (
            <div className="card p-6">
              <p className="mb-4 text-xl font-extrabold text-good">🎉 It's ready!</p>
              {media && (!/\.mp4$/.test(media.name)
                ? <audio controls src={media.play || media.url} className="w-full" />
                : <video ref={player} controls src={media.play || media.url} className="w-full rounded-2xl bg-black" onTimeUpdate={(e) => setNow(e.currentTarget.currentTime)} />)}
              {media && /\.mp4$/.test(media.name) && (job.scene_list || []).length > 0 && (() => { // 🎞️ Dec 18 (Fik): which scene is this?
                const list = job.scene_list;
                const total = list.filter((x) => x.n).length;
                let cur = list[0];
                for (const x of list) if (x.at <= now + 0.05) cur = x;
                const name = (x) => (x.n ? `Scene ${x.n}` : { title: "🎬 Opening", end: "🏁 Ending", logo: "Intro", sting: "Between stories" }[x.card] || "Card");
                const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
                return (
                  <div className="mt-3">
                    <p className="text-lg font-extrabold">▶️ Now: {name(cur)}{cur.n ? ` of ${total}` : ""} <span className="font-geez text-base font-semibold text-muted">· {cur.text}</span>
                      {cur.n && job.can_edit && <Link href={`/studio/create/?edit=${id}&scene=${cur.n}`} className="ml-3 text-sm font-extrabold text-brand">✏️ Fix this scene</Link>}</p>
                    <details className="mt-2">
                      <summary className="cursor-pointer text-sm font-extrabold text-muted">🎞️ All scenes with their times (click one to jump there)</summary>
                      <div className="mt-2 max-h-80 overflow-y-auto rounded-2xl border-2 border-line">
                        {list.map((x, k) => (
                          <div key={k} className={`flex items-center gap-3 border-b border-line px-3 py-1.5 text-sm ${x === cur ? "bg-soft font-bold" : ""}`}>
                            <button className="w-14 shrink-0 text-left font-mono text-brand" onClick={() => { if (player.current) { player.current.currentTime = x.at + 0.05; player.current.play(); } }}>{mmss(x.at)}</button>
                            <span className="w-28 shrink-0 font-extrabold">{name(x)}</span>
                            <span className="flex-1 truncate font-geez text-muted">{x.text}</span>
                            {x.n && job.can_edit && <Link href={`/studio/create/?edit=${id}&scene=${x.n}`} className="shrink-0 font-extrabold text-brand">✏️ Fix</Link>}
                          </div>
                        ))}
                      </div>
                    </details>
                  </div>
                );
              })()}
              {sounds.map((d) => (  // 🎼 the AI song of this video, training samples …
                <div key={d.name} className="mt-3"><p className="text-sm font-bold">🎧 {d.name}</p><audio controls src={d.play || d.url} className="w-full" /></div>
              ))}
              {/\.mp4$/.test(media?.name || "") && (
                <p className="mt-3 rounded-2xl bg-soft p-3 text-sm">
                  🤖 <b>Made with HehuLab AI.</b> When you upload it to YouTube, TikTok or Facebook, turn on their
                  “AI-generated / altered or synthetic content” label — they ask for it when voices or people are made by AI.
                </p>
              )}
              {photos.length > 0 && (
                <div className="mt-6 grid grid-cols-2 gap-3">
                  {photos.map((d) => (
                    <a key={d.name} href={d.url} download className="block overflow-hidden rounded-xl border-2 border-line hover:border-brand">
                      <img src={d.play || d.url} alt={d.name} className="w-full" />
                      <span className="block p-2 text-center text-sm font-bold">⬇️ {d.name}</span>
                    </a>
                  ))}
                </div>
              )}
              {short && ( // 📱 Dec 25 (Fik): share it on YouTube Shorts, TikTok, Facebook
                <div className="mt-6 flex flex-wrap items-center gap-5 rounded-2xl border-2 border-sun p-4">
                  <video controls playsInline preload="metadata" src={(short.play || short.url) + "#t=1.5"} className="w-44 shrink-0 rounded-xl bg-black" style={{ aspectRatio: "9 / 16" }} />
                  <div className="min-w-[14rem] flex-1">
                    <p className="text-lg font-extrabold">📱 Your 30-second Short — ready to share</p>
                    <p className="mt-1 text-sm text-muted">The strongest moments of your video, upright, for YouTube Shorts, TikTok, Facebook and WhatsApp. It ends with your logo and “watch the full video”.</p>
                    <a href={short.url} download className="btn-brand mt-3 inline-block">⬇️ Download the Short</a>
                    <p className="mt-2 text-xs text-muted">Tip: on YouTube, choose your full video as the Short’s “Related video”.</p>
                  </div>
                </div>
              )}
              {thumbs.length > 0 && (
                <div className="mt-6">
                  <p className="mb-2 text-lg font-extrabold">🖼️ Pick a thumbnail <span className="text-sm font-semibold text-muted">(the picture people see before they press play)</span></p>
                  <div className="grid grid-cols-2 gap-3">
                    {thumbs.map((d) => (
                      <a key={d.name} href={d.url} download className="group block overflow-hidden rounded-xl border-2 border-line hover:border-brand">
                        <img src={d.play || d.url} alt={d.name} className="w-full" />
                        <span className="block p-2 text-center text-sm font-bold">⬇️ Download</span>
                      </a>
                    ))}
                  </div>
                </div>
              )}
              {job.can_edit && ( // ✏️ Dec 18 (Fik: "if the video is not good it should allow us to edit it"): easy to find, before downloading
                <div className="mt-5 rounded-2xl border-2 border-sun p-4">
                  <p className="text-lg font-extrabold">Not happy with a scene? Fix it before you download.</p>
                  <p className="text-sm text-muted">✏️ Edit my video: change a picture (or upload your own), add 🎥 AI video or a camera move (🔍 🔭 ⬅️ ➡️ 🦅), change the words or the music.
                    Only the scenes you change are made again — and paid.</p>
                  <Link href={`/studio/create/?edit=${id}`} className="btn-brand mt-3 inline-block">✏️ Edit my video</Link>
                  {job.quote?.quality !== "4k" && ( // 🎞️ Dec 19 (Fik): quick HD draft first — when it's right, make the final 4K
                    <Link href={`/studio/create/?edit=${id}&uhd=1`} className="btn-line ml-3 mt-3 inline-block">📺 Happy with it? Make the final 4K</Link>
                  )}
                </div>
              )}
              <div className="mt-5 flex flex-wrap gap-3">
                {job.downloads.filter((d) => !thumbs.includes(d) && !photos.includes(d) && d !== short).map((d) => <a key={d.name} href={d.url} download className="btn-brand">⬇️ Download {d.name}</a>)}
                {job.can_edit && <Link href={`/studio/create/?edit=${id}`} className="btn-brand">✏️ Edit my video</Link>}
                {job.can_change_music && <Link href={`/studio/my/?music=${id}`} className="btn-line">🎵 Change music</Link>}
                <Link href="/studio/create/" className="btn-line">✨ Make another</Link>
              </div>
              {job.message && job.message !== "Ready" && <p className="mt-4 text-sm text-muted">ℹ️ {job.message}</p>}
              <p className="mt-4 text-sm text-muted">Download links work for 2 hours — open this page again for fresh ones. Every video is marked “Made with AI”.</p>
            </div>
          )}
        </div>
      </main>
    </>
  );
}
