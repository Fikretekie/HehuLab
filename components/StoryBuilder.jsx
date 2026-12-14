"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import SiteHeader from "./SiteHeader";
import { MINIMUM, createJob, money, presentersList, signedIn, studioConfig, waitForJob } from "./studioApi";

// 🎬 HehuLab Studio — the Story Builder: News, Documentary or Short movie (same steps, different words).
// `free` = the free try (Fik, Dec 5: "demo free play before they start purchasing"): up to 3 parts, 4 pictures each,
// a small "Free demo" mark on the video. Everything is made in the visitor's browser, so a free try costs us nothing.
// 📰 News (Fik's flow for his YouTube channel):
// 1. How many news?  2. Your logo  3. Each news: pictures + text (pictures recommended from the text length)
// 4. Intro, outro and an optional break between news  5. Make video (voice + pictures in sync, logo in the corner)
// 6. Preview → Edit (back to any step) or Approve → Download.
// AI voice (Dec 7): "Studio" / "Studio Lively" send each part's text to the Studio server (studio-server/), which
// returns an MP3 in that voice; it is then used like an uploaded recording. Without the server (or the beta key)
// each part can still use an uploaded recording, or play silently with timing from the text length.
// The video itself is made right in the browser (no upload).

const W = 1280;
const H = 720;
const SEC_PER_CHAR = 0.11; // Tigrinya news pace: about 9 letters (syllables) a second
const SEC_PER_PIC = 8; // one picture for about every 8 seconds of reading
const BREAK_SEC = 2.5;
const CARD_SEC = 4;

const VOICES = [
  { id: "studio-b", name: "Studio · clear newsreader", note: "AI voice · made on the Studio server", card: "studio_same" },
  { id: "studio-a", name: "Studio Lively · warm", note: "AI voice · made on the Studio server", card: "studiolively_same" },
  { id: "own", name: "My own recording", note: "Upload an audio file for each part" },
];

// The words each kind uses. `part` = one news / one chapter / one scene.
export const KINDS = {
  news: {
    icon: "📰", title: "News Builder", what: "Your news bulletin for YouTube: logo, pictures, voice and breaks — made into one video.",
    part: "News", parts: "news", ask: "How many news today?", start: 5, max: 15, breaks: true, breakText: "ዜና ይቕጽል",
    titleHint: "Title on screen (e.g. ዜና ስፖርት · Sports)", textHint: "Paste or type the news text in Tigrinya…",
    intro: "Intro (e.g. እንቋዕ ብደሓን መጻእኩም። እዚ ናይ ሎሚ ዜና እዩ።)", outro: "Outro (e.g. ስለ ዝተኸታተልኩምና የቐንየልና። ጽባሕ ንራኸብ።)",
    nameHint: "Channel name (e.g. Fik News)", look: "title",
  },
  docu: {
    icon: "🎞️", title: "Documentary Builder", what: "Tell the story of a place, a tradition or a person, chapter by chapter.",
    part: "Chapter", parts: "chapters", ask: "How many chapters?", start: 3, max: 12, breaks: true, breakText: "",
    titleHint: "Chapter title (e.g. The old town of Keren)", textHint: "What the narrator says in this chapter…",
    intro: "Film title (shown at the start)", outro: "Ending words (e.g. thanks, sources, your channel)",
    nameHint: "Your name or channel", look: "title",
  },
  movie: {
    icon: "🎬", title: "Short Movie Builder", what: "A short story told scene by scene, with your pictures and the words as subtitles.",
    part: "Scene", parts: "scenes", ask: "How many scenes?", start: 4, max: 12, breaks: false, breakText: "",
    titleHint: "Scene name (only for you, e.g. Haile finds the goat)", textHint: "What happens or what is said in this scene (shown as subtitles)…",
    intro: "Movie title (shown at the start)", outro: "The end card (e.g. ተዛዘመ · The End)",
    nameHint: "Your name or studio", look: "subtitle",
  },
};
export const FREE = { parts: 3, pics: 4 };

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

export default function StoryBuilder({ kind = "news", free = false, onBack = null }) {
  const K = KINDS[kind];
  const maxParts = free ? FREE.parts : K.max;
  const [count, setCount] = useState(Math.min(K.start, maxParts));
  const [show, setShow] = useState({ name: "", logo: null, voice: free ? "none" : "studio-b", intro: "", outro: "", breaks: K.breaks, breakText: K.breakText });
  const [news, setNews] = useState(() => Array.from({ length: Math.min(K.start, maxParts) }, emptyNews));
  const [at, setAt] = useState(0);
  const [video, setVideo] = useState(null); // { url, sec }
  const [making, setMaking] = useState(null); // { pct, what }
  const [approved, setApproved] = useState(false);
  const [error, setError] = useState("");
  const canvas = useRef(null);
  const [aiVoice, setAiVoice] = useState(null); // {done, total, message} while the Studio server makes the voices
  const [serverOk, setServerOk] = useState(false);
  useEffect(() => {
    studioConfig().then((c) => setServerOk(Boolean(c.api)));
  }, []);
  const voiceCard = VOICES.find((v) => v.id === show.voice)?.card;

  const steps = useMemo(
    () => [`How many ${K.parts}`, "Logo & voice", ...Array.from({ length: count }, (_, i) => `${K.part} ${i + 1}`), K.breaks || kind === "news" ? "Intro & breaks" : "Start & end", "Make video"],
    [count]
  );
  const last = steps.length - 1;
  const newsIdx = at >= 2 && at < 2 + count ? at - 2 : -1;

  function setCountSafe(n) {
    const c = Math.max(1, Math.min(maxParts, Number(n) || 1));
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
    let urls = await Promise.all([...files].filter((f) => f.type.startsWith("image/")).map(fileToDataUrl));
    if (free) urls = urls.slice(0, Math.max(0, FREE.pics - news[i].pics.length));
    setItem(i, { pics: [...news[i].pics, ...urls] });
  }
  async function addAudio(i, file) {
    if (!file) return;
    const url = await fileToDataUrl(file);
    setItem(i, { audio: url, audioSec: await audioSeconds(url) });
  }

  // ---------- AI voice: one Studio job per part, all waited for together ----------
  async function makeAiVoices() {
    setError("");
    if (!signedIn()) return setError("Please log in first (Log in, top right) to make the AI voice.");
    const todo = news.map((n, i) => [n, i]).filter(([n]) => n.text.trim());
    if (!todo.length) return setError("Write some text first.");
    try {
      setAiVoice({ done: 0, total: todo.length, message: "Sending the text to the Studio" });
      // one job for all parts (one order, one minimum): voice_1.mp3 … in the same order as the parts
      const { id, checkout_url } = await createJob({ kind: "voice", voice: voiceCard, texts: todo.map(([n]) => n.text), title: show.name });
      if (checkout_url) {
        // payments are on: pay first; the voice files then wait in "My videos"
        setAiVoice({ done: 0, total: todo.length, message: "Opening the secure payment page (Stripe)…" });
        window.location.href = checkout_url;
        return;
      }
      setAiVoice({ done: 0, total: todo.length, message: "Waiting for the studio machine (about 10 minutes the first time)" });
      const st = await waitForJob(id, (x) => x.status === "running" && setAiVoice((v) => ({ ...v, message: x.message })));
      const files = [...(st.downloads || [])].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
      let done = 0;
      for (const [k, f] of files.entries()) {
        if (!todo[k]) break;
        setItem(todo[k][1], { audio: f.url, audioSec: await audioSeconds(f.url) });
        done += 1;
        setAiVoice((v) => ({ ...v, done }));
      }
      setAiVoice((v) => ({ ...v, message: "✅ The AI voice is ready for every part" }));
    } catch (e) {
      setError(e.message);
      setAiVoice(null);
    }
  }

  // ---------- the timeline: intro card → (news, break) × N → outro card ----------
  function timeline() {
    const parts = [];
    if (show.intro.trim() || show.logo) parts.push({ kind: "card", text: show.intro.trim() || show.name, sec: CARD_SEC });
    news.forEach((n, i) => {
      const sec = n.audioSec > 0 ? n.audioSec : readSeconds(n.text);
      parts.push({ kind: "news", i, title: n.title || `${K.part} ${i + 1}`, text: n.text, pics: n.pics, audio: n.audio, sec });
      if (show.breaks && i < news.length - 1) {
        // documentaries: the break names the next chapter
        const next = news[i + 1];
        const t = kind === "docu" ? `${K.part} ${i + 2}${next.title ? ": " + next.title : ""}` : show.breakText;
        parts.push({ kind: "break", text: t, sec: BREAK_SEC });
      }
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
      setError(`Add at least one picture to a ${K.part.toLowerCase()} first.`);
      return;
    }
    setMaking({ pct: 0, what: "Getting the pictures ready…" });
    const logo = show.logo ? await loadImage(show.logo) : null;
    for (const p of parts) if (p.kind === "news") p.imgs = await Promise.all(p.pics.map(loadImage));

    const c = canvas.current;
    const g = c.getContext("2d");
    // A sound track only when there is a recording: an empty one can make some browsers record nothing.
    const hasAudio = parts.some((p) => p.audio);
    const ac = hasAudio ? new (window.AudioContext || window.webkitAudioContext)() : null;
    const dest = ac ? ac.createMediaStreamDestination() : null;
    const stream = new MediaStream([...c.captureStream(30).getVideoTracks(), ...(dest ? dest.stream.getAudioTracks() : [])]);
    const type = (hasAudio ? ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"] : ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"])
      .find((t) => MediaRecorder.isTypeSupported(t));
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
      if (p.audio && ac) {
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
            if (K.look === "subtitle") {
              // movies: the words show as subtitles, a part at a time
              const words = String(p.text || "").split(/\s+/).filter(Boolean);
              if (words.length) {
                const chunk = 8;
                const pieces = Math.ceil(words.length / chunk);
                const piece = Math.min(pieces - 1, Math.floor(k * pieces));
                const line = words.slice(piece * chunk, piece * chunk + chunk).join(" ");
                g.font = '700 38px "Noto Sans Ethiopic", "Nunito", sans-serif';
                const w = g.measureText(line).width + 48;
                g.fillStyle = "rgba(0,0,0,0.6)";
                g.fillRect((W - w) / 2, H - 112, w, 62);
                g.fillStyle = "#fff";
                g.textAlign = "center";
                g.fillText(line, W / 2, H - 68);
              }
            } else {
              // news and documentaries: lower third with the title
              g.fillStyle = "rgba(9,22,48,0.78)";
              g.fillRect(0, H - 120, W, 120);
              g.fillStyle = "#ffc93c";
              g.fillRect(0, H - 120, 14, 120);
              g.font = '800 40px "Noto Sans Ethiopic", "Nunito", sans-serif';
              g.fillStyle = "#fff";
              g.textAlign = "left";
              g.fillText(p.title, 40, H - 52);
            }
            drawLogo(false);
          }
          if (free) {
            // the free try's small mark
            g.font = '800 24px "Nunito", sans-serif';
            g.textAlign = "left";
            g.fillStyle = "rgba(0,0,0,0.45)";
            g.fillRect(20, 20, g.measureText("Free demo · HehuLab Studio").width + 28, 44);
            g.fillStyle = "#ffc93c";
            g.fillText("Free demo · HehuLab Studio", 34, 50);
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
    ac?.close();
    const blob = new Blob(chunks, { type: "video/webm" });
    setVideo({ url: URL.createObjectURL(blob), sec: Math.round(total) });
    setMaking(null);
  }

  useEffect(() => () => video && URL.revokeObjectURL(video.url), [video]);

  const item = newsIdx >= 0 ? news[newsIdx] : null;
  const rec = item ? recommendPics(item.text) : 0;

  const body = (
    <>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-3xl font-extrabold">{K.icon} {K.title}{free && <span className="ml-3 rounded-full bg-good px-3 py-1 align-middle text-sm text-white">Free try</span>}</h1>
            <p className="text-muted">{K.what}</p>
          </div>
          {onBack ? <button className="btn-line" onClick={onBack}>← Pick another</button> : <Link href="/studio/" className="btn-line">← Studio</Link>}
        </div>
        {free && (
          <p className="mt-4 rounded-2xl border-2 border-good/50 bg-good/10 px-4 py-3 text-[15px]">
            🎁 <b>Free, no account, no card.</b> Up to {FREE.parts} {K.parts} with {FREE.pics} pictures each. Your pictures stay on your
            computer: the video is made right here in your browser, with a small “Free demo” mark.
          </p>
        )}
        <Stepper steps={steps} at={at} go={go} />

        <section className="card mt-6 p-6">
          {/* 1. how many news */}
          {at === 0 && (
            <div>
              <h2 className="text-2xl font-extrabold">{K.ask}</h2>
              <div className="mt-4 flex items-center gap-3">
                <button className="btn-line" onClick={() => setCountSafe(count - 1)}>−</button>
                <input className="input w-24 text-center text-2xl font-extrabold" type="number" min={1} max={maxParts} value={count}
                  onChange={(e) => setCountSafe(e.target.value)} />
                <button className="btn-line" onClick={() => setCountSafe(count + 1)}>+</button>
                <span className="text-muted">{K.parts} (1–{maxParts}){free && " · free try"}</span>
              </div>
            </div>
          )}

          {/* 2. logo + voice */}
          {at === 1 && (
            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <h2 className="text-2xl font-extrabold">Your logo</h2>
                <p className="text-muted">It shows in the corner of every {K.part.toLowerCase()}, and big on the start and end cards.</p>
                <input className="input mt-3" placeholder={K.nameHint} value={show.name}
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
              {kind === "news" && <NewsPresenters free={free} />}
              <div>
                <h2 className="text-2xl font-extrabold">Voice</h2>
                <div className="mt-3 grid gap-2">
                  {(free ? [{ id: "none", name: "No voice (pictures + words)", note: "Free try: the AI voice comes with a paid video" }, VOICES[2]] : VOICES).map((v) => (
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
                <h2 className="text-2xl font-extrabold">{K.part} {newsIdx + 1} of {count}</h2>
                <span className="text-muted">≈ {Math.round(item.audioSec || readSeconds(item.text))} seconds</span>
              </div>
              <input className="input mt-3" placeholder={K.titleHint} value={item.title}
                onChange={(e) => setItem(newsIdx, { title: e.target.value })} />
              <textarea className="input mt-3 min-h-[140px] font-geez text-lg" placeholder={K.textHint}
                value={item.text} onChange={(e) => setItem(newsIdx, { text: e.target.value })} />
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <span className={`chip ${item.pics.length >= rec ? "bg-good/20" : "bg-sun/40"}`}>
                  🖼️ {item.pics.length} picture{item.pics.length === 1 ? "" : "s"} · recommended {free ? Math.min(rec, FREE.pics) : rec} for this text{free && ` · free try: up to ${FREE.pics}`}
                </span>
                <label className={`btn-line cursor-pointer ${free && item.pics.length >= FREE.pics ? "pointer-events-none opacity-50" : ""}`}>
                  ⬆️ Add pictures
                  <input type="file" accept="image/*" multiple className="hidden" onChange={(e) => { addPics(newsIdx, [...e.target.files]); e.target.value = ""; }} />
                </label>
                {show.voice === "own" && (
                  <label className="btn-line cursor-pointer">
                    🎙️ {item.audio ? `Recording (${Math.round(item.audioSec)} s) ✓ — change` : "Upload recording"}
                    <input type="file" accept="audio/*" className="hidden" onChange={(e) => { addAudio(newsIdx, e.target.files[0]); e.target.value = ""; }} />
                  </label>
                )}
              </div>
              <p className="mt-2 text-sm text-muted">
                Pictures show in this order while the {K.part.toLowerCase()} plays, each for about the same time. ◀ ▶ moves a picture, ✕ deletes it.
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
                <h2 className="text-2xl font-extrabold">Start & end</h2>
                <textarea className="input mt-3 min-h-[90px] font-geez" placeholder={K.intro}
                  value={show.intro} onChange={(e) => setShow({ ...show, intro: e.target.value })} />
                <textarea className="input mt-3 min-h-[90px] font-geez" placeholder={K.outro}
                  value={show.outro} onChange={(e) => setShow({ ...show, outro: e.target.value })} />
              </div>
              <div>
                <h2 className="text-2xl font-extrabold">Breaks</h2>
                {kind === "docu" && <p className="text-muted">Between chapters, a card shows the next chapter's name.</p>}
                <label className="mt-3 flex items-center gap-2">
                  <input type="checkbox" checked={show.breaks} onChange={(e) => setShow({ ...show, breaks: e.target.checked })} />
                  Add a short break (logo + text) between {K.parts}
                </label>
                {show.breaks && kind !== "docu" && (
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
                    <b>{n.title || `${K.part} ${i + 1}`}</b>
                    <span className="text-muted">
                      · {n.pics.length} picture{n.pics.length === 1 ? "" : "s"} · ≈ {Math.round(n.audioSec || readSeconds(n.text))} s
                      {!n.text.trim() && !n.audio && " · ⚠️ no text yet"}
                    </span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-muted">
                Total ≈ {Math.floor(total / 60)} min {Math.round(total % 60)} s.{" "}
                {show.voice !== "own" && free && "Free try: pictures, logo and words, without sound. Add your own recording for sound."}
                {voiceCard && !free && !serverOk && "The Studio server is not connected on this site yet: the video has the pictures, logo, titles and timing, without sound."}
              </p>
              {voiceCard && !free && serverOk && (
                <div className="mt-4 rounded-2xl border-2 border-line p-4">
                  <p className="font-extrabold">🎙️ AI voice</p>
                  <p className="text-sm text-muted">
                    {aiVoice ? `${aiVoice.done} of ${aiVoice.total} ready · ${aiVoice.message}` : "First make the voice for every part, then the video (about 10–15 minutes the first time)."}
                  </p>
                  {!aiVoice && <button className="btn-line mt-3 py-2" onClick={makeAiVoices}>🎙️ Make the AI voice</button>}
                </div>
              )}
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
                    <button className="btn-line" onClick={() => go(2)}>✏️ Edit (back to {K.part.toLowerCase()} 1)</button>
                    {!approved ? (
                      <button className="btn-sun" onClick={() => setApproved(true)}>✅ Approve</button>
                    ) : (
                      <a className="btn-brand" href={video.url} download={`${(show.name || `hehulab-${kind}`).replace(/\s+/g, "-")}${free ? "-free-demo" : ""}.webm`}>
                        ⬇️ Download video
                      </a>
                    )}
                  </div>
                  {approved && <p className="mt-2 text-sm text-muted">Approved ✓ — download it, then upload to YouTube (YouTube accepts .webm).</p>}
                  {free && (
                    <div className="mt-6 rounded-2xl bg-brand p-6 text-white">
                      <p className="text-xl font-extrabold">Like it? Make the full version.</p>
                      <p className="mt-1 text-white/85">No “Free demo” mark, our AI voice in Tigrinya, more {K.parts} and pictures. Pay per minute, from {money(MINIMUM)}.</p>
                      <a href="/studio/info/#prices" className="btn-sun mt-4">See prices →</a>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </section>

        <div className="mt-6 flex justify-between">
          <button className="btn-line" onClick={() => go(at - 1)} disabled={at === 0}>← Back</button>
          {at < last && <button className="btn-brand" onClick={() => go(at + 1)}>Next →</button>}
        </div>
    </>
  );
  if (onBack) return body; // inside another page (the free try)
  return (
    <>
      <SiteHeader area="studio" />
      <main className="mx-auto max-w-6xl px-6 pb-20 pt-8">{body}</main>
    </>
  );
}


// 🎤 Dec 13 (Fik: "where are the presenter girls?"): the AI presenters live in News too. A presenter needs lip sync on
// our GPU, which the Create page makes, so picking one here opens Create → Daily news with her already chosen.
function NewsPresenters({ free }) {
  const [list, setList] = useState([]);
  useEffect(() => { presentersList().then((r) => setList(r.presenters || [])); }, []);
  if (!list.length) return null;
  return (
    <div className="md:col-span-2">
      <h2 className="text-2xl font-extrabold">🎤 AI presenter</h2>
      <p className="mt-1 text-sm text-muted">
        A presenter reads your news on camera, her lips moving with the voice.{" "}
        {free ? "Presenters come with a paid video: sign up to use one." : "Pick one to make this news with her on the Create page."}
      </p>
      <div className="mt-3 grid grid-cols-3 gap-3 sm:grid-cols-5">
        {list.map((pr) => (
          <a key={pr.id} href={free ? "/studio/signup/" : `/studio/create/?kind=news&presenter=${pr.id}`}
            className="overflow-hidden rounded-2xl border-4 border-transparent no-underline hover:border-brand">
            <img src={pr.url} alt={`${pr.name}, AI presenter`} className="aspect-[4/5] w-full object-cover" />
            <span className="block bg-panel px-2 py-1 text-center text-sm font-bold text-ink">{pr.name}</span>
          </a>
        ))}
      </div>
      <p className="mt-2 text-xs text-muted">Our presenters are made by AI — they are not real people. Every video is marked “Made with AI”.</p>
    </div>
  );
}
