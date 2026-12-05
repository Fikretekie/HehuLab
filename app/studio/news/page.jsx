"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import SiteHeader from "../../../components/SiteHeader";

// 📰 HehuLab Studio — News Builder (Fik's flow for his YouTube channel)
// 1. How many news?  2. Your logo  3. Each news: pictures + text (pictures recommended from the text length)
// 4. Intro, outro and an optional break between news  5. Make video (voice + pictures in sync, logo in the corner)
// 6. Preview → Edit (back to any step) or Approve → Download.
// The AI voice service is not connected yet: until then each news can use an uploaded recording (any audio file),
// or plays silently with timing from the text length. The video is made right in the browser (no upload).

const W = 1280;
const H = 720;
const SEC_PER_CHAR = 0.11; // Tigrinya news pace: about 9 letters (syllables) a second
const SEC_PER_PIC = 8; // one picture for about every 8 seconds of reading
const BREAK_SEC = 2.5;
const CARD_SEC = 4;

const VOICES = [
  { id: "studio-b", name: "Studio B · clear newsreader", note: "AI voice (coming soon)" },
  { id: "studio-a", name: "Studio A · lively", note: "AI voice (coming soon)" },
  { id: "own", name: "My own recording", note: "Upload an audio file for each news" },
];

const emptyNews = () => ({ title: "", text: "", pics: [], audio: null, audioSec: 0 });

// How long a text takes to read, and how many pictures fit it.
function readSeconds(text) {
  const letters = (text || "").replace(/\s/g, "").length;
  return Math.max(3, letters * SEC_PER_CHAR);
}
function recommendPics(text) {
  return Math.min(12, Math.max(1, Math.round(readSeconds(text) / SEC_PER_PIC)));
}

function fileToDataUrl(file) {
  return new Promise((ok, bad) => {
    const r = new FileReader();
    r.onload = () => ok(r.result);
    r.onerror = bad;
    r.readAsDataURL(file);
  });
}
function loadImage(src) {
  return new Promise((ok, bad) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = bad;
    i.src = src;
  });
}
function audioSeconds(src) {
  return new Promise((ok) => {
    const a = new Audio();
    a.preload = "metadata";
    a.onloadedmetadata = () => ok(isFinite(a.duration) ? a.duration : 0);
    a.onerror = () => ok(0);
    a.src = src;
  });
}

function Stepper({ steps, at, go }) {
  return (
    <ol className="mt-4 flex flex-wrap gap-2">
      {steps.map((s, i) => (
        <li key={i}>
          <button
            onClick={() => go(i)}
            className={`chip ${i === at ? "bg-brand text-white" : i < at ? "bg-good/20" : ""}`}
            title="Go to this step"
          >
            {i < at ? "✓" : i + 1}. {s}
          </button>
        </li>
      ))}
    </ol>
  );
}

function PicGrid({ pics, onRemove, onMove }) {
  if (!pics.length) return null;
  return (
    <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
      {pics.map((p, i) => (
        <figure key={i} className="relative overflow-hidden rounded-2xl border-2 border-line">
          <img src={p} alt={`picture ${i + 1}`} className="h-28 w-full object-cover" />
          <span className="absolute left-2 top-2 chip bg-panel/80 text-xs">{i + 1}</span>
          <div className="absolute bottom-1 right-1 flex gap-1">
            <button className="chip bg-panel/80 text-xs" disabled={i === 0} onClick={() => onMove(i, -1)} title="Move left">◀</button>
            <button className="chip bg-panel/80 text-xs" disabled={i === pics.length - 1} onClick={() => onMove(i, 1)} title="Move right">▶</button>
            <button className="chip bg-accent text-xs text-white" onClick={() => onRemove(i)} title="Delete">✕</button>
          </div>
        </figure>
      ))}
    </div>
  );
}

export default function NewsBuilder() {
  const [count, setCount] = useState(5);
  const [show, setShow] = useState({ name: "", logo: null, voice: "studio-b", intro: "", outro: "", breaks: true, breakText: "ዜና ይቕጽል" });
  const [news, setNews] = useState(() => Array.from({ length: 5 }, emptyNews));
  const [at, setAt] = useState(0);
  const [video, setVideo] = useState(null); // { url, sec }
  const [making, setMaking] = useState(null); // { pct, what }
  const [approved, setApproved] = useState(false);
  const [error, setError] = useState("");
  const canvas = useRef(null);

  const steps = useMemo(
    () => ["How many news", "Logo & voice", ...Array.from({ length: count }, (_, i) => `News ${i + 1}`), "Intro & breaks", "Make video"],
    [count]
  );
  const last = steps.length - 1;
  const newsIdx = at >= 2 && at < 2 + count ? at - 2 : -1;

  function setCountSafe(n) {
    const c = Math.max(1, Math.min(15, Number(n) || 1));
    setCount(c);
    setNews((cur) => (cur.length >= c ? cur.slice(0, c) : [...cur, ...Array.from({ length: c - cur.length }, emptyNews)]));
  }
  const setItem = (i, patch) => setNews((cur) => cur.map((x, k) => (k === i ? { ...x, ...patch } : x)));
  function go(i) {
    setAt(Math.max(0, Math.min(last, i)));
    setApproved(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function addPics(i, files) {
    const urls = await Promise.all([...files].filter((f) => f.type.startsWith("image/")).map(fileToDataUrl));
    setItem(i, { pics: [...news[i].pics, ...urls] });
  }
  async function addAudio(i, file) {
    if (!file) return;
    const url = await fileToDataUrl(file);
    setItem(i, { audio: url, audioSec: await audioSeconds(url) });
  }

  // ---------- the timeline: intro card → (news, break) × N → outro card ----------
  function timeline() {
    const parts = [];
    if (show.intro.trim() || show.logo) parts.push({ kind: "card", text: show.intro.trim() || show.name, sec: CARD_SEC });
    news.forEach((n, i) => {
      const sec = n.audioSec > 0 ? n.audioSec : readSeconds(n.text);
      parts.push({ kind: "news", i, title: n.title || `News ${i + 1}`, pics: n.pics, audio: n.audio, sec });
      if (show.breaks && i < news.length - 1) parts.push({ kind: "break", text: show.breakText, sec: BREAK_SEC });
    });
    if (show.outro.trim()) parts.push({ kind: "card", text: show.outro.trim(), sec: CARD_SEC });
    return parts;
  }
  const total = timeline().reduce((a, p) => a + p.sec, 0);

  // ---------- make the video in the browser: canvas + audio → MediaRecorder ----------
  async function makeVideo() {
    setError("");
    setApproved(false);
    if (video) URL.revokeObjectURL(video.url);
    setVideo(null);
    const parts = timeline();
    if (!parts.some((p) => p.kind === "news" && p.pics.length)) {
      setError("Add at least one picture to a news first.");
      return;
    }
    setMaking({ pct: 0, what: "Getting the pictures ready…" });
    const logo = show.logo ? await loadImage(show.logo) : null;
    for (const p of parts) if (p.kind === "news") p.imgs = await Promise.all(p.pics.map(loadImage));

    const c = canvas.current;
    const g = c.getContext("2d");
    const ac = new (window.AudioContext || window.webkitAudioContext)();
    const dest = ac.createMediaStreamDestination();
    const stream = new MediaStream([...c.captureStream(30).getVideoTracks(), ...dest.stream.getAudioTracks()]);
    const type = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
    const rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 4_000_000 });
    const chunks = [];
    rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    const done = new Promise((ok) => (rec.onstop = ok));

    const cover = (img, zoom, dx) => {
      const s = Math.max(W / img.width, H / img.height) * zoom;
      const w = img.width * s;
      const h = img.height * s;
      g.drawImage(img, (W - w) / 2 + dx, (H - h) / 2, w, h);
    };
    const drawLogo = (big) => {
      if (!logo) return;
      const h = big ? 220 : 70;
      const w = (logo.width / logo.height) * h;
      if (big) g.drawImage(logo, (W - w) / 2, H / 2 - h - 10, w, h);
      else {
        g.globalAlpha = 0.9;
        g.drawImage(logo, W - w - 28, 24, w, h);
        g.globalAlpha = 1;
      }
    };
    const text = (t, y, size, color = "#fff") => {
      g.font = `800 ${size}px "Noto Sans Ethiopic", "Nunito", sans-serif`;
      g.fillStyle = color;
      g.textAlign = "center";
      const words = String(t || "").split(" ");
      let line = "";
      const lines = [];
      for (const w of words) {
        if (g.measureText(line + w).width > W - 160 && line) {
          lines.push(line.trim());
          line = "";
        }
        line += w + " ";
      }
      lines.push(line.trim());
      lines.forEach((l, k) => g.fillText(l, W / 2, y + k * size * 1.3));
    };

    rec.start(250);
    let elapsed = 0;
    for (const p of parts) {
      let src = null;
      if (p.audio) {
        const buf = await ac.decodeAudioData(await (await fetch(p.audio)).arrayBuffer());
        src = ac.createBufferSource();
        src.buffer = buf;
        src.connect(dest);
        src.connect(ac.destination);
        src.start();
      }
      const t0 = performance.now();
      await new Promise((resolve) => {
        const frame = () => {
          const t = (performance.now() - t0) / 1000;
          const k = Math.min(1, t / p.sec);
          g.fillStyle = "#0b1a33";
          g.fillRect(0, 0, W, H);
          if (p.kind === "card" || p.kind === "break") {
            const grad = g.createLinearGradient(0, 0, W, H);
            grad.addColorStop(0, "#0e2a5c");
            grad.addColorStop(1, "#1760cf");
            g.fillStyle = grad;
            g.fillRect(0, 0, W, H);
            drawLogo(true);
            text(p.text, H / 2 + 70, p.kind === "break" ? 44 : 52);
          } else {
            const n = p.imgs.length || 1;
            const per = p.sec / n;
            const idx = Math.min(n - 1, Math.floor(t / per));
            const local = (t - idx * per) / per;
            if (p.imgs[idx]) cover(p.imgs[idx], 1.04 + 0.06 * local, (idx % 2 ? -1 : 1) * 20 * local); // slow zoom + pan
            // soft fade between pictures
            if (local < 0.08 && idx > 0 && p.imgs[idx - 1]) {
              g.globalAlpha = 1 - local / 0.08;
              cover(p.imgs[idx - 1], 1.1, 0);
              g.globalAlpha = 1;
            }
            // lower third with the news title
            g.fillStyle = "rgba(9,22,48,0.78)";
            g.fillRect(0, H - 120, W, 120);
            g.fillStyle = "#ffc93c";
            g.fillRect(0, H - 120, 14, 120);
            g.font = '800 40px "Noto Sans Ethiopic", "Nunito", sans-serif';
            g.fillStyle = "#fff";
            g.textAlign = "left";
            g.fillText(p.title, 40, H - 52);
            drawLogo(false);
          }
          const done = (elapsed + Math.min(t, p.sec)) / total;
          setMaking({ pct: Math.round(done * 100), what: p.kind === "news" ? `Making ${p.title}…` : "Making the cards…" });
          if (t >= p.sec) resolve();
          else requestAnimationFrame(frame);
        };
        requestAnimationFrame(frame);
      });
      src?.stop();
      elapsed += p.sec;
    }
    rec.stop();
    await done;
    ac.close();
    const blob = new Blob(chunks, { type: "video/webm" });
    setVideo({ url: URL.createObjectURL(blob), sec: Math.round(total) });
    setMaking(null);
  }

  useEffect(() => () => video && URL.revokeObjectURL(video.url), [video]);

  const item = newsIdx >= 0 ? news[newsIdx] : null;
  const rec = item ? recommendPics(item.text) : 0;

  return (
    <>
      <SiteHeader area="studio" />
      <main className="mx-auto max-w-6xl px-6 pb-20 pt-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-3xl font-extrabold">📰 News Builder</h1>
            <p className="text-muted">Your news bulletin for YouTube: logo, pictures, voice and breaks — made into one video.</p>
          </div>
          <Link href="/studio/" className="btn-line">← Studio</Link>
        </div>
        <Stepper steps={steps} at={at} go={go} />

        <section className="card mt-6 p-6">
          {/* 1. how many news */}
          {at === 0 && (
            <div>
              <h2 className="text-2xl font-extrabold">How many news today?</h2>
              <div className="mt-4 flex items-center gap-3">
                <button className="btn-line" onClick={() => setCountSafe(count - 1)}>−</button>
                <input className="input w-24 text-center text-2xl font-extrabold" type="number" min={1} max={15} value={count}
                  onChange={(e) => setCountSafe(e.target.value)} />
                <button className="btn-line" onClick={() => setCountSafe(count + 1)}>+</button>
                <span className="text-muted">news topics (1–15)</span>
              </div>
            </div>
          )}

          {/* 2. logo + voice */}
          {at === 1 && (
            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <h2 className="text-2xl font-extrabold">Your logo</h2>
                <p className="text-muted">It shows in the corner of every news, and big on the intro and breaks.</p>
                <input className="input mt-3" placeholder="Channel name (e.g. Fik News)" value={show.name}
                  onChange={(e) => setShow({ ...show, name: e.target.value })} />
                <label className="btn-line mt-3 cursor-pointer">
                  ⬆️ Upload logo
                  <input type="file" accept="image/*" className="hidden"
                    onChange={async (e) => e.target.files[0] && setShow({ ...show, logo: await fileToDataUrl(e.target.files[0]) })} />
                </label>
                {show.logo && (
                  <div className="mt-3 flex items-center gap-3">
                    <img src={show.logo} alt="logo" className="h-20 rounded-xl border-2 border-line bg-soft p-2" />
                    <button className="chip" onClick={() => setShow({ ...show, logo: null })}>✕ Remove</button>
                  </div>
                )}
              </div>
              <div>
                <h2 className="text-2xl font-extrabold">Voice</h2>
                <div className="mt-3 grid gap-2">
                  {VOICES.map((v) => (
                    <label key={v.id} className={`card flex cursor-pointer items-center gap-3 p-3 ${show.voice === v.id ? "border-brand" : ""}`}>
                      <input type="radio" name="voice" checked={show.voice === v.id} onChange={() => setShow({ ...show, voice: v.id })} />
                      <span>
                        <b>{v.name}</b>
                        <span className="block text-sm text-muted">{v.note}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* 3. each news */}
          {item && (
            <div>
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h2 className="text-2xl font-extrabold">News {newsIdx + 1} of {count}</h2>
                <span className="text-muted">≈ {Math.round(item.audioSec || readSeconds(item.text))} seconds</span>
              </div>
              <input className="input mt-3" placeholder="Title on screen (e.g. ዜና ስፖርት · Sports)" value={item.title}
                onChange={(e) => setItem(newsIdx, { title: e.target.value })} />
              <textarea className="input mt-3 min-h-[140px] font-geez text-lg" placeholder="Paste or type the news text in Tigrinya…"
                value={item.text} onChange={(e) => setItem(newsIdx, { text: e.target.value })} />
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <span className={`chip ${item.pics.length >= rec ? "bg-good/20" : "bg-sun/40"}`}>
                  🖼️ {item.pics.length} picture{item.pics.length === 1 ? "" : "s"} · recommended {rec} for this text
                </span>
                <label className="btn-line cursor-pointer">
                  ⬆️ Add pictures
                  <input type="file" accept="image/*" multiple className="hidden" onChange={(e) => addPics(newsIdx, e.target.files)} />
                </label>
                {show.voice === "own" && (
                  <label className="btn-line cursor-pointer">
                    🎙️ {item.audio ? `Recording (${Math.round(item.audioSec)} s) ✓ — change` : "Upload recording"}
                    <input type="file" accept="audio/*" className="hidden" onChange={(e) => addAudio(newsIdx, e.target.files[0])} />
                  </label>
                )}
              </div>
              <p className="mt-2 text-sm text-muted">
                Pictures show in this order while the news is read, each for about the same time. ◀ ▶ moves a picture, ✕ deletes it.
              </p>
              <PicGrid
                pics={item.pics}
                onRemove={(k) => setItem(newsIdx, { pics: item.pics.filter((_, j) => j !== k) })}
                onMove={(k, d) => {
                  const p = [...item.pics];
                  [p[k], p[k + d]] = [p[k + d], p[k]];
                  setItem(newsIdx, { pics: p });
                }}
              />
            </div>
          )}

          {/* 4. intro, outro, breaks */}
          {at === last - 1 && (
            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <h2 className="text-2xl font-extrabold">Intro & outro</h2>
                <textarea className="input mt-3 min-h-[90px] font-geez" placeholder="Intro (e.g. እንቋዕ ብደሓን መጻእኩም። እዚ ናይ ሎሚ ዜና እዩ።)"
                  value={show.intro} onChange={(e) => setShow({ ...show, intro: e.target.value })} />
                <textarea className="input mt-3 min-h-[90px] font-geez" placeholder="Outro (e.g. ስለ ዝተኸታተልኩምና የቐንየልና። ጽባሕ ንራኸብ።)"
                  value={show.outro} onChange={(e) => setShow({ ...show, outro: e.target.value })} />
              </div>
              <div>
                <h2 className="text-2xl font-extrabold">Breaks</h2>
                <label className="mt-3 flex items-center gap-2">
                  <input type="checkbox" checked={show.breaks} onChange={(e) => setShow({ ...show, breaks: e.target.checked })} />
                  Add a short break (logo + text) between news
                </label>
                {show.breaks && (
                  <input className="input mt-3 font-geez" value={show.breakText} onChange={(e) => setShow({ ...show, breakText: e.target.value })} />
                )}
              </div>
            </div>
          )}

          {/* 5. make, preview, edit or approve */}
          {at === last && (
            <div>
              <h2 className="text-2xl font-extrabold">Make the video</h2>
              <ul className="mt-3 grid gap-1 text-sm">
                {news.map((n, i) => (
                  <li key={i} className="flex flex-wrap items-center gap-2">
                    <button className="chip" onClick={() => go(2 + i)}>✏️ Edit</button>
                    <b>{n.title || `News ${i + 1}`}</b>
                    <span className="text-muted">
                      · {n.pics.length} picture{n.pics.length === 1 ? "" : "s"} · ≈ {Math.round(n.audioSec || readSeconds(n.text))} s
                      {!n.text.trim() && !n.audio && " · ⚠️ no text yet"}
                    </span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-muted">
                Total ≈ {Math.floor(total / 60)} min {Math.round(total % 60)} s.{" "}
                {show.voice !== "own" && "The AI voice is coming soon: until it is connected, the video has the pictures, logo, titles and timing, without sound."}
              </p>
              <div className="mt-4 flex flex-wrap gap-3">
                <button className="btn-brand" onClick={makeVideo} disabled={!!making}>
                  {making ? `${making.pct}% · ${making.what}` : video ? "🔁 Make again" : "🎬 Make video"}
                </button>
              </div>
              {error && <p className="mt-3 font-bold text-accent">{error}</p>}
              <canvas ref={canvas} width={W} height={H} className={making ? "mt-4 w-full rounded-2xl" : "hidden"} />
              {video && !making && (
                <div className="mt-4">
                  <video src={video.url} controls className="w-full rounded-2xl bg-black" />
                  <div className="mt-4 flex flex-wrap gap-3">
                    <button className="btn-line" onClick={() => go(2)}>✏️ Edit (back to the news)</button>
                    {!approved ? (
                      <button className="btn-sun" onClick={() => setApproved(true)}>✅ Approve</button>
                    ) : (
                      <a className="btn-brand" href={video.url} download={`${(show.name || "hehulab-news").replace(/\s+/g, "-")}.webm`}>
                        ⬇️ Download video
                      </a>
                    )}
                  </div>
                  {approved && <p className="mt-2 text-sm text-muted">Approved ✓ — download it, then upload to YouTube (YouTube accepts .webm).</p>}
                </div>
              )}
            </div>
          )}
        </section>

        <div className="mt-6 flex justify-between">
          <button className="btn-line" onClick={() => go(at - 1)} disabled={at === 0}>← Back</button>
          {at < last && <button className="btn-brand" onClick={() => go(at + 1)}>Next →</button>}
        </div>
      </main>
    </>
  );
}
