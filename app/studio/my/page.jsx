"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import SiteHeader from "../../../components/SiteHeader";
import { PRICES, money, myJobs, getMe, signedIn, payAgain, musicList, changeMusic, MUSIC_FOLDERS, jobAgain } from "../../../components/studioApi";
import { PlayButton } from "../../../components/MusicChooser";

// 🎞️ My videos (Fik, Dec 7): every order on my account, from any computer — status, progress and downloads.
// Stripe sends people back here after paying (?paid=<job>) or when they stop (?cancelled=<job>).

const STATUS = {
  awaiting_payment: { icon: "💳", text: "Waiting for payment", tone: "text-muted" },
  queued: { icon: "⏳", text: "In line", tone: "text-brand" },
  running: { icon: "⚙️", text: "Being made", tone: "text-brand" },
  done: { icon: "✅", text: "Ready", tone: "text-good" },
  failed: { icon: "😕", text: "Didn't work", tone: "text-accent" },
};

function when(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
}

export default function MyVideos() {
  const [me, setMe] = useState(null);
  const [jobs, setJobs] = useState(null);
  const [error, setError] = useState("");
  const [againBusy, setAgainBusy] = useState(""); // 🔁 which video is being started again
  const [banner, setBanner] = useState(null);
  const [logged, setLogged] = useState(true);
  const [open, setOpen] = useState(null); // the job whose video is shown
  const [tracks, setTracks] = useState([]); // 🎵 for "Change music"
  const [remix, setRemix] = useState(null); // {id, choice: "auto" | "" | trackId, volume}
  useEffect(() => { if (signedIn()) musicList().then((r) => setTracks(r.tracks || [])); }, []);
  const sendRemix = async () => {
    const { id, choice, volume } = remix;
    try {
      await changeMusic(id, choice === "" ? null : choice === "auto" ? { mode: "auto", volume, songs: remix.songs ?? 3 } : { id: choice, volume });
      setRemix(null);
      setBanner({ good: true, text: "🎵 A new version with the new music is being made (about a minute). It shows at the top." });
      setTimeout(() => window.location.reload(), 1500);
    } catch (e) { setError(e.message); }
  };

  useEffect(() => {
    const qs = new URLSearchParams(window.location.search);
    if (qs.get("paid")) setBanner({ good: true, text: "🎉 Thank you! Your payment went through. Your order is in line — this page updates by itself." });
    if (qs.get("cancelled")) setBanner({ good: false, text: "The payment was stopped, so nothing was charged. You can pay again below whenever you like." });
    if (!signedIn()) {
      setLogged(false);
      return;
    }
    let stop = false;
    const load = async () => {
      try {
        const [m, j] = await Promise.all([getMe(), myJobs()]);
        if (stop) return;
        setMe(m);
        setJobs(j.jobs);
        setError("");
        const mid = qs.get("music");
        if (mid && j.jobs.some((x) => x.id === mid && x.can_change_music)) setRemix((r) => r || { id: mid, choice: "auto", volume: "low" });
        // keep checking while something is still being made
        const busy = j.jobs.some((x) => ["queued", "running"].includes(x.status)) || (qs.get("paid") && j.jobs.some((x) => x.status === "awaiting_payment"));
        if (busy) setTimeout(load, window.__studioPollMs || 10000);
      } catch (e) {
        if (!stop) setError(e.message);
      }
    };
    load();
    return () => {
      stop = true;
    };
  }, []);

  return (
    <>
      <SiteHeader area="studio" />
      <main className="min-h-screen bg-soft">
        <div className="mx-auto max-w-5xl px-6 py-10">
          <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1 className="text-4xl font-bold">🎞️ My videos</h1>
              {me && (
                <p className="mt-2 text-lg text-muted">
                  {me.name}{me.email ? ` · ${me.email}` : ""}
                  {me.status === "waiting" && !me.can_order && " · ⏳ on the waiting list"}
                  {me.payments === "test" && " · 💳 test payments"}
                </p>
              )}
            </div>
            <Link href="/studio/create/" className="btn-brand">✨ Make a new video</Link>
          </div>

          {banner && <div className={`card mb-6 p-5 text-lg font-bold ${banner.good ? "text-good" : ""}`}>{banner.text}</div>}
          {error && <div className="card mb-6 p-4 font-bold text-accent">⚠️ {error}</div>}

          {!logged && (
            <div className="card p-10 text-center text-lg">
              👤 Please <Link href="/studio/login/" className="font-extrabold text-brand">log in</Link> to see your videos.
              New here? <Link href="/studio/signup/" className="font-extrabold text-brand">Make a free account</Link>.
            </div>
          )}

          {me && me.status === "waiting" && !me.can_order && (
            <div className="card mb-6 p-5">
              <p className="text-lg font-bold">⏳ You are on the waiting list</p>
              <p className="text-muted">The Studio is in beta. We will email you when your account can make videos. Meanwhile, try the <Link href="/studio/try/" className="font-bold text-brand">free preview</Link>.</p>
            </div>
          )}

          {logged && jobs === null && !error && <p className="text-muted">Loading your videos…</p>}
          {jobs && jobs.length === 0 && (
            <div className="card p-10 text-center text-lg text-muted">No videos yet. Your first one is a few clicks away! 🎬</div>
          )}

          <div className="grid gap-4">
            {(jobs || []).map((j) => {
              const st = STATUS[j.status] || STATUS.queued;
              const kind = PRICES[j.kind === "voice" ? "voice" : j.style] || PRICES.news;
              const media = j.downloads?.find((d) => /\.(mp4|mp3)$/.test(d.name));
              return (
                <div key={j.id} className="card p-5">
                  <div className="flex flex-wrap items-center gap-4">
                    <span className="text-3xl">{kind.icon}</span>
                    <div className="min-w-0 flex-1">
                      <Link href={`/studio/video/?id=${j.id}`} className="block truncate text-lg font-extrabold hover:text-brand hover:underline">{j.title || kind.label}</Link>
                      <p className="text-sm text-muted">{kind.label} · {when(j.created)}{j.price_usd ? ` · ${money(j.price_usd)}` : ""} · #{j.id}</p>
                    </div>
                    <span className={`font-extrabold ${st.tone}`}>{st.icon} {st.text}</span>
                    <Link href={`/studio/video/?id=${j.id}`} className="btn-line py-2">{["queued", "running"].includes(j.status) ? "👀 Watch progress" : "Open"}</Link>
                  </div>
                  {["queued", "running"].includes(j.status) && (
                    <div className="mt-3">
                      <div className="h-2.5 overflow-hidden rounded-full bg-soft">
                        <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${Math.max(4, j.progress || 0)}%` }} />
                      </div>
                      <p className="mt-1 text-sm text-muted">{j.message}</p>
                    </div>
                  )}
                  {j.status === "failed" && (
                    <div className="mt-2 flex flex-wrap items-center gap-3">
                      <p className="text-sm text-muted">{j.message}</p>
                      <button className="btn-brand py-2" disabled={againBusy === j.id} onClick={async () => { // ⏳ Dec 19: show it started at once
                        setAgainBusy(j.id);
                        try { await jobAgain(j.id); window.location.reload(); } catch (e) { setError(e.message); setAgainBusy(""); } }}>
                        {againBusy === j.id ? "⏳ Starting your video…" : "🔁 Try again · no new payment"}</button>
                    </div>
                  )}
                  {j.status === "awaiting_payment" && (
                    <button className="btn-brand mt-3 py-2" onClick={async () => {
                      try { const r = await payAgain(j.id); if (r.checkout_url) window.location.href = r.checkout_url; else window.location.reload(); } catch (e) { setError(e.message); }
                    }}>💳 Pay and make it{j.price_usd ? ` · ${money(j.price_usd)}` : ""}</button>
                  )}
                  {j.status === "done" && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {media && (
                        <button className="btn-line py-2" onClick={() => setOpen(open === j.id ? null : j.id)}>
                          {open === j.id ? "Hide" : j.kind === "voice" ? "▶️ Listen" : "▶️ Watch"}
                        </button>
                      )}
                      {j.downloads.map((d) => (
                        <a key={d.name} href={d.url} download className="btn-brand py-2">⬇️ {d.name}</a>
                      ))}
                      {j.kind !== "voice" && (j.can_edit || j.can_change_music) && ( // ✏️ Dec 18 (Fik: "where to edit")
                        <Link href={`/studio/create/?edit=${j.id}`} className="btn-line py-2">✏️ Edit</Link>
                      )}
                      {j.can_change_music && tracks.length > 0 && (
                        <button className="btn-line py-2" onClick={() => setRemix(remix?.id === j.id ? null : { id: j.id, choice: "auto", volume: "low" })}>🎵 Change music</button>
                      )}
                    </div>
                  )}
                  {remix?.id === j.id && (
                    <div className="mt-3 grid gap-3 rounded-2xl bg-soft p-4">
                      <p className="font-extrabold">🎵 New music for this video <span className="text-sm font-semibold text-muted">(free · about a minute · your old version stays)</span></p>
                      <div className="flex flex-wrap gap-2">
                        {[["auto", "🤖 Pick other songs"], ["", "🚫 No music"]].map(([id, name]) => (
                          <button key={id} className={`chip ${remix.choice === id ? "border-brand text-brand" : ""}`} onClick={() => setRemix({ ...remix, choice: id })}>{name}</button>
                        ))}
                      </div>
                      {remix.choice === "auto" && ( // 🎵 Dec 19 (Fik): how many songs, like on Create
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-bold">How many songs:</span>
                          {[[3, "3"], [5, "5"], [0, "Any (with action cues)"]].map(([n, label]) => (
                            <button key={n} className={`chip ${(remix.songs ?? 3) === n ? "border-brand text-brand" : ""}`} onClick={() => setRemix({ ...remix, songs: n })}>{label}</button>
                          ))}
                        </div>
                      )}
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold">or one song:</span>
                        {remix.choice && remix.choice !== "auto" && <PlayButton url={tracks.find((t) => t.id === remix.choice)?.url} />}
                        <select className="input flex-1 py-2" value={remix.choice !== "auto" ? remix.choice : ""} onChange={(e) => setRemix({ ...remix, choice: e.target.value || "auto" })}>
                          <option value="">— choose —</option>
                          {MUSIC_FOLDERS.map((f) => {
                            const list = tracks.filter((t) => t.folders?.[0] === f.id);
                            return list.length ? <optgroup key={f.id} label={f.name}>{list.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}</optgroup> : null;
                          })}
                        </select>
                      </div>
                      {remix.choice !== "" && (
                        <div className="flex gap-4 text-sm font-bold">
                          <label className="flex items-center gap-2"><input type="radio" checked={remix.volume !== "medium"} onChange={() => setRemix({ ...remix, volume: "low" })} /> Soft</label>
                          <label className="flex items-center gap-2"><input type="radio" checked={remix.volume === "medium"} onChange={() => setRemix({ ...remix, volume: "medium" })} /> A bit louder</label>
                        </div>
                      )}
                      <button className="btn-brand w-fit py-2" onClick={sendRemix}>Make it with this music</button>
                    </div>
                  )}
                  {open === j.id && media && (
                    j.kind === "voice"
                      ? <audio controls autoPlay src={media.play || media.url} className="mt-3 w-full" />
                      : <video controls autoPlay src={media.play || media.url} className="mt-3 w-full max-w-3xl rounded-2xl" />
                  )}
                </div>
              );
            })}
          </div>
          {jobs && jobs.length > 0 && <p className="mt-6 text-sm text-muted">Download links are made fresh each time you open this page. Every video is marked “Made with AI”.</p>}
        </div>
      </main>
    </>
  );
}
