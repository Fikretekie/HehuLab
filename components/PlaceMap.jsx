"use client";

// 🗺️ Dec 31 (Fik: "all world maps, everything should be there… it was missing al-Fashaga"): a place we cannot find is never silent. A red box names it,
// and the customer taps the map to show us where it is (or writes it another way). The same box in the Easy flow, the chat, the Editor, every edit and the ad maker.
import { useEffect, useRef, useState } from "react";
import { drawBorders, world } from "./Shots3D";
import { findPlace } from "./studioApi";
import { useWords } from "./words";

const W = 960, H = 540;
function names(lang) { try { return new Intl.DisplayNames([lang, "en"], { type: "region" }); } catch (e) { return null; } }

export function TapMap({ near = [], value, onPick, lang = "en" }) { // near = the other places of this story: the map opens there
  const cv = useRef(null), drag = useRef(null), touch = useRef(new Map());
  const [view, setView] = useState(() => {
    const la = near.map((p) => p.lat), lo = near.map((p) => p.lon);
    return near.length ? { lat: (Math.max(...la) + Math.min(...la)) / 2, lon: (Math.max(...lo) + Math.min(...lo)) / 2, z: Math.min(80, Math.max(14, (H * 0.4) / Math.max(1.5, Math.max(...la) - Math.min(...la), (Math.max(...lo) - Math.min(...lo)) * 0.6))) } : { lat: 13, lon: 38, z: 14 };
  });
  const k = Math.cos((view.lat * Math.PI) / 180), at = (lon, lat) => [W / 2 + (lon - view.lon) * k * view.z, H / 2 - (lat - view.lat) * view.z];
  const back = (x, y) => ({ lon: Math.round((view.lon + (x - W / 2) / (k * view.z)) * 1000) / 1000, lat: Math.round((view.lat - (y - H / 2) / view.z) * 1000) / 1000 });
  const spot = (e) => { const b = cv.current.getBoundingClientRect(); return [((e.clientX - b.left) / b.width) * W, ((e.clientY - b.top) / b.height) * H]; };
  const zoom = (f) => setView((v) => ({ ...v, z: Math.min(600, Math.max(2.6, v.z * f)) }));
  useEffect(() => {
    let live = true;
    world().then((land) => {
      if (!live || !cv.current) return;
      const c = cv.current.getContext("2d"), say = names(lang);
      c.fillStyle = "#12304a"; c.fillRect(0, 0, W, H); c.lineJoin = "round"; c.textAlign = "center"; c.textBaseline = "middle";
      const labels = [];
      land.forEach((polys) => {
        let big = null;
        polys.forEach((ring) => {
          const q = ring.map(([x, y]) => at(x, y)), xs = q.map((p) => p[0]), ys = q.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
          if (x1 < 0 || x0 > W || y1 < 0 || y0 > H) return;
          c.beginPath(); q.forEach((p, i) => (i ? c.lineTo(...p) : c.moveTo(...p))); c.closePath(); c.fillStyle = "#a98650"; c.strokeStyle = "#f3ead2"; c.lineWidth = 2; c.fill();
          if (!big || (x1 - x0) * (y1 - y0) > big.a) { // the name stands in the middle of the part that is really seen
            const hit = [];
            for (let gx = 40; gx < W; gx += 55) for (let gy = 30; gy < H; gy += 40) if (gx > x0 && gx < x1 && gy > y0 && gy < y1 && c.isPointInPath(gx, gy)) hit.push([gx, gy]);
            if (hit.length > 1) { const mx = hit.reduce((n, p) => n + p[0], 0) / hit.length, my = hit.reduce((n, p) => n + p[1], 0) / hit.length, best = hit.reduce((o, p) => (Math.hypot(p[0] - mx, p[1] - my) < Math.hypot(o[0] - mx, o[1] - my) ? p : o)); big = { a: (x1 - x0) * (y1 - y0), x: Math.min(W - 90, Math.max(90, best[0])), y: best[1] }; }
          }
        });
        if (big && polys.code) labels.push([polys.code, big]);
      });
      c.strokeStyle = "#f3ead2"; c.lineWidth = 2; drawBorders(c, land, at, W, H, lang);
      c.font = '700 22px "Noto Sans Ethiopic", system-ui, sans-serif'; c.lineWidth = 5; c.strokeStyle = "rgba(16,24,32,.75)";
      labels.forEach(([code, b]) => { let n = code; try { n = say?.of(code) || code; } catch (e) { /* the code */ } c.fillStyle = "#ffe9b8"; c.strokeText(n, b.x, b.y); c.fillText(n, b.x, b.y); });
      near.forEach((p) => { const [x, y] = at(p.lon, p.lat); c.beginPath(); c.arc(x, y, 7, 0, 7); c.fillStyle = "#fff"; c.fill(); c.strokeText(p.name, x, y - 20); c.fillText(p.name, x, y - 20); });
      if (value) { const [x, y] = at(value.lon, value.lat); c.fillStyle = "#ff3b30"; c.strokeStyle = "#fff"; c.lineWidth = 3; c.beginPath(); c.arc(x, y - 26, 14, Math.PI * 0.85, Math.PI * 0.15); c.lineTo(x, y); c.closePath(); c.fill(); c.stroke(); c.beginPath(); c.arc(x, y - 26, 5, 0, 7); c.fillStyle = "#fff"; c.fill(); }
    });
    return () => { live = false; };
  }); // (drawn again after every change; the borders are loaded once)
  const down = (e) => { cv.current.setPointerCapture?.(e.pointerId); touch.current.set(e.pointerId, spot(e)); drag.current = { from: spot(e), view, far: 0, pinch: touch.current.size > 1 ? gap() : 0 }; };
  const gap = () => { const [a, b] = [...touch.current.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; };
  const move = (e) => {
    if (!drag.current || !touch.current.has(e.pointerId)) return;
    touch.current.set(e.pointerId, spot(e));
    const d = drag.current;
    if (d.pinch) { d.far = 99; setView({ ...d.view, z: Math.min(600, Math.max(2.6, (d.view.z * gap()) / d.pinch)) }); return; }
    const [x, y] = spot(e), dx = x - d.from[0], dy = y - d.from[1];
    d.far = Math.max(d.far, Math.hypot(dx, dy));
    if (d.far > 10) setView({ ...d.view, lon: d.view.lon - dx / (Math.cos((d.view.lat * Math.PI) / 180) * d.view.z), lat: Math.min(78, Math.max(-58, d.view.lat + dy / d.view.z)) });
  };
  const up = (e) => { const d = drag.current; touch.current.delete(e.pointerId); if (!touch.current.size) drag.current = null; if (d && d.far <= 10) onPick(back(...spot(e))); };
  return (
    <div className="relative max-w-2xl">
      <canvas ref={cv} width={W} height={H} data-tap-map role="img" aria-label="Map: tap where the place is" className="aspect-video w-full touch-none cursor-crosshair rounded-xl border border-line"
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={(e) => { touch.current.delete(e.pointerId); drag.current = null; }} />
      <div className="absolute right-2 top-2 grid gap-1">{[["+", 1.7], ["−", 1 / 1.7]].map(([n, f]) => <button key={n} type="button" aria-label={n === "+" ? "Closer" : "Farther"} onClick={() => zoom(f)} className="h-10 w-10 rounded-lg bg-panel text-2xl font-extrabold text-ink shadow">{n}</button>)}</div>
    </div>
  );
}

// lost = [{n: scene, name}] · near = [{name, lat, lon}] · onFix({n, name}, {name, lat, lon}) · onSkip({n, name})
export function LostPlaces({ lost, near = [], found = 0, lang = "en", onFix, onSkip }) {
  const [t, ui] = useWords();
  const x = lost[0], [pin, setPin] = useState(null), [q, setQ] = useState(""), [busy, setBusy] = useState(false), [bad, setBad] = useState("");
  useEffect(() => { setPin(null); setQ(""); setBad(""); }, [x?.name, x?.n]);
  if (!x) return null;
  const find = async () => {
    if (!q.trim() || busy) return;
    setBusy(true); setBad("");
    try { const r = await findPlace(q.trim(), lang); if (r.found) setPin({ lat: r.lat, lon: r.lon }); else setBad(t("m_no")); } catch (e) { setBad(e.message); }
    setBusy(false);
  };
  return (
    <div role="alert" data-lost-place className="min-w-0 rounded-2xl border-2 border-accent bg-accent/10 p-4">
      <p className="text-lg font-extrabold text-accent">⚠️ {t("m_title", { n: `“${x.name}”` })}</p>
      <p className="mt-1 text-sm font-bold">{found > 0 ? `${t("m_found", { a: found, b: lost.length })}. ` : ""}{t("m_text")}</p>
      <div className="mt-3"><TapMap key={`${x.name}|${pin && q ? `${pin.lat}${pin.lon}` : ""}`} near={pin && q ? [...near.filter((p) => Math.abs(p.lat - pin.lat) + Math.abs(p.lon - pin.lon) < 12), { name: "", ...pin }] : near} value={pin} onPick={(p) => { setPin(p); setBad(""); }} lang={ui} /></div>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" className="btn-brand py-2" disabled={!pin || busy} onClick={async () => { setBusy(true); try { await onFix(x, { name: x.name, ...pin }); } catch (e) { setBad(e.message); } setBusy(false); }}>✅ {t("m_ok")}</button>
        <button type="button" className="btn-line py-2" disabled={busy} onClick={() => onSkip(x)}>{t("m_skip")}</button>
      </div>
      <label className="mt-3 block text-sm font-bold text-muted">{t("m_type")}
        <span className="mt-1 flex max-w-xl gap-2"><input className="input min-w-0 flex-1 py-2 font-geez text-base text-ink" maxLength={80} value={q} placeholder="Geissan, Sudan" onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); find(); } }} />
          <button type="button" className="btn-line px-4 py-2" disabled={busy || !q.trim()} onClick={find}>{busy ? "⏳" : t("m_find")}</button></span></label>
      {bad && <p className="mt-2 text-sm font-bold text-accent">⚠️ {bad}</p>}
    </div>
  );
}
