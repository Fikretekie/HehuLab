// 🤖 Robot owner for the Owner page (Dec 31, Fik: "a real admin dashboard, the menu on the side, collapsed"). Run: npx next build && node tests/admin.mjs
import fs from "fs"; import http from "http"; import path from "path"; import { fileURLToPath } from "url";
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, "../out"), SHOTS = process.env.SHOTS || "";
const KEY = fs.readFileSync(path.join(here, "../components/studioApi.js"), "utf8").match(/KEY_STORE\s*=\s*"([^"]+)"/)[1];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg", ".mp4": "video/mp4" };
http.createServer((q, r) => { const u = decodeURIComponent(q.url.split("?")[0]), f = path.join(root, u.endsWith("/") ? `${u}index.html` : u); if (u === "/studio-config.json") return r.end('{"api":"https://api.test"}'); fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader("content-type", TYPES[path.extname(f)] || "application/octet-stream"); r.end(d); }); }).listen(4106);
const exe = ["/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", "/opt/pw-browsers/chromium-1243/chrome-linux/chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"].find((e) => fs.existsSync(e));
const b = await chromium.launch(exe ? { executablePath: exe } : {});
let bad = 0; const ok = (y, what) => { if (!y) bad++; console.log(y ? "  ✅" : "  ❌", what); };
const day = (k) => { const d = new Date(); d.setDate(d.getDate() - k); return d.toISOString().slice(0, 10); }, pic = "http://localhost:4106/images/3d/map.jpg", film = "http://localhost:4106/images/3d/preview.mp4";
const OVER = { accounts: { total: 12, today: 1, week: 3 }, studio: { total: 9, today: 0, week: 2, waiting: 2, approved: 7 }, education: { total: 0 }, orders: { total: 40, week: 5, by_status: { done: 38, failed: 2 }, owner_videos: 30 }, money: { paid_month: 20, paid_total: 60, gpu_cost_total: 90, gpu_cost_owner: 80 }, gpu: { on: true, queue: 1, oldest_wait_min: 3 }, payments: "live",
  films: [{ id: "1231-181400-aaaaaa", title: "ኵናት ሱዳን፡ ኣል ፋሽቃ ወይስ ብሉ ናይል?", style: "docu", status: "running", progress: 42, owner_video: true, message: "3D film 2 of 7", created: new Date().toISOString() }, { id: "1230-000000-bbbbbb", title: "Coffee shop", style: "ad", status: "done", email: "sara@x.org", paid_usd: 12.4, cost_usd: 5.1, created: new Date().toISOString() }, { id: "1229-000000-cccccc", title: "Goat story", style: "anim", status: "failed", email: "dan@x.org", paid_usd: 8, cost_usd: 2, created: new Date().toISOString() }],
  todo: { customers: 2, failed: 1, library: 3, examples: 12, ideas: 0, prepaid: 12.4 } };
const COSTS = { days: [0, 1, 2, 3, 4, 5, 6, 7, 8].map((k) => ({ day: day(k), income: k % 2 ? 12 : 4, cost: 3 + k, gpu: 2, seedream: 1, fee: 0.5 })), videos: [], tests: [] };
async function open(w, h, role = "owner", url = "/admin/") {
  const c = await b.newContext({ viewport: { width: w, height: h } }), posts = [];
  await c.addInitScript((k) => localStorage.setItem(k, "beta"), KEY);
  const S = { ideas: [] };
  await c.route("https://api.test/**", async (r) => {
    const q = r.request(), u = q.url().replace("https://api.test", "").split("?")[0], m = q.method(), d = (() => { try { return JSON.parse(q.postData() || "{}"); } catch { return {}; } })(); let a = {};
    if (m === "POST") posts.push([u, d]);
    if (u.endsWith("/admin/me") || u === "/studio/me") a = { email: "fik@x.org", role, admin: true, areas: role === "owner" ? ["overview", "customers", "orders", "prices", "promos", "presenters", "health", "team"] : ["orders"] };
    else if (u.endsWith("/overview")) a = OVER; else if (u.endsWith("/costs")) a = COSTS; else if (u.endsWith("/customers")) a = { users: [] }; else if (u.endsWith("/orders")) a = { orders: [], jobs: [] }; else if (u.endsWith("/library")) a = { items: [] }; else if (u.endsWith("/team")) a = { members: [] }; else if (u.endsWith("/promos")) a = { codes: [] }; else if (u.endsWith("/prices")) a = { prices: Object.fromEntries(["news", "ad", "docu", "movie", "anim", "series", "voice"].map((k) => [k, { times: 2, per_min: 1, label: k }])), cost: { fee_pct: 0.064, fee_usd: 0.3 }, gpu_rate: 2.24, learned: { fix: 1, videos: 0 }, stripe_tax: { on: true }, changed: null };
    else if (u.endsWith("/presenters")) a = { presenters: [] }; else if (u.endsWith("/music")) a = { tracks: [] }; else if (u.endsWith("/voices")) a = { voices: [] };
    else if (u.endsWith("/health")) a = { checks: [], email: { sent_24h: 1, per_day: 10, bounce_rate: 0, complaint_rate: 0, production: true, status: "ok" }, server_errors: [], gpu_log: [], owners: [], last_run: null };
    else if (u.endsWith("/samples/make")) { const W = { status: "words", cost: 1.25, rows: [{ at: "title", label: "Title", was: "Keren 1995", text: "Keren 1995", max: 120 }, { at: "scenes.0.text", label: "🎙️ Scene 1 · voice", was: "250 people", text: "watu 25", say: true }, { at: "scenes.0.headline", label: "🖥️ Scene 1 · headline", was: "ab", text: "x".repeat(20), max: 10 }] };
      if (m === "POST") S.making = d.go ? { docu: { [d.lang]: { status: "film", progress: 31, step: "Your presenter is learning to say it: about 9 minutes left" } } } : d.all === "words" ? { docu: { so: W, sw: W, am: W } } : d.all === "go" ? { docu: { so: { status: "film" }, sw: { status: "film" }, am: { status: "film" } } } : { ...(S.making || {}), [d.kind]: { [d.lang]: { status: "working" } } }; else if (S.making?.docu?.so?.status === "working") S.making.docu.so = W;
      a = { making: S.making || {} }; }
    else if (u.endsWith("/samples")) a = m === "POST" && !d.lang ? {} : { samples: {}, have: { docu: { en: { url: film, title: "Keren" }, ti: { url: film, title: "ከረን" } }, anim: { ti: { url: film, title: "bird", upload: true } } }, why_not: { anim: "This example is an uploaded file: nothing to translate.", news: "There is no example yet." } };
    else if (u.endsWith("/ideas/pictures")) a = { pics: [1, 2, 3].map((k) => ({ key: `k${k}`, url: pic, title: "Keren" })), next: "" };
    else if (u.endsWith("/ideas")) { if (m === "POST") S.ideas = d.ideas.map((x, k) => ({ id: x.id || `0000000${k}`, text: d.write ? { ...x.text, ti: "ት", so: "s", sw: "w", am: "አ" } : x.text, pics: x.pics, urls: x.pics.map(() => pic) })); a = { ideas: S.ideas }; }
    return r.fulfill({ status: 200, headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" }, contentType: "application/json", body: JSON.stringify(a) });
  });
  const p = await c.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 200)}`)); p.on("console", (m) => m.type() === "error" && /TypeError|ReferenceError/.test(m.text()) && ok(false, m.text().slice(0, 300))); await p.goto(`http://localhost:4106${url}`); await p.waitForTimeout(1500);
  return { p, c, posts };
}
const fits = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
for (const [w, h, size] of [[1440, 950, "computer"], [390, 844, "phone"]]) {
  console.log(`\n${size}`);
  const { p, c, posts } = await open(w, h), phone = size === "phone";
  let t = await p.locator("main").innerText();
  ok(/Paid this week/.test(t) && /Being made now/.test(t) && /42%/.test(t) && /2 new customers wait/.test(t) && /Latest films/.test(t), "Overview: money, films now, what waits, latest films"); ok(await fits(p), "nothing is wider than the screen");
  if (SHOTS) await p.screenshot({ path: `${SHOTS}/admin_${size}.png`, fullPage: true });
  const openMenu = async () => { if (phone) { await p.locator("[data-admin-open]").click(); await p.waitForTimeout(200); } }, menu = () => p.locator(phone ? "[data-admin-slide]" : "[data-admin-menu]");
  await openMenu(); const names = await menu().locator("nav button").count(); ok(names === 13, `all 13 pages are in the menu (${names})`); if (SHOTS && phone) await p.screenshot({ path: `${SHOTS}/admin_menu_phone.png` });
  if (!phone) { await p.getByRole("button", { name: "Fold the menu" }).click(); await p.waitForTimeout(200); ok((await menu().boundingBox()).width < 90, "the menu folds to icons"); if (SHOTS) await p.screenshot({ path: `${SHOTS}/admin_folded.png` }); await p.reload(); await p.waitForTimeout(1200); ok(await menu().getAttribute("data-admin-menu") === "small", "… and stays folded"); await p.getByRole("button", { name: "Open the menu" }).click(); }
  for (const n of ["Orders", "Guide library", "Costs", "Prices", "Promo codes", "Customers", "Team", "Presenters", "Voices", "Music", "Health", "Examples"]) { if (phone && await menu().count() === 0) await openMenu(); await menu().getByRole("button", { name: n, exact: true }).click(); await p.waitForTimeout(350); if (!(await fits(p))) ok(false, `${n} is wider than the screen`); if (phone && await menu().count()) ok(false, `${n}: the menu stays open`); }
  ok(/tab=examples/.test(p.url()), "a reload stays on the same page");
  p.on("dialog", (x) => x.accept()); const dlg = p.getByRole("dialog");
  await p.getByRole("button", { name: "Animation in sw" }).click(); await p.waitForTimeout(200); ok(await dlg.getByText(/cannot translate this one yet/).isVisible() && await dlg.getByRole("button", { name: /Write it in/ }).count() === 0, "an uploaded file: the reason is said before the tap"); await p.keyboard.press("Escape"); ok(await dlg.count() === 0, "Esc closes the window");
  await p.getByRole("button", { name: "Documentaries in so" }).click(); await p.waitForTimeout(200); await dlg.getByRole("button", { name: /Write it in Somali/ }).click(); await p.waitForTimeout(400); ok(posts.some(([u, d]) => u.endsWith("samples/make") && d.kind === "docu" && d.lang === "so" && !d.go), "one tap writes the words in Somali, no film yet"); await p.waitForTimeout(4600);
  ok(await dlg.locator("[data-words]").isVisible() && /numbers are not the same/.test(await dlg.innerText()) && /Too long for the screen: 20 of 10/.test(await dlg.innerText()) && /\$1\.25/.test(await dlg.innerText()), "the words are shown with the cost; wrong numbers and long lines are marked"); ok(await fits(p), "the window fits the screen"); if (SHOTS) await p.screenshot({ path: `${SHOTS}/admin_words_${size}.png` });
  const ta = dlg.locator("textarea").nth(1); await ta.fill(""); ok(await dlg.getByRole("button", { name: /The words are good/ }).isDisabled(), "an empty voice line cannot be made"); await ta.fill("Dad 250 ah"); await dlg.getByRole("button", { name: /The words are good/ }).click(); await p.waitForTimeout(400); ok(posts.some(([, d]) => d.go && d.rows?.some((y) => y.text === "Dad 250 ah")), "my corrected words are sent"); await dlg.getByRole("button", { name: /Close/ }).click();
  ok(/⏳/.test(await p.getByRole("button", { name: "Documentaries in so" }).innerText()), "… and the table shows it");
  await p.getByRole("button", { name: /Write all \d+ missing/ }).click(); await p.waitForTimeout(400); ok(/Make all 3 · 👑 our cost about \$3\.75/.test(await p.locator("[data-all-languages]").innerText()), "all languages: the cost of all is shown first"); if (SHOTS) await p.screenshot({ path: `${SHOTS}/admin_all_${size}.png` }); await p.getByRole("button", { name: /Make all 3/ }).click(); await p.waitForTimeout(300); ok(posts.some(([, d]) => d.all === "go"), "one tap makes them all");
  await p.getByPlaceholder(/New idea in English/).fill("A bedtime story"); await p.getByRole("button", { name: "+ Add", exact: true }).click(); await p.waitForTimeout(700); await p.locator("[data-ideas-admin] button img").first().click(); await p.waitForTimeout(500); ok(posts.filter(([u]) => u.endsWith("/ideas")).pop()[1].ideas[0].pics.length === 1, "an idea in 5 languages, its picture picked with one tap"); ok(await fits(p), "nothing is wider than the screen");
  if (SHOTS) await p.screenshot({ path: `${SHOTS}/admin_examples_${size}.png`, fullPage: true });
  await c.close();
}
{ console.log("\na helper who may see only the orders"); const { p, c } = await open(1280, 900, "staff"); const l = await p.locator("[data-admin-menu] nav button").allInnerTexts(); ok(l.length === 3 && !/Costs|Prices|Team/.test(l.join()), `sees only: ${l.join(", ").replace(/\n/g, " ")}`); await c.close(); }
console.log(bad ? `\n❌ ${bad} problem(s)` : "\n✅ The Owner page works"); process.exit(bad ? 1 : 0);
