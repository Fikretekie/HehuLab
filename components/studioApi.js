// 🎬 HehuLab Studio — talks to the Studio server (studio-server/api/studio_api.py).
// Where the server is: /studio-config.json on the website ({"api": "https://..."}), written by studio_deploy.sh.
// Who is calling: a logged-in account (Cognito login token, see auth.js) — or the owner's private beta key.
// The price rules below are the SAME as the server's (the server has the final word when a job is sent).

export const PRICES = { // times = the price is so many times ALL our costs · perMin = about, from a usual 5-minute video (filled below)
  news: { times: 2, videoShare: 0.1, label: "News", icon: "📰" },
  docu: { times: 2, videoShare: 0.3, label: "Documentary", icon: "🎞️" },
  movie: { times: 2, videoShare: 0.5, label: "Story / movie", icon: "🎬" },
  ad: { times: 2, videoShare: 1, label: "Ad", icon: "📣" },
  anim: { times: 2, videoShare: 1, label: "Animation", icon: "🎨" },
  voice: { times: 2, videoShare: 0, label: "Voice only", icon: "🎙️" },
  series: { times: 2, videoShare: 0.2, label: "Series & seasons", icon: "📺" },
};
// These change when the owner edits prices on the Owner page: loadPrices() reads them from the server.
export let MINIMUM = 5;
export let FAST_EXTRA = 0.15;
export let GPU_RATE = 2.24; // $ per GPU hour, for "our cost"
// 💲 Dec 25 (Fik): price = 2 × (GPU + pictures + text AI + Stripe's fee). The server's numbers replace these (/studio/prices → cost);
// fix = what the last finished videos really cost, compared with our guess. Sales tax comes on top at checkout (Stripe).
export const COST = { idle_min: 3, voice_min: 1.6, picture: 0.0455, text: 0.02, text_base: 0.1, helper_min: 8, clip_min: 5.5, fee_pct: 0.064, fee_usd: 0.3, fix: 1 };
const r4 = (n) => Math.round(n * 10000) / 10000;
const r2 = (n) => Math.round((n + 1e-9) * 100) / 100;
const timesCost = (style) => { const t = PRICES[style || "docu"].times; return t / (1 - t * COST.fee_pct); };
export const pictureCost = () => (COST.picture + COST.text) * COST.fix; // 👑 one AI picture: drawing, redraws, planning and checking
export const clipCostUsd = (rate = GPU_RATE) => (COST.clip_min / 60) * rate * COST.fix;
export const picturePrice = (style) => r4(pictureCost() * timesCost(style));
export const clipPrice = (style, rate = GPU_RATE) => r4(clipCostUsd(rate) * timesCost(style));
// 🛠️ Dec 28: a 3D scene (8 seconds, Blender on our GPU). The same minutes as SHOT_GPU_MIN on the server.
export const SHOT_GPU_MIN = { border: 9, few: 11, many: 15, army: 22, war: 32, map: 24, cars: 16, plane: 18, ship: 18, battle: 24, bridge: 18, train: 18, village: 20, heli: 16, tank: 18, march: 20, model: 12 };
export const shotMin = (shot) => (SHOT_GPU_MIN[(shot.id !== "convoy" && SHOT_GPU_MIN[shot.id]) ? shot.id : shot.size] || SHOT_GPU_MIN.army) * (shot.cam === "clouds" ? 1.7 : 1);
// 🛠️ Dec 31: a 3D film that stands on several scenes is drawn once, so it is paid once (shots_once on the server)
const steady = (x) => (Array.isArray(x) ? x.map(steady) : x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map((k) => [k, steady(x[k])])) : x);
export const shotKey = (shot) => JSON.stringify(steady(shot));
export const shotsOnce = (shots) => [...new Map(shots.filter(Boolean).map((x) => [shotKey(x), x])).values()];
export const shotsWork = (min) => (min > 45 ? min : 0); // 👥 much 3D: other GPU machines draw too (SHOTS_ALONE_MIN on the server)
export const shotCostUsd = (shot, rate = GPU_RATE) => (shotMin(shot) / 60) * rate * COST.fix;
export const shotPrice = (shot, style, rate = GPU_RATE) => r4(shotCostUsd(shot, rate) * timesCost(style));
const helpersFor = (minutes, clips, shotsMin = 0) => { const w = minutes + 4 * clips + shotsWork(shotsMin); return w < 10 ? 0 : w < 18 ? 1 : w < 28 ? 2 : 3; };
const uhdMinutes = (minutes, fast, copy) => 3 + Math.min(minutes * 6, fast ? 15 : 40) + (copy ? 8 : 0);
export const uhdPrice = (style, minutes, fast = false, copy = false) => r2((uhdMinutes(minutes, fast, copy) / 60) * GPU_RATE * COST.fix * timesCost(style)); // 📺 4K for this video
export const ytUhdPrice = (style) => r2((8 / 60) * GPU_RATE * COST.fix * timesCost(style)); // 📺 its YouTube copy in 4K
export const cornerPrice = (style) => r2((15 / 60) * GPU_RATE * COST.fix * timesCost(style)); // 🎤 presenter in the corner, a minute
// a usual 5-minute video of this kind: {cost, price} (price lists and example cards)
export function usual(style) {
  const voice = style === "voice", clips = voice || style === "news" ? 0 : 3;
  const base = (((20 + 5 * (2 + COST.voice_min) + helpersFor(5, clips) * COST.helper_min) / 60) * GPU_RATE + (voice ? 0 : COST.text_base)) * COST.fix;
  return { cost: base + (voice ? 0 : 30 * pictureCost()) + clips * clipCostUsd(),
    price: (base + COST.fee_usd) * timesCost(style) + (voice ? 0 : 30 * picturePrice(style)) + clips * clipPrice(style) };
}
const fillPerMin = () => { for (const k of Object.keys(PRICES)) PRICES[k].perMin = r2(usual(k).price / 5); };
fillPerMin();
// ⭐ monthly plans (Dec 15) — the server's numbers replace these when the page loads
export const PLANS = {
  education: { usd: 13.99, credit: 0, name: "Education", opens: ["education"] },
  creator: { usd: 15, credit: 18, name: "Studio Creator", opens: ["studio"] },
  both: { usd: 24.99, credit: 18, name: "Education + Studio", opens: ["education", "studio"] },
};
export let SIGNUP_OPEN = false; // 🆓 Dec 26: true = a new account can start at once (payments live); false = the owner approves it first
export const CARD_STATEMENT = "LINK.COM* HEHULAB AI"; // 💳 Dec 26: Stripe's Link is the official seller (Managed Payments), so this is what the bank shows
export let PLAN_OFF = 10; // ⭐ Dec 26: a Studio plan = this many % off every video (the server's number replaces it)
// ⭐ Dec 26: Studio credit always counts, the card pays only the rest (the card part is 0 or at least 50 cents) — same rule as the server
export function creditPart(price, credit) {
  const p = Math.round(price * 100), c = Math.round(Math.max(0, credit || 0) * 100);
  return (c >= p ? p : Math.max(0, Math.min(c, p - 50))) / 100;
}
export const buyPlan = (plan) => call("/studio/plan", { method: "POST", body: { plan } });

import { getIdToken, currentUser } from "./auth";

const KEY_STORE = "hehu.studioKey";
const BRAND_STORE = "hehu.studioBrand";

// Each style is read at its own pace (same as the server): documentaries slower, ads faster.
export const STYLE_PACE = { news: 1, docu: 1.12, movie: 1.05, ad: 0.92, voice: 1, anim: 1.05 };
export const STING_SECONDS = 1.5; // the short logo break between news stories

// 🎚️ voice speed the creator picks (Dec 13): slower · normal · faster · fastest
export const SPEEDS = [
  { v: 0.9, label: "🐢 Slower", note: "calm, for stories and teaching" },
  { v: 1.0, label: "Normal", note: "the style's own pace" },
  { v: 1.1, label: "Faster", note: "lively" },
  { v: 1.2, label: "⚡ Fastest", note: "short ads" },
];

export const LENGTH_FIX = { docu: 1.45, movie: 1.4, series: 1.4, anim: 1.3, news: 1.15 }; // ⏱️ Dec 31: how much longer films really get (pauses, music breaths); the server learns it from finished films
export const filmSeconds = (q, style) => Math.round((q?.seconds || 0) * (LENGTH_FIX[style] || 1)); // the length we SAY (the price has its own rule)
export function readSeconds(text, style = "news", speed = 1) {
  const letters = String(text || "").replace(/\s/g, "").length;
  return Math.max(3, (letters * 0.11 * (STYLE_PACE[style] || 1)) / (Number(speed) || 1));
}

// Price and ready time, shown live on every screen. discountPct = the customer's own discount (Owner page).
// 💳 what Stripe keeps of each payment (card 2.9% + 30¢, and 3.5% for handling the sales tax) — nothing on a free video
export const cardFee = (price) => (price > 0 ? Math.round((price * COST.fee_pct + COST.fee_usd) * 100) / 100 : 0);
// 👑 the owner's real profit: price − card fee − our cost (can be below zero: then it is shown as a loss)
export const profitOf = (price, cost) => Math.round((price - cardFee(price) - cost) * 100) / 100;
export const signed = (n) => (n < 0 ? `−$${Math.abs(n).toFixed(2)}` : `$${n.toFixed(2)}`);
export const TOO_LONG_MIN = 600; // ⏳ Dec 24: more than 10 hours of work = stopped before paying (same rule as the server)
export function tooLong(q) {
  if (!q || q.edit || q.readyMinutes <= TOO_LONG_MIN) return "";
  const hours = Math.round(q.readyMinutes / 60);
  const keep = Math.max(1, q.aiVideoScenes - Math.ceil((q.readyMinutes - TOO_LONG_MIN) / 5.5));
  return q.aiVideoScenes > 5
    ? `This video would take about ${hours} hours to make — too long for one video. Use ${keep} AI-video scenes or fewer (the others move with camera moves), or make it as Part 1 and Part 2.`
    : `This video would take about ${hours} hours to make — too long for one video. Please make it as Part 1 and Part 2.`;
}
export function quote(job, discountPct = 0, promo = null) {
  let style = "voice";
  let seconds = 0;
  if (job.kind === "voice") {
    seconds = readSeconds(job.text, "voice", job.speed);
  } else {
    style = job.style || "news";
    for (const sc of job.scenes || []) {
      seconds += Math.max(Number(sc.seconds) || 0, sc.text ? readSeconds(sc.text, style, job.speed) : 0, 3);
    }
    seconds += Number(job.extraSeconds) || 0; // e.g. the stings between news stories
  }
  const minutes = seconds / 60;
  const fast = job.delivery === "fast";
  const nohurry = style !== "voice" && job.delivery === "nohurry"; // 🐢 Dec 26: one machine, no helpers = cheapest
  const uhd = style !== "voice" && job.quality === "4k";
  const minimum = job.minimum ?? MINIMUM; // ✏️ an edit of a finished video: at least $1 (EDIT_MINIMUM)
  // 🎨 Dec 17: every AI-drawn picture (a preview picture, or one the GPU draws) costs AI_PICTURE_PRICE; own photos are free
  // 💰 Dec 19: a picture used again on another scene (same place, other camera move) is drawn — and paid — once
  const aiScenes = style === "voice" ? [] : (job.scenes || []).filter((s) => (s.pic === null || s.pic === undefined) && !s.image
    && !/\/real-/.test(s.pv?.key || "") && (s.pv?.key || (s.draw || "").trim())); // (a real photo or a free real clip is not drawn: free, like on the server)
  const used = new Set(aiScenes.map((s, i) => s.pv?.key || `draw-${i}`)).size + (Number(job.extraDraws) || 0);
  const draws = style === "voice" ? 0 : Math.max(used, Number(job.drawnTotal) || 0); // 🔄 Dec 18: redraws count too
  const aiClips = style === "voice" ? 0 : (job.scenes || []).filter((s) => s.motion).length;
  const shotScenes = style === "voice" ? [] : (job.scenes || []).map((s) => s.footage?.shot).filter(Boolean); // 🛠️ Dec 28: 3D scenes
  const shots = shotsOnce(shotScenes), shotsMin = shots.reduce((n, x) => n + shotMin(x), 0);
  // 💲 all our costs (the same rule as the server's quote)
  let baseMin = 10 + COST.idle_min + minutes * (2 + COST.voice_min);
  const helpers = style !== "voice" && !nohurry ? helpersFor(minutes, aiClips, shotsMin) : 0, helpMin = helpers * COST.helper_min;
  baseMin += helpMin;
  if (job.presenter) baseMin += 5 + (job.presenter.mode === "corner" ? minutes * 15 : 0);
  if (uhd) baseMin += uhdMinutes(minutes, fast, job.youtubeCopy);
  const rate = nohurry && !job.presenter ? COST.slow_rate || GPU_RATE : GPU_RATE; // 🏔️ Dec 26: No hurry films are made on cheaper machines in Oregon
  const baseCost = ((baseMin / 60) * rate + (style === "voice" ? 0 : COST.text_base)) * COST.fix;
  const picturesUsd = r2(draws * picturePrice(style));
  const aiVideoUsd = r2(aiClips * clipPrice(style, rate));
  const shotsUsd = r2(shots.reduce((n, x) => n + shotPrice(x, style, rate), 0));
  const shotsCost = (r) => shots.reduce((n, x) => n + shotCostUsd(x, r), 0);
  let price = r2((baseCost + COST.fee_usd) * timesCost(style) + picturesUsd + aiVideoUsd + shotsUsd);
  if (fast) price = r2(price * (1 + FAST_EXTRA));
  const minimumApplied = price < minimum;
  price = Math.max(minimum, price);
  // 🏔️ Dec 26 (Fik: "is this price correct with Oregon?"): the owner's own film is made in Oregon (test) → what it costs US there; the customer price stays
  // Dec 31 (Fik's rule: Oregon first, both machines on one film; much 3D = Virginia helps, about half of the work). The same as in the server's quote
  const helped = !nohurry && shotsWork(shotsMin) > 0;
  const ownRate = style !== "voice" && job.ownRate > 0 ? (helped ? (job.ownRate + GPU_RATE) / 2 : job.ownRate) : 0;
  const ownHelp = helped ? helpMin : Math.min(helpers, 1) * COST.helper_min;
  let cost = ownRate ? (((baseMin - helpMin + ownHelp) / 60) * ownRate + COST.text_base) * COST.fix + draws * pictureCost() + aiClips * clipCostUsd(ownRate) + shotsCost(ownRate)
    : baseCost + draws * pictureCost() + aiClips * clipCostUsd(rate) + shotsCost(rate);
  // 📺 Dec 19: an edit in 4K sharpens the whole video again — the kept scenes' 4K work is paid too (same as the server)
  if (uhd && job.uhdKeptSeconds) {
    const more = ((uhdMinutes(minutes + job.uhdKeptSeconds / 60, fast) - uhdMinutes(minutes, fast)) / 60) * rate * COST.fix;
    price = r2(price + r2(more * timesCost(style)));
    cost += ownRate ? (more / rate) * ownRate : more;
  }
  const listPrice = price;
  if (discountPct) price = Math.round(price * (1 - Math.min(100, discountPct) / 100) * 100) / 100;
  if (promo?.kind === "percent") price = Math.round(price * (1 - Math.min(100, promo.value) / 100) * 100) / 100;
  if (promo?.kind === "amount") price = Math.max(0, Math.round((price - promo.value) * 100) / 100);
  if (price > 0 && price < 0.5) price = 0.5;
  const clips = style === "voice" ? 0 : (job.scenes || []).filter((s) => s.motion).length;
  // ⏱️ Dec 17 (Lost Goat): a moving clip really took ~5.5 GPU-minutes (not 4)
  let work = 10 + clips * 5.5 + (shotsWork(shotsMin) ? shotsMin / (1 + helpers) : shotsMin) + minutes * 2;
  if (job.presenter) work += 5 + (job.presenter.mode === "corner" ? minutes * 15 : 0);
  if (uhd) work += 3 + Math.min(minutes * 6, fast ? 15 : 40); // 📺 Dec 19: the AI 4K sharpening has a time limit
  if (nohurry) work += minutes * COST.voice_min; // nobody helps with the voice
  return {
    seconds: Math.round(seconds),
    price,
    listPrice,
    discountPct: discountPct || 0,
    promo: promo && ["percent", "amount"].includes(promo.kind) ? promo.code : null,
    oregon: Boolean(ownRate),
    shots3d: shotScenes.length, // 🛠️
    films3d: shots.length, shotsMin,
    shots3dUsd: shotsUsd,
    making: r2(listPrice - picturesUsd - aiVideoUsd - shotsUsd), // 🎙️ voice, music, joining, Stripe's fee: so the lines add up to the price
    cost: r2(cost), // 👑 everything a video costs us, before Stripe's fee
    minimumApplied,
    pictures: draws,
    picturesUsd,
    aiVideoScenes: aiClips,
    aiVideoUsd,
    edit: job.minimum !== undefined, // ✏️ an edit of a finished video
    clips,
    readyMinutes: Math.max(10, Math.round(work)), // 🚀 Fast = first in line + a shorter 4K step
  };
}

export function money(n) {
  return `$${n.toFixed(2).replace(/\.00$/, "")}`;
}

export function minutesText(sec) {
  return sec < 60 ? `${sec} seconds` : `${Math.floor(sec / 60)} min ${sec % 60 ? `${sec % 60} s` : ""}`.trim();
}

// ---------- the beta key and the saved look (brand kit), kept in this browser ----------
function store(name, value) {
  try {
    if (value === undefined) return localStorage.getItem(name);
    if (value === null) localStorage.removeItem(name);
    else localStorage.setItem(name, value);
  } catch {
    return null;
  }
  return value;
}
export const getKey = () => store(KEY_STORE) || "";
export const setKey = (k) => store(KEY_STORE, k ? k.trim() : null);
export function getBrand() {
  try {
    return JSON.parse(store(BRAND_STORE) || "null");
  } catch {
    return null;
  }
}
export const setBrand = (b) => store(BRAND_STORE, b ? JSON.stringify(b) : null);

// ---------- the server ----------
let configPromise = null;
export function studioConfig() {
  if (!configPromise) {
    configPromise = fetch("/studio-config.json", { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : {}))
      .catch(() => ({}))
      .then((c) => ({ api: c.api || process.env.NEXT_PUBLIC_STUDIO_API || "", auth: c.auth || null }));
  }
  return configPromise;
}

async function call(path, { method = "GET", body } = {}) {
  const { api } = await studioConfig();
  if (!api) throw new Error("The Studio server is not connected yet.");
  const headers = { "content-type": "application/json" };
  const token = await getIdToken();
  if (token) headers.authorization = `Bearer ${token}`;
  if (getKey()) headers["x-studio-key"] = getKey();
  const r = await fetch(api + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = await r.json().catch(() => ({}));
  if (r.status === 401) throw new Error("Please log in to use the Studio (Log in, top right).");
  if (!r.ok) {
    const err = new Error(data.error || `The Studio server answered ${r.status}.`);
    err.waiting = Boolean(data.waiting);
    throw err;
  }
  return data;
}

// ✍️ AI writer (Dec 15): idea → {title, scenes:[{text, draw}]} in the chosen language
export const writeScript = (data) => call("/studio/write", { method: "POST", body: data });
// 🎨 Dec 17: picture previews with locked characters (OpenAI) — start, poll, draw one again
export const startPreview = (data) => call("/studio/preview", { method: "POST", body: data });
export const askGuides = (data) => call("/studio/guides", { method: "POST", body: data }); // 📷 Dec 23: "Who are the RSF soldiers? Add a picture"
export const findSamples = (body) => call("/studio/guides/find", { method: "POST", body }); // 🔎 Wikimedia photos to say yes to
export const takeSample = (title) => call("/studio/guides/take", { method: "POST", body: { title } });
export const titleIdeas = (lang, kind, text) => call("/studio/titles", { method: "POST", body: { lang, kind, text: String(text || "").slice(0, 6000) } }); // 📝 3 titles for a pasted story
export const translateLines = (lang, lines) => call("/studio/translate", { method: "POST", body: { lang, lines } }); // 🔤 English subtitles
export const reportGuide = (type, name) => call("/studio/guides/report", { method: "POST", body: { type, name } }); // 📚 👎 a library guide is wrong
export const addGuides = (id, body) => call(`/studio/preview/${id}/guides`, { method: "POST", body }); // {guides} finds the scenes · {redraw: [n]} draws only those
export const getPreview = (id) => call(`/studio/preview/${id}`);
// 🍰💳 Dec 31: the new Easy mode: one box → 3 pictures → pay → all pictures → film
export const guessFilm = (text, lang = "") => call("/studio/guess", { method: "POST", body: { text: String(text || "").slice(0, 6000), lang } }); // {idea, kind, sure, lang, minutes, title}
export const skipPreview = (id, scenes) => call(`/studio/preview/${id}/skip`, { method: "POST", body: { scenes } }); // these show 3D, a clip or an own photo; the drawing starts
export const prepayFilm = (pid, order, check = false) => call("/studio/prepay", { method: "POST", body: { pid, order, ...(check ? { check: true } : {}) } }); // check = only the exact price
export const prepayStop = (pid) => call("/studio/prepay/stop", { method: "POST", body: { pid } });
export const readyIdeas = () => studioConfig().then(({ api }) => (api ? fetch(`${api}/studio/ideas`).then((r) => r.json()) : {})).then((d) => d.ideas || []).catch(() => []); // 🔁 ready-made pictures: free, for every visitor
export const nextIdea = (id, seen) => studioConfig().then(({ api }) => fetch(`${api}/studio/ideas/${id}?seen=${seen.join(",")}`)).then((r) => { if (!r.ok) throw new Error("Please try again."); return r.json(); });
export function deviceId() { // one free set for one computer, also with a new email
  let id = store("hehu-device");
  if (!id) { id = globalThis.crypto?.randomUUID ? crypto.randomUUID() : `d${Date.now()}${Math.random()}`.replace(/\W/g, ""); store("hehu-device", id); }
  return id;
}
export const retryPreview = (id) => call(`/studio/preview/${id}/retry`, { method: "POST", body: {} }); // 🔁 Dec 18
export const approvePreview = (id) => call(`/studio/preview/${id}/approve`, { method: "POST", body: {} }); // ✅ Dec 18: draw the rest
export const startPicFix = (body) => call("/studio/picture/fix", { method: "POST", body }); // 🔄 Dec 18: {key, fix, text, style, look_ref}
export const getPicFix = (id) => call(`/studio/picture/fix/${id}`);
export const similarScenes = (d) => call("/studio/picture/similar", { method: "POST", body: d }); // 🔁 Dec 25: which other pictures may need the same fix
export const findFootage = (body, id) => (id ? call(`/studio/footage/${id}`) : call("/studio/footage", { method: "POST", body })); // 🎞️ Dec 27: free real clips
export const takeFootage = (body, id) => (id ? call(`/studio/footage/take/${id}`) : call("/studio/footage/take", { method: "POST", body }));
export const startCheck = (items) => call("/studio/picture/check", { method: "POST", body: { items } }); // 🔍 Dec 19: check all pictures
export const getCheck = (id) => call(`/studio/picture/check/${id}`);
export const askHehu = (messages, state, chatLang) => call("/studio/hehu", { method: "POST", body: { messages, state, chat_lang: chatLang } }); // 💬 Dec 19
export const startGraphics = (lang, kind, scenes, only = null) => call("/studio/graphics", { method: "POST", body: { lang, kind, scenes, ...(only ? { only } : {}) } }); // 📊 Dec 19
export const getGraphics = (id) => call(`/studio/graphics/${id}`);
// 📊 Dec 19 (📈 Dec 25: + graph, circle): the ready-made screen graphics and the color themes (the worker draws them the same way)
export const GFX_KINDS = [
  { id: "points", icon: "📝", name: "Points", note: "up to 5 short points, one at a time" },
  { id: "count", icon: "🔢", name: "Counting number", note: "1,000,000 → 2,000,000" },
  { id: "line", icon: "📈", name: "Growing graph", note: "a line that climbs year by year" },
  { id: "ring", icon: "⭕", name: "Circle", note: "fills up to a percent" },
  { id: "bar", icon: "📊", name: "Bar chart", note: "compare up to 6 numbers" },
  { id: "timeline", icon: "📅", name: "Timeline", note: "years along a line" },
  { id: "place", icon: "📍", name: "Place + date", note: "where (and when) it happens — top corner" },
  { id: "steps", icon: "🥇", name: "Steps", note: "1, 2, 3 with shiny gold or silver markers" },
  { id: "map", icon: "🗺️", name: "Moving map", note: "a line from place to place, the kilometers count" },
  { id: "quote", icon: "💬", name: "Big quote", note: "words someone said" },
  { id: "lower", icon: "🏷️", name: "Name strip", note: "the TV name tag at the bottom (lower third)" },
];
export const GFX_THEMES = [
  { id: "ocean", name: "🏷️ Auto — your logo's color", main: "#FF3B3B", box: "#102542" }, // Dec 25 (Fik): the logo's color by itself, red without a logo
  { id: "gold", name: "Blue + gold", main: "#FFC93C", box: "#102542" },
  { id: "sunset", name: "Sunset", main: "#FF8A3D", box: "#2B1438" },
  { id: "forest", name: "Green", main: "#7BD389", box: "#0F2A1D" },
  { id: "news", name: "News red", main: "#E63946", box: "#111111" },
  { id: "bright", name: "Colorful", main: "#FF4FA3", box: "#1B1B3A" },
  { id: "clean", name: "Clean white", main: "#FFFFFF", box: "#000000" },
  { id: "custom", name: "My colors", main: "", box: "" },
];
export function gfxSummary(g) {
  if (!g) return "";
  if (g.type === "points") return (g.items || []).map((x) => x.text).join(" · ");
  if (g.type === "count" && g.word && !g.from && !g.to) return `${g.word} ${g.label || ""}`.trim(); // 🔤 "hundreds": the word, big
  if (g.type === "count") return `${Number(g.from || 0).toLocaleString()} → ${Number(g.to || 0).toLocaleString()} ${g.unit || ""} ${g.label ? "· " + g.label : ""}`.trim();
  if (g.type === "line") return `${g.title ? g.title + ": " : ""}${(g.points || []).map((b) => `${b.x} = ${Number(b.y).toLocaleString()}`).join(" → ")} ${g.unit || ""}`.trim();
  if (g.type === "steps") return `${g.title ? g.title + ": " : ""}${(g.items || []).map((x, i) => `${i + 1}. ${x.text}`).join(" · ")}`;
  if (g.type === "map") return `${(g.places || []).map((p) => p.name).join(" → ")}${g.distance ? ` · ${Number(g.distance).toLocaleString()} ${g.unit || "km"}` : ""}`;
  if (g.type === "ring") return `${g.percent}% ${g.label || ""}`.trim();
  if (g.type === "bar") return `${g.title ? g.title + ": " : ""}${(g.bars || []).map((b) => `${b.label} ${Number(b.value).toLocaleString()}`).join(" · ")}`;
  if (g.type === "timeline") return (g.items || []).map((x) => `${x.when} ${x.what}`.trim()).join(" → ");
  if (g.type === "place") return `${g.when ? g.when + " · " : ""}${g.name || ""}${g.sub ? ", " + g.sub : ""}`;
  if (g.type === "quote") return `“${g.text}”${g.who ? " — " + g.who : ""}`;
  if (g.type === "lower") return `${g.name}${g.role ? " · " + g.role : ""}`;
  return "";
}
export const pictureLinks = (keys) => call("/studio/uploads/links", { method: "POST", body: { keys } }); // 💾 Dec 19: saved edits
export const myPictureFixes = () => call("/studio/picture/fixes"); // ♻️ Dec 19
export const findPreview = (title) => call(`/studio/preview/latest?title=${encodeURIComponent(title || "")}`); // 🐞 Dec 18
export const setPreviewCard = (id, item, key) => call(`/studio/preview/${id}/card`, { method: "POST", body: { item, key } }); // 🎭 my own photo as a card
export const redrawPreview = (id, item, draw, fix) => call(`/studio/preview/${id}/redraw`, { method: "POST", body: { item, draw, fix } }); // fix = "what's wrong?" (Dec 18)

// Logged in (or the owner's key)?
export const signedIn = () => Boolean(currentUser() || getKey());
// Our GPU cost for one minute of finished video (same rule as quote(): 2 GPU-minutes a minute + 4 per 5-second AI clip),
// without the ~10-minute start-up (about ${(10 / 60) * GPU_RATE} per order when the GPU was off).
export const costPerMinute = (style) => usual(style).cost / 5;
export const startupCost = () => (10 / 60) * GPU_RATE;

// The owner's prices from the server (so a change on the Owner page shows everywhere).
let pricesPromise = null;
export function loadPrices() {
  if (!pricesPromise) {
    pricesPromise = studioConfig()
      .then(({ api }) => (api ? fetch(api + "/studio/prices").then((r) => r.json()) : null))
      .then((d) => {
        if (!d?.prices) return false;
        for (const [k, v] of Object.entries(d.prices)) if (PRICES[k] && v.times) PRICES[k].times = v.times;
        Object.assign(COST, d.cost || {}); Object.assign(LENGTH_FIX, d.length_fix || {});
        MINIMUM = d.minimum_usd;
        FAST_EXTRA = d.fast_extra;
        PLAN_OFF = d.plan_off ?? PLAN_OFF;
        SIGNUP_OPEN = Boolean(d.signup_open);
        GPU_RATE = d.gpu_rate || GPU_RATE;
        fillPerMin();
        for (const [k, v] of Object.entries(d.plans || {})) if (PLANS[k]) Object.assign(PLANS[k], { usd: v.usd, credit: v.credit });
        return true;
      })
      .catch(() => false);
  }
  return pricesPromise;
}

export const serverReady = async () => Boolean((await studioConfig()).api) && signedIn();

// My account: {name, email, status: waiting|approved|blocked, can_order, payments: off|test|live, brand}
export const getMe = () => call("/studio/me");
export const saveMyLook = (brand) => call("/studio/me", { method: "POST", body: { brand } });
export const myJobs = () => call("/studio/my/jobs");
// 🎁 promo codes. A code typed at sign-up (or from a link ?promo=CODE) waits in this browser until the person
// is logged in, then it goes on their account.
const PROMO_STORE = "hehu.promo";
export async function promoCheck(code) {
  const { api } = await studioConfig();
  if (!api || !code) return { valid: false };
  return fetch(`${api}/studio/promo/check?code=${encodeURIComponent(code.trim())}`).then((r) => r.json()).catch(() => ({ valid: false }));
}
export const promoApply = (code, how = "create") => call("/studio/promo", { method: "POST", body: { code: code.trim(), how } });
export const rememberPromo = (code) => store(PROMO_STORE, code ? code.trim().toUpperCase() : null);
export async function applyRememberedPromo() {
  const code = store(PROMO_STORE);
  if (!code || !currentUser()) return null;
  try {
    const r = await promoApply(code, "signup");
    store(PROMO_STORE, null);
    return r;
  } catch (e) {
    if (!/log in/i.test(e.message)) store(PROMO_STORE, null); // a code that does not work is not tried again
    return null;
  }
}

// 👤 sign-up details (country, what they came for): kept in this browser until the person is logged in
const ABOUT_STORE = "hehu.signupAbout";
export const rememberSignupAbout = (about) => store(ABOUT_STORE, about ? JSON.stringify(about) : null);
export async function applySignupAbout() {
  const raw = store(ABOUT_STORE);
  if (!raw || !currentUser()) return;
  try {
    await call("/studio/me", { method: "POST", body: { about: JSON.parse(raw) } });
    store(ABOUT_STORE, null);
  } catch {}
}

// a good first guess of the country from the computer's time zone (the person can change it)
export function guessCountry() {
  let tz = "";
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch {}
  const map = { "Africa/Asmara": "Eritrea", "Africa/Addis_Ababa": "Ethiopia", "Africa/Mogadishu": "Somalia",
    "Africa/Nairobi": "Kenya", "Africa/Kampala": "Uganda", "Africa/Khartoum": "Sudan", "Africa/Juba": "South Sudan",
    "Africa/Djibouti": "Djibouti", "Africa/Dar_es_Salaam": "Tanzania", "Europe/London": "United Kingdom",
    "Europe/Berlin": "Germany", "Europe/Stockholm": "Sweden", "Europe/Oslo": "Norway", "Europe/Amsterdam": "Netherlands",
    "Europe/Rome": "Italy", "Europe/Zurich": "Switzerland", "Europe/Paris": "France", "Asia/Dubai": "United Arab Emirates",
    "Asia/Riyadh": "Saudi Arabia", "Asia/Jerusalem": "Israel", "Australia/Sydney": "Australia", "Australia/Melbourne": "Australia" };
  if (map[tz]) return map[tz];
  if (/^America\/(Toronto|Vancouver|Edmonton|Winnipeg|Halifax|Regina)/.test(tz)) return "Canada";
  if (/^America\//.test(tz) || /^US\//.test(tz)) return "United States";
  return "";
}
export const COUNTRIES = ["Eritrea", "Ethiopia", "Somalia", "Sudan", "South Sudan", "Djibouti", "Kenya", "Uganda", "Tanzania",
  "United States", "Canada", "United Kingdom", "Germany", "Sweden", "Norway", "Netherlands", "Switzerland", "Italy", "France",
  "Israel", "United Arab Emirates", "Saudi Arabia", "Australia", "Other"];

// ⚙️ Owner page
export const adminGet = (what) => call(`/studio/admin/${what}`);
export const adminPost = (what, data) => call(`/studio/admin/${what}`, { method: "POST", body: data });
// 🎤 our AI presenters (public list with photo links)
export async function presentersList() {
  const { api } = await studioConfig();
  if (!api) return { presenters: [] };
  return fetch(api + "/studio/presenters").then((r) => r.json()).catch(() => ({ presenters: [] }));
}

// 🎙️ AI voices: customers get the approved ones, the owner gets all (new ones marked public: false)
export const voicesList = () => call("/studio/voices").catch(() => ({ voices: [] }));

// 🎵 music library (free, licensed tracks the owner uploaded, in folders)
export const MUSIC_FOLDERS = [
  { id: "intro", name: "🎬 Intro (openings)" }, { id: "news", name: "📰 News" }, { id: "ad", name: "📣 Ads" },
  { id: "docu", name: "🎞️ Documentaries" }, { id: "movie_happy", name: "😊 Movie · happy" }, { id: "movie_sad", name: "😢 Movie · sad" },
  { id: "movie_action", name: "⚡ Movie · action" }, { id: "movie_calm", name: "🌙 Movie · calm" },
  // Dec 17 (Fik): separate openings / endings, news openings / endings, ⚡ special moments, suspense, kids cartoons
  { id: "outro", name: "🏁 Outro (endings)" }, { id: "news_intro", name: "📰 News intro" }, { id: "news_outro", name: "📰 News outro" },
  { id: "moments", name: "⚡ Special moments" }, { id: "movie_suspense", name: "🌑 Movie · suspense" }, { id: "kids", name: "🧒 Kids cartoons" },
];
export const MOOD_NAMES = { happy: "😊 happy", sad: "😢 sad", action: "⚡ action", calm: "🌙 calm", suspense: "🌑 suspense" };
export const musicList = () => call("/studio/music").catch(() => ({ tracks: [] }));
// 📤 Dec 21 (Fik): the customer's OWN songs (private to them; "I own the rights" tick), usable in every music row
export const myMusicList = () => call("/studio/mymusic").catch(() => ({ tracks: [] }));
export async function uploadMyMusic(file, title) {
  const type = ["audio/mpeg", "audio/mp3", "audio/mp4", "audio/x-m4a", "audio/wav", "audio/x-wav"].includes(file.type) ? file.type
    : /\.mp3$/i.test(file.name) ? "audio/mpeg" : /\.m4a$/i.test(file.name) ? "audio/mp4" : /\.wav$/i.test(file.name) ? "audio/wav" : "";
  if (!type) throw new Error("Only MP3, M4A or WAV music.");
  if (file.size > 200 * 1024 * 1024) throw new Error(`Your song is ${fileSize(file.size)}, and the most is 200 MB. Please save it as MP3 — it sounds the same and is much smaller.`);
  const up = await call("/studio/mymusic/upload", { method: "POST", body: { type } });
  await putFile(up.url, file, type);
  const r = await call("/studio/mymusic", { method: "POST", body: { id: up.id, key: up.key, title: title || file.name.replace(/\.[^.]+$/, ""), rights: true } });
  return r.track;
}
export const musicPlan = (style, scenes, ends, seed, songs) => // songs: 3 / 5 / 0 = any (Dec 18)
  call("/studio/music/plan", { method: "POST", body: { style, ends, seed, songs: songs || null, scenes: scenes.map((s) => ({ text: s.text, prompt: s.prompt, seconds: s.seconds, moment: Boolean(s.moment), mood: s.mood || null })) } });
export const makeUpright = (id) => call(`/studio/jobs/${id}/upright`, { method: "POST", body: {} }); // 📱 Dec 25: TikTok / Facebook copy
export const changeMusic = (id, music) => call(`/studio/jobs/${id}/music`, { method: "POST", body: { music } });
export async function musicAdd(file, title, folders, source) {
  const type = file.type || "audio/mpeg";
  const { key, url } = await call("/studio/admin/music/upload", { method: "POST", body: { type } });
  const put = await fetch(url, { method: "PUT", headers: { "content-type": type }, body: file });
  if (!put.ok) throw new Error("The music could not be uploaded. Please try again.");
  return call("/studio/admin/music", { method: "POST", body: { key, title, folders, source } });
}

// 📝 my unfinished video, kept on my account (any computer)
export const getDraftInfo = () => call("/studio/me/draft").catch(() => ({ draft: null, previous: null })); // {draft, previous}
export const saveDraft = (draft) => call("/studio/me/draft", { method: "POST", body: { draft } });
// keep = true: "Start a new one" keeps the old draft so it can be brought back · false: it was ordered
export const clearDraft = (keep = true) => call("/studio/me/draft", { method: "POST", body: { keep } }).catch(() => {});
export const bringBackDraft = () => call("/studio/me/draft", { method: "POST", body: { restore: true } });

// 🔥 start the GPU early while the creator works on Pictures / plan / Make (repeated every 3 minutes)
export const warmGpu = (delivery) => call("/studio/warm", { method: "POST", body: { delivery } }).catch(() => null);

export const payAgain = (id) => call(`/studio/jobs/${id}/pay`, { method: "POST", body: {} });

// A picture (or logo) from a data: URL or File -> uploaded to the Studio bucket -> its key for the job.
// ⬆️ Dec 24 (Fik: "I don't want this to happen to my customers"): a big file goes up with a percent, a lost connection is tried
// 2 more times, and every problem is said in plain words
export const fileSize = (n) => (n >= 1024 ** 3 ? `${(n / 1024 ** 3).toFixed(1)} GB` : `${Math.max(1, Math.round(n / 1024 ** 2))} MB`);
async function putFile(url, file, type, onProgress) {
  for (let k = 0; ; k++) {
    const status = await new Promise((ok) => {
      const x = new XMLHttpRequest();
      x.open("PUT", url);
      x.setRequestHeader("content-type", type);
      x.upload.onprogress = (e) => e.lengthComputable && onProgress?.(Math.min(99, Math.floor((100 * e.loaded) / e.total)));
      x.onload = () => ok(x.status);
      x.onerror = () => ok(0);
      x.onabort = () => ok(0);
      x.send(file);
    });
    if (status >= 200 && status < 300) return;
    if (k >= 2) throw new Error(status ? "The upload was stopped by our server. Please try again." : "The internet connection was lost while uploading. Check your internet, then try again.");
    onProgress?.(0);
    await new Promise((r) => setTimeout(r, 1500 * (k + 1)));
  }
}

// 📼 Dec 24: my own intro / outro video, straight from a video editor (up to 1 GB; longer than 1 minute = its first minute)
// → {key, name, seconds, play, cut}
export const CLIP_MAX_SECONDS = 60;
const VIDEO_TYPES = { mp4: "video/mp4", m4v: "video/mp4", mov: "video/quicktime", webm: "video/webm", mkv: "video/x-matroska", avi: "video/x-msvideo" };
export const VIDEO_ACCEPT = "video/*,.mp4,.m4v,.mov,.webm,.mkv,.avi";
export const isVideoFile = (f) => Boolean(f) && (String(f.type || "").startsWith("video/") || Boolean(VIDEO_TYPES[(/\.([a-z0-9]+)$/i.exec(f.name || "")?.[1] || "").toLowerCase()]));
export async function uploadOwnClip(file, onProgress) {
  const type = VIDEO_TYPES[(/\.([a-z0-9]+)$/i.exec(file.name)?.[1] || "").toLowerCase()] || (Object.values(VIDEO_TYPES).includes(file.type) ? file.type : "");
  if (!type) throw new Error("This file is not a video we can open. Please use MP4, MOV, WEBM, MKV or AVI.");
  if (file.size > 1024 ** 3) throw new Error(`Your video is ${fileSize(file.size)}, and the most is 1 GB. In your video editor, export it again as MP4 (H.264, 1920 × 1080, 16 Mbps) — it looks the same and is about 60 MB.`);
  const seconds = await new Promise((ok) => { // (some browsers can't read a MOV: then the studio machine measures it)
    const v = document.createElement("video");
    const url = URL.createObjectURL(file);
    const done = (n) => { URL.revokeObjectURL(url); ok(n); };
    v.preload = "metadata"; v.onloadedmetadata = () => done(Number.isFinite(v.duration) ? v.duration : 0); v.onerror = () => done(0);
    setTimeout(() => ok(0), 8000);
    v.src = url;
  });
  const up = await call("/studio/uploads", { method: "POST", body: { type, purpose: "clip" } });
  await putFile(up.url, file, type, onProgress);
  return { key: up.key, name: file.name.slice(0, 80), seconds: Math.round(Math.min(CLIP_MAX_SECONDS, seconds || 5) * 10) / 10, play: up.play, rights: true,
    ...(seconds > CLIP_MAX_SECONDS + 0.5 ? { cut: Math.round(seconds) } : {}) };
}

export async function uploadPicture(src, purpose) {
  // 🔁 Dec 12: a picture that is ALREADY in our Studio bucket (a link from a saved draft, my look or the library) is not
  // downloaded and uploaded again: its key is in the link. Downloading it failed in Chrome ("blocked by CORS policy"),
  // because the browser reused the copy it had cached for the <img> preview, which has no CORS header.
  const known = typeof src === "string" && src.match(/^https:\/\/[^/]*amazonaws\.com\/(studio\/(?:uploads|library\/photos)\/[^?]+)/);
  if (known) return decodeURIComponent(known[1]);
  const blob = src instanceof Blob ? src : await (await fetch(src)).blob();
  const type = ["image/jpeg", "image/png", "image/webp"].includes(blob.type) ? blob.type : "image/jpeg";
  const { key, url } = await call("/studio/uploads", { method: "POST", body: purpose ? { type, purpose } : { type } });
  const put = await fetch(url, { method: "PUT", headers: { "content-type": type }, body: blob });
  if (!put.ok) throw new Error("A picture could not be uploaded. Please try again.");
  return key;
}

export const createJob = (job) => call("/studio/jobs", { method: "POST", body: job });
export const getJob = (id) => call(`/studio/jobs/${id}`);
export const getJobForEdit = (id) => call(`/studio/jobs/${id}/edit`); // ✏️ Edit my video (Dec 15)
export const jobAgain = (id) => call(`/studio/jobs/${id}/again`, { method: "POST", body: {} }); // 🔁 Dec 19: a failed video again, no new payment
export const EDIT_MINIMUM = 1;
const SCENE_SAME = ["text", "image", "draw", "motion", "prompt", "seconds", "headline", "gentle", "move", "points", "date", "gfx", "footage", "clock"]; // + Dec 19 screen graphic // + Dec 18 camera move, on-screen points/date
// which scenes of an edit are new or changed (the server reuses the others, and they are not paid again)
export function editChanges(scenes, baseScenes) {
  const TEXTY = ["headline", "draw", "prompt", "text"];
  const norm = (k, v) => { // 🧮 Dec 18: older videos have no move / points / date / gentle — "missing" = "empty" = "off"
    if (Array.isArray(v) && !v.length) return null;
    if (v === undefined || v === null || v === "") return TEXTY.includes(k) ? "" : null;
    if (k === "gentle" && v === false) return null;
    if (k === "footage") return [v.key, v.from || 0, Boolean(v.whole), Boolean(v.sound), v.part || ""]; // 🎞️ (the play link is new every time)
    return v;
  };
  const sig = (sc) => JSON.stringify(SCENE_SAME.map((k) => norm(k, sc[k])));
  const old = {};
  for (const sc of baseScenes || []) old[sig(sc)] = (old[sig(sc)] || 0) + 1;
  return scenes.map((sc, i) => [i, sig(sc)]).filter(([, g]) => (old[g] ? (old[g]--, false) : true)).map(([i]) => i);
}

// ✏️ Dec 30 (Fik's rule: "an edit makes only the part that was touched"): the changed scenes as they are PAID. A picture, an AI clip or a 3D scene that
// this film has already is not made again. The same rules as edit_paid on the server.
export const clockOf = (s) => (/\d/.test(s.clock?.time || "") ? { time: s.clock.time.trim().slice(0, 12), ...((s.clock.label || "").trim() ? { label: s.clock.label.trim().slice(0, 32) } : {}) } : null); // 🕔 Dec 30: the hour on the screen, only when there is a number in it
const clipSig = (sc) => JSON.stringify([sc.image || null, (sc.draw || "").trim(), (sc.prompt || "").trim(), (sc.what_moves || "").trim(), Boolean(sc.gentle)]);
export function editPaid(changed, now, full, base, sameLook = true) {
  const old = base.scenes || [], kept = new Set(sameLook ? base.clips_kept || [] : []);
  const clips = new Set(old.filter((sc, n) => kept.has(n) && sc.motion).map(clipSig)), pics = new Set(old.map((sc) => sc.image).filter(Boolean));
  const shot = (sc) => (sc.footage?.shot ? shotKey(sc.footage.shot) : ""), shots = new Set(old.map(shot).filter(Boolean));
  return changed.map((i) => {
    const out = { ...full[i] };
    if (now[i].motion && clips.has(clipSig(now[i]))) { out.motion = false; out.clipKept = true; }
    if (now[i].image && (pics.has(now[i].image) || /\/fix-/.test(now[i].image))) out.image = "kept"; // (drawn and paid before; a fixed picture is free)
    if (shot(full[i]) && shots.has(shot(full[i]))) out.footage = null;
    return out;
  });
}

// Wait for a job, telling `onStatus` each time something changes. Resolves with the finished status.
export async function waitForJob(id, onStatus, everyMs = 8000) {
  for (;;) {
    const st = await getJob(id);
    onStatus?.(st);
    if (st.status === "done") return st;
    if (st.status === "failed") throw new Error(st.message || "The job failed.");
    await new Promise((r) => setTimeout(r, everyMs));
  }
}

// ---------- 📸 picture library: photos + optional explanation + group ----------
export const LIBRARY_GROUPS = [
  { id: "coffee", name: "Coffee", icon: "☕", hint: "jebena, fenjal, coffee ceremony" },
  { id: "clothes", name: "Clothes", icon: "👗", hint: "zuria, netsela, traditional dress" },
  { id: "food", name: "Food", icon: "🍲", hint: "injera, mesob, tsebhi" },
  { id: "places", name: "Places", icon: "🏞️", hint: "Asmara, villages, highlands, sea" },
  { id: "animals", name: "Animals", icon: "🐪", hint: "camels, goats, donkeys" },
  { id: "people", name: "People & events", icon: "🎉", hint: "weddings, holidays, markets" },
  { id: "crafts", name: "Crafts", icon: "🧺", hint: "baskets, pottery, jewellery" },
  { id: "other", name: "Other", icon: "📦", hint: "anything else" },
];

export async function libraryList(group) {
  return call(`/studio/library${group ? `?group=${encodeURIComponent(group)}` : ""}`);
}

export async function libraryAdd(src, caption, group) {
  const blob = src instanceof Blob ? src : await (await fetch(src)).blob();
  const type = ["image/jpeg", "image/png", "image/webp"].includes(blob.type) ? blob.type : "image/jpeg";
  const { key, url } = await call("/studio/uploads", { method: "POST", body: { type, purpose: "library" } });
  const put = await fetch(url, { method: "PUT", headers: { "content-type": type }, body: blob });
  if (!put.ok) throw new Error("A photo could not be uploaded. Please try again.");
  return call("/studio/library", { method: "POST", body: { key, caption, group } });
}

export const libraryEdit = (id, patch) => call(`/studio/library/${id}`, { method: "POST", body: patch });
export const libraryDelete = (id) => call(`/studio/library/${id}/delete`, { method: "POST", body: {} });

// ---------- 📣 Dec 27: the ad maker (components/AdMaker.jsx) — the same rules as the server's ad_part_seconds / ad_quote ----------
export const startAd = (body) => call("/studio/ad/plan", { method: "POST", body }); // {do: "site" | "write" | "sounds", …}
export const getAd = (id) => call(`/studio/ad/plan/${id}`);
export const findPlace = (q, lang) => call("/studio/places", { method: "POST", body: { q, ...(lang ? { lang } : {}) } }); // 🗺️ where a place really is
export const teachPlace = (p) => call("/studio/places", { method: "POST", body: { learn: p } }).catch(() => {}); // the owner showed it on the map once: every film finds it from now on
export const placeNames = (names, lang, text = "", force = false) => call("/studio/places", { method: "POST", body: { names, lang, text, ...(force ? { force: true } : {}) } }); // 🔤 Dec 31: the names of a map in another language → {names, left}
// 🔤 is a name written in the letters of this language? (Ge'ez or Latin; name_fits on the server)
export const nameFits = (n, lang) => (["ti", "am", "tig", "byn"].includes(lang) ? /[\u1200-\u139f]/.test(n) && !/[A-Za-z]/.test(n) : !/[\u1200-\u139f]/.test(n));
export const MAP_LANGS = [["ti", "Tigrinya"], ["am", "Amharic"], ["so", "Somali"], ["sw", "Swahili"], ["en", "English"]];
export const placesSide = (places) => call("/studio/places", { method: "POST", body: { side: places } }).then((r) => places.map((p, i) => ({ ...p, ...r.places[i], name: p.name }))); // 🗺️ Dec 31: every place on its own country's side of the border, with its country (an error says which one is wrong)
const CITIES = new Map(); // 🏙️ Jan 1: one square of a real town, asked once for each page visit
export const cityData = (s) => { const k = `${s.lat},${s.lon},${s.size || "m"}`; if (!CITIES.has(k)) CITIES.set(k, call("/studio/places", { method: "POST", body: { city: { lat: s.lat, lon: s.lon, size: s.size || "m" } } }).catch((e) => { CITIES.delete(k); throw e; })); return CITIES.get(k); };
export const findCity = (q, lang) => call("/studio/places", { method: "POST", body: { city: { q }, lang } });
export const langNameOf = (id) => (MAP_LANGS.find(([k]) => k === id) || [])[1] || "the film's language";
export const placesWay = (way, lang) => call("/studio/places", { method: "POST", body: { way, lang } }); // 🍰 from where to where → a whole map
export const adFaces = () => call("/studio/ad/faces");
export const adPartSeconds = (p, speed = 1) => Math.max(2.4, (String(p.say || "").replace(/\s/g, "").length * 0.11 * STYLE_PACE.ad) / speed + 0.55) + (p.type === "close" ? 0.8 : 0);
export const AD_COST = { film_min: 5, face_start: 2.7, face_second: 54 };
export function adShots(ad) { // the presenter's shots: neighbours are one shot; sign = what was said (an unchanged shot of an edit is not paid again)
  const out = [];
  let last = -9;
  if (!ad.avatar) return out;
  (ad.parts || []).forEach((p, i) => {
    if (!p.face) return;
    if (last !== i - 1) out.push([]);
    out[out.length - 1].push(p); last = i;
  });
  return out.map((g) => ({ sign: JSON.stringify([ad.avatar, ad.voice, ad.speed || 1, ad.lang, g.map((p) => [p.type === "close", p.say || "", p.take || 0])]), seconds: g.reduce((a, p) => a + adPartSeconds(p, ad.speed), 0) }));
}
export function adQuote(ad, discountPct = 0, promo = null, had = null) { // had = the shots of the finished ad that is being changed
  const seconds = (ad.parts || []).reduce((a, p) => a + adPartSeconds(p, ad.speed), 0), minutes = seconds / 60, uhd = ad.quality === "4k";
  const talk = adShots(ad).filter((s) => !(had || []).includes(s.sign)).reduce((a, s) => a + s.seconds, 0);
  const faceMin = talk ? AD_COST.face_start + (talk * AD_COST.face_second) / 60 : 0;
  const baseMin = 10 + COST.idle_min + minutes * (2 + COST.voice_min) + AD_COST.film_min + (uhd ? uhdMinutes(minutes, false, false) : 0);
  const base = ((baseMin / 60) * GPU_RATE + COST.text_base) * COST.fix, face = (faceMin / 60) * GPU_RATE * COST.fix;
  const filmUsd = Math.max(had ? 1 : MINIMUM, r2((base + COST.fee_usd) * timesCost("ad"))), avatarUsd = r2(face * timesCost("ad"));
  const listPrice = r2(filmUsd + avatarUsd);
  let price = listPrice;
  if (discountPct) price = Math.round(price * (1 - Math.min(100, discountPct) / 100) * 100) / 100;
  if (promo?.kind === "percent") price = Math.round(price * (1 - Math.min(100, promo.value) / 100) * 100) / 100;
  if (promo?.kind === "amount") price = Math.max(0, Math.round((price - promo.value) * 100) / 100);
  if (price > 0 && price < 0.5) price = 0.5;
  return { seconds: Math.round(seconds), price, listPrice, filmUsd, avatarUsd, talk: Math.round(talk), cost: r2(base + face), readyMinutes: Math.round(10 + minutes * 2 + AD_COST.film_min + faceMin + (uhd ? uhdMinutes(minutes, false, false) : 0)) };
}

// 🖼️ Dec 30: the thumbnail files: thumb_1_map.jpg, thumb_2_question.jpg, thumb_3_big.jpg, thumb_4.jpg … (older films: thumb_1.jpg)
const THUMB_WHAT = { map: "🗺️ Map", question: "❓ Question", big: "🎬 Big picture" };
export const thumbWhat = (name) => THUMB_WHAT[(String(name).match(/^thumb_\d_(\w+)\.jpg$/) || [])[1]] || "";
export const thumbName = (name) => (/^thumb_\d(_\w+)?\.jpg$/.test(name) ? `Thumbnail ${name[6]}${thumbWhat(name) ? ` · ${thumbWhat(name)}` : ""}` : name);
// 🤖🛠️ Dec 30: our AI reads the story and picks the scenes that are better in 3D (an attack, a place, vehicles, planes, ships)
export const startShots = (lang, kind, scenes, more = false, every = false) => call("/studio/shots", { method: "POST", body: { lang, kind, scenes, ...(more ? { more: true } : {}), ...(every ? { every: true } : {}) } });
export const getShots = (id) => call(`/studio/shots/${id}`);
