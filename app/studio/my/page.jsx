"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import SiteHeader from "../../../components/SiteHeader";
import { PRICES, money, cardFee, profitOf, signed, myJobs, getMe, signedIn, payAgain, musicList, changeMusic, MUSIC_FOLDERS, jobAgain } from "../../../components/studioApi";
import PictureViewer from "../../../components/PictureViewer";
import { PlayButton } from "../../../components/MusicChooser";

// 🎞️ My videos (Fik, Dec 7): every order on my account, from any computer — status, progress and downloads.
// Stripe sends people back here after paying (?paid=<job>) or when they stop (?cancelled=<job>).

// 🎞️ Dec 29: Fik's own design (table, tabs, search, downloads that open under the row) + 👁️ every picture and film can be seen before it is downloaded.

const PER_PAGE = 5;
const STATUS = {
  awaiting_payment: { text: "Waiting for payment", tone: "bg-line/60 text-ink" },
  queued: { text: "In line", tone: "bg-brand/15 text-brand" },
  running: { text: "Being made", tone: "bg-brand/15 text-brand" },
  done: { text: "✓ Ready", tone: "bg-good-soft text-good" },
  failed: { text: "Didn't work", tone: "bg-accent-soft text-accent" },
};
const PATHS = {
  play: <path d="m8 5 11 7-11 7z" />,
  down: <path d="M12 4v11m0 0 4.5-4.5M12 15l-4.5-4.5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />,
  eye: <><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z" /><circle cx="12" cy="12" r="3" /></>,
  open: <path d="M7 17 17 7M9 7h8v8" />,
  edit: <path d="m4 20 1-4L16 5l3 3L8 19z" />,
  music: <><path d="M9 18V6l10-2v12" /><circle cx="6.5" cy="18" r="2.5" /><circle cx="16.5" cy="16" r="2.5" /></>,
  mic: <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></>,
  film: <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M8 4v16M16 4v16M3 9h5M3 15h5M16 9h5M16 15h5" /></>,
  clap: <><path d="M4 10h16v10H4zM4 10l-.6-3.6L19 3.5l.6 3.4L4 10M8.5 5.5 11 8.6M13.5 4.6 16 7.7" /></>,
  horn: <><path d="M4 10v4l3 .5L17 19V5L7 9.5zM8 15l1.5 5H12l-1.2-4.2M20 10v4" /></>,
  paper: <><path d="M5 4h12v16H7a2 2 0 0 1-2-2zM17 9h3v9a2 2 0 0 1-2 2M8 8h6M8 12h6M8 16h4" /></>,
  brush: <path d="M20 4 10 14m-1 0a4 4 0 0 0-4 4c0 1-1 2-2 2 3 1 9 1 9-3a3 3 0 0 0-3-3zM20 4l-7 11-3-2z" />,
  search: <><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4.5 4.5" /></>,
  file: <path d="M6 3h8l4 4v14H6zM14 3v4h4" />,
};
const Icon = ({ name, className = "h-4 w-4" }) => <svg viewBox="0 0 24 24" className={`${className} shrink-0`} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{PATHS[name]}</svg>;
const LOOK = { // the small colored square of each kind
  voice: ["mic", "bg-emerald-400/15 text-emerald-300"], ad: ["horn", "bg-orange-400/15 text-orange-300"], docu: ["film", "bg-sky-400/15 text-sky-300"],
  movie: ["clap", "bg-violet-400/15 text-violet-300"], series: ["clap", "bg-violet-400/15 text-violet-300"], news: ["paper", "bg-rose-400/15 text-rose-300"], anim: ["brush", "bg-pink-400/15 text-pink-300"],
};
const kindId = (j) => (j.kind === "voice" ? "voice" : j.style);
const isAudio = (j) => kindId(j) === "voice" || kindId(j) === "audiobook";
const mainFile = (j) => j.downloads?.find((d) => /\.(mp4|mp3)$/.test(d.name));
const btn = "inline-flex items-center justify-center gap-2 rounded-lg border border-line bg-soft/60 px-3 py-2 text-sm font-bold hover:border-brand hover:text-brand";
const link = "inline-flex items-center gap-1.5 rounded-lg px-2 py-2 text-sm font-semibold hover:text-brand";

function when(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return `${d.toLocaleDateString(undefined, { month: "short", day: "numeric" })} · ${d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}`;
}

// ▶ a film or a sound, big, before it is downloaded
function Player({ file, close }) {
  useEffect(() => {
    const key = (e) => e.key === "Escape" && close();
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  return (
    <div role="dialog" aria-modal="true" aria-label={file.title} className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/90 p-4" onClick={close}>
      <div className="w-full max-w-5xl" onClick={(e) => e.stopPropagation()}>
        <div className="mb-3 flex items-center justify-between gap-4">
          <p className="min-w-0 truncate font-geez text-lg font-bold">{file.title} <span className="font-body text-sm font-semibold text-muted">· {file.name}</span></p>
          <button type="button" autoFocus className={btn} onClick={close}>✕ Close</button>
        </div>
        {/\.mp3$/.test(file.name) ? <audio controls autoPlay src={file.play || file.url} className="w-full" />
          : <video controls autoPlay playsInline src={file.play || file.url} className="mx-auto max-h-[72vh] w-full rounded-2xl bg-black" />}
        <p className="mt-4 text-center"><a href={file.url} download className="btn-brand rounded-lg py-2.5"><Icon name="down" /> Download {file.name}</a></p>
      </div>
    </div>
  );
}

// one file: tap the picture / 👁️ / ▶ to see it, tap the arrow to download it
function FileChip({ d, see }) {
  const pic = /\.(jpg|png)$/.test(d.name), plays = /\.(mp4|mp3)$/.test(d.name);
  if (!pic && !plays) return <a href={d.url} download className={btn}><Icon name="down" /> {d.name}</a>;
  return (
    <span className="inline-flex items-stretch overflow-hidden rounded-lg border border-line bg-soft/60 text-sm font-bold">
      <button type="button" onClick={see} aria-label={`Look at ${d.name}`} title={pic ? "See it big before you download it" : "Play it before you download it"} className="group flex items-center gap-2 px-2.5 py-2 hover:text-brand">
        {pic && <img src={d.play || d.url} alt="" loading="lazy" className="h-9 w-16 rounded object-cover" />}
        <span className={pic ? "text-brand" : ""}><Icon name={pic ? "eye" : "play"} className="h-[18px] w-[18px]" /></span>{d.name}
      </button>
      <a href={d.url} download aria-label={`Download ${d.name}`} title="Download" className="flex items-center border-l border-line px-3 hover:bg-brand/15 hover:text-brand"><Icon name="down" /></a>
    </span>
  );
}

export default function MyVideos() {
  const [me, setMe] = useState(null);
  const [jobs, setJobs] = useState(null);
  const [error, setError] = useState("");
  const [againBusy, setAgainBusy] = useState(""); // 🔁 which video is being started again
  const [banner, setBanner] = useState(null);
  const [logged, setLogged] = useState(true);
  const [open, setOpen] = useState(undefined); // the row whose downloads are open (undefined = the newest finished one)
  const [player, setPlayer] = useState(null); // ▶ {title, name, url, play}
  const [pics, setPics] = useState(null); // 👁️ {list, at}
  const [more, setMore] = useState(null); // the row whose ⋯ menu is open
  const [tab, setTab] = useState("all");
  const [find, setFind] = useState("");
  const [sort, setSort] = useState("new");
  const [page, setPage] = useState(0);
  const fresh = useRef(0); // links live 2 hours: keep them while the page checks a running video, so pictures don't blink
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
        const keep = Date.now() - fresh.current < 3600000;
        if (!keep) fresh.current = Date.now();
        setJobs((old) => j.jobs.map((x) => {
          const was = keep && (old || []).find((o) => o.id === x.id);
          return was && was.downloads?.length && was.downloads.map((d) => d.name).join() === (x.downloads || []).map((d) => d.name).join() ? { ...x, downloads: was.downloads } : x;
        }));
        setError("");
        const mid = qs.get("music");
        if (mid && j.jobs.some((x) => x.id === mid && x.can_change_music)) setRemix((r) => {
          if (r) return r;
          setPage(Math.floor(j.jobs.findIndex((x) => x.id === mid) / PER_PAGE)); // (it can be on a later page)
          setOpen(mid);
          return { id: mid, choice: "auto", volume: "low" };
        });
        // keep checking while something is still being made
        const busy = j.jobs.some((x) => ["queued", "running"].includes(x.status)) || (qs.get("paid") && j.jobs.some((x) => x.status === "awaiting_payment"));
        if (busy) setTimeout(load, window.__studioPollMs || 10000);
      } catch (e) {
        if (!stop) { setError(e.message); setTimeout(load, 15000); } // a short lost connection: try again
      }
    };
    load();
    return () => {
      stop = true;
    };
  }, []);

  const words = find.trim().toLowerCase();
  const label = (j) => (PRICES[kindId(j)] || PRICES.news).label;
  const list = (jobs || []).filter((j) => tab === "all" || (tab === "audio") === isAudio(j))
    .filter((j) => !words || `${j.title} ${label(j)} ${j.id}`.toLowerCase().includes(words));
  if (sort === "old") list.reverse();
  if (sort === "title") list.sort((x, y) => (x.title || label(x)).localeCompare(y.title || label(y)));
  const pages = Math.max(1, Math.ceil(list.length / PER_PAGE)), at = Math.min(page, pages - 1);
  const shown = list.slice(at * PER_PAGE, (at + 1) * PER_PAGE);
  const openId = open === undefined ? shown.find((j) => j.status === "done" && !isAudio(j))?.id : open;
  const see = (j, d) => {
    const title = j.title || label(j);
    if (!/\.(jpg|png)$/.test(d.name)) return setPlayer({ ...d, title });
    return setPics({ at: d.name, list: j.downloads.filter((x) => /\.(jpg|png)$/.test(x.name)).map((x) => ({ n: x.name, url: x.play || x.url, dl: x.url, label: x.name.replace(/^thumb_(\d)\.jpg$/, "Thumbnail $1") })) });
  };
  const music = (j) => { setMore(null); setRemix(remix?.id === j.id ? null : { id: j.id, choice: "auto", volume: "low" }); };
  const cols = "lg:grid lg:grid-cols-[minmax(0,1fr)_9rem_6.5rem_9.5rem_21rem] lg:items-center lg:gap-3";

  return (
    <div className="library min-h-screen bg-soft">
      <SiteHeader area="studio" quiet="/studio/my/" />
      <main>
        <div className="wrap py-6">
          <section className="library-hero relative mb-7 flex flex-wrap items-center justify-between gap-5 overflow-hidden rounded-2xl border border-line px-6 py-7 sm:px-8">
            <div className="relative">
              <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-brand"><Icon name="film" /> Studio / Library</p>
              <h1 className="mt-2 font-library text-4xl font-bold sm:text-5xl">My videos</h1>
              <p className="mt-2 text-ink/80">Watch, edit, and download your Studio projects.</p>
              {me && (me.payments === "test" || (me.status === "waiting" && !me.can_order)) && (
                <p className="mt-1 text-sm text-muted">{me.status === "waiting" && !me.can_order && "⏳ on the waiting list "}{me.payments === "test" && "💳 test payments"}</p>
              )}
            </div>
            <svg viewBox="0 0 220 92" className="pointer-events-none absolute right-72 hidden h-[80%] text-brand/30 lg:block" fill="none" stroke="currentColor" aria-hidden="true">
              <rect x="1" y="1" width="218" height="90" rx="10" /><rect x="11" y="10" width="198" height="72" rx="5" />
              <path d="M17 17h186M17 75h186" strokeWidth="4" strokeDasharray="5 5" /><path d="M11 24h198M11 68h198M68 24v44M144 24v44" />
              <circle cx="106" cy="46" r="14" /><path d="m102 40 10 6-10 6z" />
            </svg>
            <Link href="/studio/create/" className="btn-brand relative rounded-lg px-5 py-3"><span aria-hidden="true">＋</span> Make a new video</Link>
          </section>

          {banner && <div className={`mb-6 rounded-xl border border-line bg-panel p-5 font-bold ${banner.good ? "text-good" : ""}`}>{banner.text}</div>}
          {error && <div className="mb-6 rounded-xl border border-accent bg-accent-soft p-4 font-bold text-accent">⚠️ {error}</div>}

          {!logged && (
            <div className="rounded-xl border border-line bg-panel p-10 text-center text-lg">
              👤 Please <Link href="/studio/login/" className="font-extrabold text-brand">log in</Link> to see your videos.
              New here? <Link href="/studio/signup/" className="font-extrabold text-brand">Make a free account</Link>.
            </div>
          )}

          {me && me.status === "waiting" && !me.can_order && (
            <div className="mb-6 rounded-xl border border-line bg-panel p-5">
              <p className="text-lg font-bold">⏳ You are on the waiting list</p>
              <p className="text-muted">The Studio is in beta. We will email you when your account can make videos. Meanwhile, try the <Link href="/studio/try/" className="font-bold text-brand">free preview</Link>.</p>
            </div>
          )}

          {logged && (
            <>
              <div className="mb-3 flex flex-wrap items-end justify-between gap-4">
                <div>
                  <h2 className="font-library text-2xl font-bold">Projects</h2>
                  <p className="text-sm text-muted">Your videos and audio, organized in one place.</p>
                </div>
                <div className="flex w-full flex-wrap gap-2 sm:w-auto">
                  <label className="flex min-w-0 flex-1 items-center gap-2.5 rounded-lg border border-line bg-panel px-3.5 focus-within:border-brand sm:w-60">
                    <Icon name="search" className="h-4 w-4 text-muted" />
                    <input type="search" value={find} onChange={(e) => { setFind(e.target.value); setPage(0); }} placeholder="Search projects" aria-label="Search projects" className="w-full min-w-0 bg-transparent py-2.5 text-sm text-ink outline-none placeholder:text-muted" />
                  </label>
                  <select value={sort} onChange={(e) => { setSort(e.target.value); setPage(0); }} aria-label="Order of the list" className="rounded-lg border border-line bg-panel px-3 py-2.5 text-sm font-bold text-ink">
                    <option value="new">Newest first</option><option value="old">Oldest first</option><option value="title">Title A–Z</option>
                  </select>
                </div>
              </div>

              <div className="rounded-xl border border-line bg-panel">
                <div className="flex gap-1 border-b border-line p-3">
                  {[["all", "All projects"], ["video", "Videos"], ["audio", "Audio"]].map(([id, name]) => (
                    <button key={id} type="button" aria-pressed={tab === id} onClick={() => { setTab(id); setPage(0); setOpen(undefined); }}
                      className={`rounded-lg border px-3.5 py-2 text-sm font-bold ${tab === id ? "border-brand/40 bg-brand/15 text-brand" : "border-transparent hover:text-brand"}`}>{name}</button>
                  ))}
                </div>
                <div className={`hidden border-b border-line bg-ink/[0.03] px-5 py-2.5 text-xs font-bold uppercase tracking-[0.1em] text-muted ${cols}`}>
                  <span>Project</span><span>Created</span><span>Cost</span><span>Status</span><span>Actions</span>
                </div>

                {jobs === null && !error && <p className="p-8 text-muted">Loading your videos…</p>}
                {jobs && jobs.length === 0 && <p className="p-10 text-center text-lg text-muted">No videos yet. Your first one is a few clicks away! 🎬</p>}
                {jobs && jobs.length > 0 && list.length === 0 && (
                  <p className="p-10 text-center text-muted">Nothing found. <button type="button" className="font-bold text-brand" onClick={() => { setFind(""); setTab("all"); }}>Show all projects</button></p>
                )}

                {shown.map((j) => {
                  const st = STATUS[j.status] || STATUS.queued;
                  const [icon, tone] = LOOK[kindId(j)] || LOOK.movie;
                  const media = mainFile(j), busy = ["queued", "running"].includes(j.status), done = j.status === "done", files = j.downloads || [];
                  const isOpen = openId === j.id && done && files.length > 1;
                  const canEdit = done && j.kind !== "voice" && (j.can_edit || j.can_change_music), canMusic = done && j.can_change_music && tracks.length > 0;
                  const cost = j.cost_real_usd ?? j.cost_usd;
                  return (
                    <div key={j.id} data-job={j.id} className="border-b border-line">
                      <div className={`grid gap-3 px-5 py-4 ${isOpen ? "bg-ink/[0.04]" : ""} ${cols}`}>
                        <div className="flex min-w-0 items-center gap-3.5">
                          <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-lg ${tone}`}><Icon name={icon} className="h-5 w-5" /></span>
                          <div className="min-w-0">
                            <Link href={`/studio/video/?id=${j.id}`} className="line-clamp-2 font-geez font-bold hover:text-brand">{j.title || label(j)}</Link>
                            <p className="truncate text-xs text-muted">{label(j)} · #{j.id}</p>
                          </div>
                        </div>
                        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 lg:contents">
                        <p className="text-sm text-ink/85">{when(j.created)}</p>
                        <div className="text-sm text-ink/85">
                          {j.price_usd ? money(j.price_usd) : "–"}
                          {cost != null && ( // 👑 owner only
                            <p className="text-xs text-muted" title={j.price_usd ? `Customer price ${money(j.price_usd)} − our cost ${money(cost)} − card fee ${money(cardFee(j.price_usd))} = profit ${signed(profitOf(j.price_usd, cost))}` : ""}>
                              👑 cost {money(cost)}{j.price_usd ? <><br />profit {signed(profitOf(j.price_usd, cost))}</> : ""}</p>
                          )}
                        </div>
                        <p><span className={`inline-block rounded-full px-3 py-1 text-xs font-bold ${st.tone}`}>{st.text}</span></p>
                        </div>
                        <div className="relative flex flex-wrap items-center gap-x-1 gap-y-1.5 lg:flex-nowrap">
                          {done && media && <button type="button" className={btn} onClick={() => see(j, media)}><Icon name={isAudio(j) ? "mic" : "play"} /> {/\.mp3$/.test(media.name) ? "Listen" : "Watch"}</button>}
                          <Link href={`/studio/video/?id=${j.id}`} className={busy ? btn : link}>{busy ? "Watch progress" : "Open"} <Icon name="open" className="h-3.5 w-3.5" /></Link>
                          {done && files.length === 1 && <a href={files[0].url} download className={btn}><Icon name="down" /> Download</a>}
                          {done && files.length > 1 && (
                            <button type="button" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : j.id)} className={`${btn} ${isOpen ? "!border-brand/50 !bg-brand/15 text-brand" : ""}`}><Icon name="down" /> Downloads <span aria-hidden="true" className={`text-xs ${isOpen ? "rotate-180" : ""}`}>▾</span></button>
                          )}
                          {(canEdit || canMusic) && (
                            <span className="lg:relative" onKeyDown={(e) => e.key === "Escape" && setMore(null)}>
                              <button type="button" aria-label="More" aria-haspopup="true" aria-expanded={more === j.id} onClick={() => setMore(more === j.id ? null : j.id)} className="rounded-lg px-2.5 py-2 font-extrabold hover:text-brand">⋯</button>
                              {more === j.id && <button type="button" tabIndex={-1} aria-label="Close the menu" className="fixed inset-0 z-30 cursor-default" onClick={() => setMore(null)} />}
                              {more === j.id && (
                                <span className="absolute right-0 z-40 mt-1 block w-44 rounded-xl border border-line bg-panel p-1.5 shadow-2xl">
                                  {canEdit && <Link href={`/studio/create/?edit=${j.id}`} className={`${link} w-full`}><Icon name="edit" /> Edit</Link>}
                                  {canMusic && <button type="button" className={`${link} w-full`} onClick={() => music(j)}><Icon name="music" /> Change music</button>}
                                </span>
                              )}
                            </span>
                          )}
                        </div>
                      </div>

                      {busy && (
                        <div className="px-5 pb-4 sm:pl-[5.25rem]">
                          <div className="h-2 overflow-hidden rounded-full bg-soft"><div className="h-full rounded-full bg-brand transition-all" style={{ width: `${Math.max(4, j.progress || 0)}%` }} /></div>
                          <p className="mt-1.5 text-sm text-muted">{Math.round(j.progress || 0)}% · {j.message}</p>
                        </div>
                      )}
                      {j.status === "failed" && (
                        <div className="flex flex-wrap items-center gap-3 px-5 pb-4 sm:pl-[5.25rem]">
                          <p className="text-sm text-muted">{j.message}</p>
                          <button type="button" className="btn-brand rounded-lg px-4 py-2 text-sm" disabled={againBusy === j.id} onClick={async () => { // ⏳ Dec 19: show it started at once
                            setAgainBusy(j.id);
                            try { await jobAgain(j.id); window.location.reload(); } catch (e) { setError(e.message); setAgainBusy(""); } }}>
                            {againBusy === j.id ? "⏳ Starting your video…" : "🔁 Try again · no new payment"}</button>
                        </div>
                      )}
                      {j.status === "awaiting_payment" && (
                        <div className="px-5 pb-4 sm:pl-[5.25rem]">
                          <button type="button" className="btn-brand rounded-lg px-4 py-2 text-sm" onClick={async () => {
                            try { const r = await payAgain(j.id); if (r.checkout_url) window.location.href = r.checkout_url; else window.location.reload(); } catch (e) { setError(e.message); }
                          }}>💳 Pay and make it{j.price_usd ? ` · ${money(j.price_usd)}` : ""}</button>
                        </div>
                      )}

                      {isOpen && (
                        <div className="border-t border-line px-5 py-4 sm:pl-[5.25rem]">
                          <div className="flex flex-wrap items-start justify-between gap-3">
                            <div>
                              <p className="font-bold">Project downloads</p>
                              <p className="text-sm text-muted">Tap a file to see it first. The arrow downloads it.</p>
                            </div>
                            <div className="flex gap-3">
                              {canEdit && <Link href={`/studio/create/?edit=${j.id}`} className={link}><Icon name="edit" /> Edit</Link>}
                              {canMusic && <button type="button" className={link} onClick={() => music(j)}><Icon name="music" /> Change music</button>}
                            </div>
                          </div>
                          <div className="mt-3 flex flex-wrap gap-2.5">{files.map((d) => <FileChip key={d.name} d={d} see={() => see(j, d)} />)}</div>
                        </div>
                      )}
                      {remix?.id === j.id && (
                    <div className="mx-5 mb-5 grid gap-3 rounded-xl border border-line bg-soft p-4 sm:ml-[5.25rem]">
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
                    </div>
                  );
                })}

                {list.length > 0 && (
                  <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-3 text-sm">
                    <span className="text-muted">Showing {at * PER_PAGE + 1}–{at * PER_PAGE + shown.length} of {list.length}</span>
                    {pages > 1 && (
                      <span className="flex items-center gap-1.5">
                        {at > 0 && <button type="button" className={btn} onClick={() => { setPage(at - 1); setOpen(undefined); }}>‹ Back</button>}
                        <span className="rounded-lg border border-brand/40 bg-brand/15 px-3 py-2 font-bold text-brand">{at + 1}</span>
                        {at < pages - 1 && <button type="button" className={btn} onClick={() => { setPage(at + 1); setOpen(undefined); }}>Next ›</button>}
                      </span>
                    )}
                  </div>
                )}
              </div>
              {jobs && jobs.length > 0 && <p className="mt-4 flex flex-wrap justify-between gap-2 text-xs text-muted"><span>ⓘ Download links refresh each time you open this page.</span><span>Made with AI</span></p>}
            </>
          )}
        </div>
      </main>
      {player && <Player file={player} close={() => setPlayer(null)} />}
      {pics && <PictureViewer pictures={pics.list} at={pics.at} setAt={(n) => setPics(n === null ? null : { ...pics, at: n })} />}
    </div>
  );
}
