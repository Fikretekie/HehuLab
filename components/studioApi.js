// 🎬 HehuLab Studio — talks to the Studio server (studio-server/api/studio_api.py).
// Where the server is: /studio-config.json on the website ({"api": "https://..."}), written by studio_deploy.sh.
// During the beta every job needs the private Studio key, typed once and kept in this browser.
// The price rules below are the SAME as the server's (the server has the final word when a job is sent).

export const PRICES = {
  news: { perMin: 2, videoShare: 0.1, label: "News", icon: "📰" },
  docu: { perMin: 3, videoShare: 0.3, label: "Documentary", icon: "🎞️" },
  movie: { perMin: 5, videoShare: 0.5, label: "Story / movie", icon: "🎬" },
  ad: { perMin: 4, videoShare: 1, label: "Ad", icon: "📣" },
  voice: { perMin: 0.5, videoShare: 0, label: "Voice only", icon: "🎙️" },
};
export const MINIMUM = 5;
export const FAST_EXTRA = 0.15;

const KEY_STORE = "hehu.studioKey";
const BRAND_STORE = "hehu.studioBrand";

export function readSeconds(text) {
  const letters = String(text || "").replace(/\s/g, "").length;
  return Math.max(3, letters * 0.11);
}

// Price and ready time, shown live on every screen.
export function quote(job) {
  let style = "voice";
  let seconds = 0;
  if (job.kind === "voice") {
    seconds = readSeconds(job.text);
  } else {
    style = job.style || "news";
    for (const sc of job.scenes || []) {
      seconds += Math.max(Number(sc.seconds) || 0, sc.text ? readSeconds(sc.text) : 0, 3);
    }
  }
  const minutes = seconds / 60;
  const fast = job.delivery === "fast";
  let price = PRICES[style].perMin * minutes * (fast ? 1 + FAST_EXTRA : 1);
  price = Math.max(MINIMUM, Math.round(price * 100) / 100);
  const clips = style === "voice" ? 0 : (job.scenes || []).filter((s) => s.motion).length;
  const work = 10 + clips * 4 + minutes * 2;
  return {
    seconds: Math.round(seconds),
    price,
    minimumApplied: price === MINIMUM,
    clips,
    readyMinutes: Math.max(10, Math.round(work / (fast ? 4 : 1))),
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
      .then((c) => ({ api: c.api || process.env.NEXT_PUBLIC_STUDIO_API || "" }));
  }
  return configPromise;
}

async function call(path, { method = "GET", body } = {}) {
  const { api } = await studioConfig();
  if (!api) throw new Error("The Studio server is not connected yet.");
  const r = await fetch(api + path, {
    method,
    headers: { "content-type": "application/json", "x-studio-key": getKey() },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await r.json().catch(() => ({}));
  if (r.status === 401) throw new Error("Your Studio beta key is missing or wrong. Press 🔑 Beta key at the top.");
  if (!r.ok) throw new Error(data.error || `The Studio server answered ${r.status}.`);
  return data;
}

export const serverReady = async () => Boolean((await studioConfig()).api) && Boolean(getKey());

// A picture (or logo) from a data: URL or File -> uploaded to the Studio bucket -> its key for the job.
export async function uploadPicture(src) {
  const blob = src instanceof Blob ? src : await (await fetch(src)).blob();
  const type = ["image/jpeg", "image/png", "image/webp"].includes(blob.type) ? blob.type : "image/jpeg";
  const { key, url } = await call("/studio/uploads", { method: "POST", body: { type } });
  const put = await fetch(url, { method: "PUT", headers: { "content-type": type }, body: blob });
  if (!put.ok) throw new Error("A picture could not be uploaded. Please try again.");
  return key;
}

export const createJob = (job) => call("/studio/jobs", { method: "POST", body: job });
export const getJob = (id) => call(`/studio/jobs/${id}`);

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
