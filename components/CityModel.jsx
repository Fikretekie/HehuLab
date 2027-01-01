"use client";

// 🏙️ Jan 1 (Fik sent a picture of a clean white city model): a square of a REAL town (OpenStreetMap) as an architect's model. This page draws the preview from the same
// file as the 3D film (api/city_data.py), so the customer sees the real streets and houses BEFORE paying. The film itself: worker/scene3d_city.py.
import { useEffect, useRef, useState } from "react";
import { cityData, findCity, langNameOf, nameFits } from "./studioApi";
import { world } from "./Shots3D";

export const CITY_SIZES = [["s", "A quarter", "600 m wide"], ["m", "Town center", "1.1 km wide"], ["l", "Big part of the town", "1.7 km wide"]];
const METRES = { s: 600, m: 1100, l: 1700 };
export const CITY_CAMS = [["turn", "🔄 Turns slowly"], ["down", "🛬 Glides down to the roofs"], ["top", "🗺️ From straight above, then tilts"]];
const LIGHT = { morning: { bg: ["#f4f2ee", "#dfe3e8"], sun: "#fff6e6" }, noon: { bg: ["#f7f7f5", "#e4e7ea"], sun: "#ffffff" }, evening: { bg: ["#f6e9dc", "#dccfd0"], sun: "#ffe3c4" } };

export async function drawCity(cv, shot, data) {
  const c = cv.getContext("2d"), W = cv.width, H = cv.height, look = LIGHT[shot.light] || LIGHT.morning;
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, look.bg[0]); g.addColorStop(1, look.bg[1]); c.fillStyle = g; c.fillRect(0, 0, W, H);
  const h = data.half, s = (W * 0.84) / (h * 2 * 1.4142), T = 0.56, UP = 0.83 * 1.5, cy = H * 0.47, base = h * 0.07;
  const at = (x, y, z = 0) => [W / 2 + (x + y) * 0.7071 * s, cy - (y - x) * 0.7071 * s * T - z * s * UP];
  const ring = (path, r, z = 0) => { r.forEach(([x, y], i) => { const q = at(x, y, z); if (i) path.lineTo(...q); else path.moveTo(...q); }); path.closePath(); };
  const flat = (rings, color, z = 0) => { const p = new Path2D(); rings.forEach((r) => ring(p, r, z)); c.fillStyle = color; c.fill(p, "evenodd"); };
  // the shadow of the base, then the base
  c.save(); c.filter = `blur(${W / 60}px)`; c.fillStyle = "rgba(60,60,70,.35)"; c.beginPath(); [[-h, -h], [h, -h], [h, h], [-h, h]].forEach(([x, y], i) => { const q = at(x * 1.02, y * 1.02, -base * 1.5); if (i) c.lineTo(...q); else c.moveTo(...q); }); c.fill(); c.restore();
  const side = (a, b, col) => { c.fillStyle = col; c.beginPath(); [at(...a), at(...b), at(...b, -base), at(...a, -base)].forEach((q, i) => (i ? c.lineTo(...q) : c.moveTo(...q))); c.fill(); };
  const e = h * 1.035; side([-e, -e], [e, -e], "#d9d2c8"); side([e, -e], [e, e], "#c9c1b6"); flat([[[-e, -e], [e, -e], [e, e], [-e, e]]], "#f1ece4"); flat([[[-h, -h], [h, -h], [h, h], [-h, h]]], "#e6ddcf");
  data.g.forEach(([k, r]) => flat(r, k === "wood" ? "#7d9a5b" : k === "pitch" ? "#b9c795" : "#9ab173"));
  const sea = new Path2D(); data.w.forEach((r) => r.forEach((o) => ring(sea, o))); c.fillStyle = "#a9d3e3"; c.fill(sea, "evenodd"); c.strokeStyle = "#a9d3e3"; c.lineWidth = 0.8; c.stroke(sea);
  c.lineCap = "butt"; c.lineJoin = "round";
  [["water", "#a9d3e3"], ["path", "#f3e6c4"], ["road", "#a5a39f"], ["rail", "#76726d"]].forEach(([kind, col]) => data.r.filter((x) => x[1] === kind).forEach(([w, , l]) => { c.strokeStyle = col; c.lineWidth = Math.max(0.8, w * 10 * s * 0.8); c.beginPath(); l.forEach((p, i) => { const q = at(...p); if (i) c.lineTo(...q); else c.moveTo(...q); }); c.stroke(); }));
  const ccw = (r) => (r.reduce((n, [x, y], i) => { const q = r[(i + 1) % r.length]; return n + x * q[1] - q[0] * y; }, 0) < 0 ? [...r].reverse() : r);
  const houses = data.b.map(([z, , rings]) => ({ z: z * 10, rings: rings.map((r, i) => (i ? ccw(r).reverse() : ccw(r))), far: Math.max(...rings[0].map(([x, y]) => y - x)) })).sort((a, b) => b.far - a.far);
  const k = { morning: 1.3, noon: 0.6, evening: 1.6 }[shot.light] || 1.3, sh = new Path2D(); // all shadows are one shape: where two meet it does not get darker
  houses.forEach(({ z, rings }) => { const r = rings[0], d = z * k * 1.5; const m = r.map(([x, y]) => [x + d * 0.35, y + d * 0.9]); const add = (q) => ring(sh, ccw(q)); add(r); add(m); r.forEach((a, i) => { const j = (i + 1) % r.length; add([a, r[j], m[j], m[i]]); }); });
  c.save(); const edge = new Path2D(); ring(edge, [[-h, -h], [h, -h], [h, h], [-h, h]]); c.clip(edge); c.fillStyle = "rgba(70,72,84,.34)"; c.fill(sh, "nonzero"); c.restore();
  const green = data.t.map(([x, y, z]) => ({ tree: 1, x, y, z: z * 10, far: y - x }));
  [...houses, ...green].sort((a, b) => b.far - a.far).forEach((o) => {
    if (o.tree) { const r = o.z * 0.42 * s, q = at(o.x, o.y, o.z * 0.55); c.fillStyle = "#56743a"; c.beginPath(); c.arc(q[0], q[1], Math.max(1, r), 0, 7); c.fill(); c.fillStyle = "#7f9f55"; c.beginPath(); c.arc(q[0] - r * 0.25, q[1] - r * 0.3, Math.max(0.6, r * 0.62), 0, 7); c.fill(); return; }
    o.rings.forEach((r) => r.forEach((a, i) => { const b = r[(i + 1) % r.length], dx = b[0] - a[0], dy = b[1] - a[1]; if (dx + dy <= 0) return; const n = Math.hypot(dx, dy) || 1, v = Math.round(178 + 46 * Math.max(0, dx / n * 0.9 - dy / n * 0.25));
      c.fillStyle = c.strokeStyle = `rgb(${v},${v - 3},${v - 8})`; c.lineWidth = 0.4; c.beginPath(); [at(...a), at(...b), at(...b, o.z), at(...a, o.z)].forEach((q, j) => (j ? c.lineTo(...q) : c.moveTo(...q))); c.closePath(); c.fill(); c.stroke(); }));
    const top = new Path2D(); o.rings.forEach((r) => ring(top, r, o.z)); c.fillStyle = "#fbfaf7"; c.fill(top, "evenodd"); c.strokeStyle = "rgba(120,115,108,.35)"; c.lineWidth = W / 2600; c.stroke(top);
  });
  // the name, its country smaller (in the film they stand on the sides of the base)
  const land = (await world()).say?.names?.[shot.lang]?.[shot.cc] || "", f = '"Noto Sans Ethiopic", system-ui, sans-serif'; await document.fonts?.ready; c.fillStyle = "#1b2433"; c.textAlign = "left"; c.textBaseline = "middle";
  c.font = `800 ${W / 26}px ${f}`; c.fillText(shot.name || "", W * 0.035, H * 0.87); c.font = `700 ${W / 48}px ${f}`; c.fillStyle = "#5b6474"; c.fillText(land, W * 0.037, H * 0.935);
  c.textAlign = "right"; c.font = `600 ${W / 96}px ${f}`; c.fillText("© OpenStreetMap contributors", W * 0.985, H * 0.975);
}

export async function cityPicture(shot) {
  const cv = document.createElement("canvas"); cv.width = 1920; cv.height = 1080;
  await drawCity(cv, shot, await cityData(shot));
  return new Promise((ok, no) => cv.toBlob((b) => (b ? ok(b) : no(new Error("The picture of the city model could not be made. Please try again."))), "image/jpeg", 0.92));
}

export function CityLook({ value, onInfo = null }) { // the preview; a town that is not known well enough says so here, before anything is paid
  const ref = useRef(null), [err, setErr] = useState(""), [wait, setWait] = useState(false), [again, setAgain] = useState(0);
  const now = JSON.stringify([value.lat, value.lon, value.size || "m", value.light, value.name, value.lang, value.cc]), has = Number.isFinite(value.lat);
  useEffect(() => {
    if (!has) return undefined;
    let live = true; setErr(""); setWait(true);
    cityData(value).then(async (d) => { if (!live) return; onInfo?.(d.n); if (ref.current) await drawCity(ref.current, value, d); }).catch((e) => live && (setErr(e.message), onInfo?.(null))).finally(() => live && setWait(false));
    return () => { live = false; };
  }, [now, again]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!has) return <img src="/images/3d/model.jpg" alt="A white model of a town with a river and a park" className="aspect-video w-full max-w-md rounded-xl object-cover" />;
  return (
    <div className="relative w-full max-w-md" data-city-look>
      <canvas ref={ref} width={1280} height={720} role="img" aria-label={`City model of ${value.name || "this place"}`} className="aspect-video w-full rounded-xl bg-soft" />
      {wait && <p className="absolute inset-0 grid place-items-center rounded-xl bg-black/60 p-4 text-center font-bold text-white">⏳ Reading the real streets and houses…</p>}
      {err && <div role="alert" className="mt-2 rounded-xl border-2 border-accent p-3 text-sm font-bold text-accent">⚠️ {err} <button type="button" className="chip ml-1" onClick={() => setAgain((n) => n + 1)}>🔁 Try again</button></div>}
    </div>);
}

export function CityPick({ value, onChange, lang }) {
  const [q, setQ] = useState(""), [busy, setBusy] = useState(false), [say, setSay] = useState("");
  const has = Number.isFinite(value.lat), L = value.lang || lang, step = METRES[value.size || "m"] * 0.35;
  const find = async () => {
    if (!q.trim() || busy) return;
    setBusy(true); setSay("");
    try {
      const r = await findCity(q.trim(), L);
      if (r.found) { onChange({ name: r.name || value.name || "", lat: r.lat, lon: r.lon, cc: r.cc, lang: L }); setQ(""); } else setSay("We could not find this town. Add its country, for example “Keren, Eritrea”, or paste two numbers from Google Maps (hold your finger on the place to see them).");
    } catch (e) { setSay(e.message); }
    setBusy(false);
  };
  const go = (dx, dy) => onChange({ lat: Math.round((value.lat + (dy * step) / 111320) * 1e5) / 1e5, lon: Math.round((value.lon + (dx * step) / (111320 * Math.cos((value.lat * Math.PI) / 180))) * 1e5) / 1e5 });
  const pick = (k, list, now) => <div className="flex flex-wrap gap-2">{list.map(([id, name, note]) => <button key={id} type="button" aria-pressed={now === id} onClick={() => onChange({ [k]: id })} className={`rounded-xl border-2 px-3 py-1.5 text-left font-bold ${now === id ? "border-brand bg-soft text-brand" : "border-line"}`}>{name}{note && <span className="block text-xs text-muted">{note}</span>}</button>)}</div>;
  return (
    <div className="grid gap-3 text-sm" data-city-pick>
      <label className="font-bold">🏙️ Which town, or which building in it?<span className="mt-1 flex max-w-xl gap-2"><input className="input min-w-0 flex-1 py-2 font-geez text-base" maxLength={80} placeholder="ኣስመራ, or Fiat Tagliero, Asmara" value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); find(); } }} />
        <button type="button" className={has ? "btn-line px-4 py-2" : "btn-brand px-4 py-2"} disabled={busy || !q.trim()} onClick={find}>{busy ? "⏳" : "Find"}</button></span></label>
      {say && <p role="alert" className="font-bold text-accent">⚠️ {say}</p>}
      {has && <>
        <label className="font-bold">The name in the film<input className="input mt-1 block max-w-xs py-1.5 font-geez text-base" maxLength={30} value={value.name || ""} onChange={(e) => onChange({ name: e.target.value })} /></label>
        {(value.name || "").trim() && !nameFits(value.name, L) && <p className="font-bold text-accent">⚠️ This name is not written in {langNameOf(L)}. We translate it when you use the scene, or write it here.</p>}
        <div><p className="mb-1 font-bold">How much of the town?</p>{pick("size", CITY_SIZES, value.size || "m")}</div>
        <div><p className="mb-1 font-bold">Move the square</p><div className="flex flex-wrap gap-2">{[["↖ North", 0, 1], ["↗ East", 1, 0], ["↘ South", 0, -1], ["↙ West", -1, 0]].map(([n, x, y]) => <button key={n} type="button" className="chip font-bold" onClick={() => go(x, y)}>{n}</button>)}</div></div>
        <div><p className="mb-1 font-bold">What does the camera do?</p>{pick("cam", CITY_CAMS, value.cam || "turn")}</div>
        <p className="text-muted">The streets, houses, parks and water are real (OpenStreetMap). Where nobody wrote down how high a house is, we guess it, and all houses are drawn a little taller so you see them better.</p>
      </>}
    </div>);
}
