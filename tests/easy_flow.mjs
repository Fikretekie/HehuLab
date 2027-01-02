// 🤖 Robot customer for the Easy screens (Dec 31, Fik: "it has to be a piece of cake"). One box → 3 pictures → the price → pay → all pictures → "Yes, make my film".
// Run before every push:  npx next build && node tests/easy_flow.mjs     Pretend server: nothing is paid, nothing leaves this computer.
import fs from "fs"; import http from "http"; import path from "path"; import { fileURLToPath } from "url";
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, "../out"), SHOTS = process.env.SHOTS || "";
const KEY = fs.readFileSync(path.join(here, "../components/studioApi.js"), "utf8").match(/KEY_STORE\s*=\s*"([^"]+)"/)[1];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".jpg": "image/jpeg" };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]), f = path.join(root, u.endsWith("/") ? `${u}index.html` : u);
  if (u === "/pay.html") { r.setHeader("content-type", "text/html"); return r.end("pay"); }
  if (u === "/studio-config.json") return r.end('{"api":"https://api.test"}');
  fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader("content-type", TYPES[path.extname(f)] || "application/octet-stream"); r.end(d); });
}).listen(4100);
const exe = ["/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", "/opt/pw-browsers/chromium-1243/chrome-linux/chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"].find((e) => fs.existsSync(e));
const b = await chromium.launch(exe ? { executablePath: exe } : {});
const TI = "ኩሉ ዓይኒ ናብ ጋላባት እዩ ዝጥምት ዘሎ።\n\nሰራዊት ሱዳን ናብ ዶካ ገጹ ይምለስ ኣሎ።\n\nናይቲ ከባቢ ነበርቲ ገዛውቶም ገዲፎም ይኸዱ ኣለዉ።\n\nኣብ ጌሳን ከኣ ብዙሕ ሰብ ተኣኪቡ ኣሎ።\n\nእዋኑ ንግሆ እዩ።\n\nመወዳእታ ታሪኽ ገና ኣይተፈልጠን።";
let bad = 0;
const ok = (yes, what) => { if (!yes) bad++; console.log(yes ? "  ✅" : "  ❌", what); };
const PIC = (k) => `http://localhost:4100/images/3d/${["cars-city-side", "map", "ship-cargo-side", "plane-airliner-fly", "bridge-whole-ground", "convoy-few-noon-wrap"][k % 6]}.jpg`;

// the pretend server remembers one film
async function open(w, h, url, { me = {}, guess = {}, key = true, lang = "en-US", draft = null, trial = true, set = null, ideas = [], noFree = "" } = {}) {
  const ctx = await b.newContext({ viewport: { width: w, height: h }, locale: lang });
  const S = { calls: [], set, prepaid: [], order: null, saved: draft, skip: null, polls: 0, redraw: 0, credit: 0, noFree };
  const cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
  const view = () => {
    const x = S.set; if (!x) return { stage: "failed" };
    S.polls += 1;
    if (S.polls < 2 && !x.approved) return { id: x.id, stage: "describing", planned: 0, plan_total: x.scenes.length, drawn: 0 };
    const firsts = [0, 2, 4].filter((k) => !(S.skip || []).includes(k + 1)), all = x.approved;
    return { id: x.id, stage: "drawing", look: "photo", approved: Boolean(all), quick: true, hold: !S.skip && !all, prepaid: Boolean(x.paid), firsts, samples: all ? [] : firsts, no_free: S.noFree, whole: x.scenes.length - (S.skip || []).length + 1, changes: S.redraw, changes_included: 10,
      ...(trial && !x.paid ? { free_left: 0 } : {}), drawn: all ? x.scenes.length : 3, characters: [{ id: "c1", name: "Sara", look: "x", status: all ? "done" : "waiting" }], opening: { draw: "", status: "waiting" }, closing: { draw: "", status: "waiting" },
      scenes: x.scenes.map((t, k) => { const skip = (S.skip || []).includes(k + 1), done = !skip && !S.noFree && (all || (S.skip && firsts.includes(k))) || (all && !skip); return { draw: skip ? "" : `scene ${k}`, value: 3, status: skip ? "waiting" : done ? "done" : S.noFree && firsts.includes(k) ? "failed" : "waiting", key: done ? `studio/uploads/prev-${x.id}-pic_${k}-${S.redraw}.png` : null, url: done ? PIC(k + (k === 1 ? S.redraw : 0)) : null, redraws_left: 3 }; }) };
  };
  await ctx.route("https://api.test/**", async (r) => {
    const q = r.request(), full = q.url().replace("https://api.test", ""), u = full.split("?")[0], m = q.method(); let a = {}, code = 200;
    const d = (() => { try { return JSON.parse(q.postData() || "{}"); } catch { return {}; } })();
    if (m === "OPTIONS") return r.fulfill({ status: 200, headers: cors });
    S.calls.push([m, u, d]);
    if (u === "/studio/me" || u === "/studio/admin/me") a = { email: "f@x", name: "Sara", admin: false, can_order: true, status: "approved", plan: "", brand: {}, free_left: trial ? 3 : null, credit_usd: S.credit, prepaid: S.prepaid, ...me };
    else if (u === "/studio/me/draft") { if (m === "POST") { if (d.draft) S.saved = { ...d.draft, pic_urls: [] }; else if (!d.restore) S.saved = null; a = { ok: true }; } else a = { draft: S.saved, previous: null }; }
    else if (u === "/studio/voices") a = { voices: [{ id: "w1", name: "Luwam", sex: "f", public: true }, { id: "m1", name: "Liban", sex: "m", public: true }] };
    else if (u === "/studio/guess") a = { idea: false, kind: "docu", sure: true, lang: "ti", minutes: 1, title: "ኩነታት ጋላባት", ...guess };
    else if (u === "/studio/write") a = { title: "Keren", scenes: [{ text: "ከረን ጽብቕቲ ከተማ እያ።", draw: "x" }, { text: "ዕዳጋኣ ዓቢ እዩ።", draw: "y" }] };
    else if (u === "/studio/titles") a = { titles: ["A", "B"] };
    else if (u === "/studio/music") a = { tracks: [] };
    else if (u === "/studio/ideas") a = { ideas };
    else if (u.startsWith("/studio/ideas/")) { S.n = (S.n ?? -1) + 1; a = { k: S.n % 3, n: 3, url: PIC(S.n) }; }
    else if (u === "/studio/shots") a = { id: "aaaaaaaaaaaa", status: "working" };
    else if (u.startsWith("/studio/shots/")) a = { id: "aaaaaaaaaaaa", status: "done", lost: [{ n: 4, name: "ጌሳን" }], shots: [{ n: 2, tag: "Where it happens", why: "", best: 5, shot: { id: "map", lang: "ti", places: [{ name: "ጋላባት", lat: 12.96, lon: 36.18, role: "road" }, { name: "ዶካ", lat: 13.51, lon: 35.77, role: "road" }] } }] };
    else if (u === "/studio/graphics") a = { id: "bbbbbbbbbbbb", status: "working" };
    else if (u.startsWith("/studio/graphics/")) a = { status: "done", graphics: [{ n: 5, gfx: { type: "place", name: "ጋላባት", when: "2026" } }], lost: [] };
    else if (u === "/studio/places") a = d.side ? { places: d.side.map((x) => ({ ...x, cc: x.cc || "SD" })) } : d.city ? (d.city.q ? { found: true, name: "ኣስመራ", lat: 15.3353, lon: 38.9411, cc: "ER" } : JSON.parse(fs.readFileSync(new URL("./city_sample.json", import.meta.url)))) : d.q ? { found: false } : { names: d.names || [], left: [] };
    else if (u === "/studio/uploads") a = { key: "studio/uploads/real-3d-1.jpg", url: "https://api.test/put", upload: "https://api.test/put" };
    else if (u === "/studio/preview" && m === "POST") { S.set = { id: "1231-150000-abcdef", scenes: d.scenes }; S.started = d; a = { id: S.set.id }; }
    else if (/\/skip$/.test(u)) { S.skip = d.scenes; a = { ok: true }; }
    else if (/\/redraw$/.test(u)) { S.redraw += 1; a = { ok: true }; }
    else if (/^\/studio\/preview\/[\d-]+[a-f0-9]+$/.test(u)) a = view();
    else if (u === "/studio/prepay/stop") { S.prepaid = []; S.credit = 9.5; a = { ok: true, back_usd: 9.5, pictures_usd: 0.5, credit_usd: 9.5 }; }
    else if (u === "/studio/prepay") { S.order = d.order; if (d.check) a = { price_usd: 12.4, credit_used: 0, to_pay: me.admin ? 12.4 : 12.4, seconds: 40, pictures: 6, minutes: 30, can_order: true, payments: true, ...(me.admin ? { cost_usd: 3 } : {}) };
      else if (me.admin) { S.set.approved = true; a = { paid: true }; } else a = { paid: false, checkout_url: "http://localhost:4100/pay.html", price_usd: 12.4 }; }
    else if (u === "/studio/jobs" && m === "POST") { S.job = d; a = { id: "1231-160000-abcdef", status: "queued", quote: {} }; }
    else if (u === "/studio/hehu") a = { say: "", actions: [{ do: "fix_picture", n: 1, what: "at night" }] };
    return r.fulfill({ status: code, headers: { ...cors, "content-type": "application/json" }, body: JSON.stringify(a) });
  });
  const p = await ctx.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 200)}`));
  if (key) await ctx.addInitScript((k) => { localStorage.setItem(k, "beta"); }, KEY);
  await p.goto(`http://localhost:4100${url}`); await p.waitForTimeout(1500);
  return { p, ctx, S };
}
const stage = (p, s, ms = 30000) => p.waitForSelector(`[data-flow="${s}"]`, { timeout: ms }).then(() => true).catch(() => false);
const fits = (p) => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
const shot = async (p, name, fullPage = true) => { if (SHOTS) await p.screenshot({ path: `${SHOTS}/${name}.png`, fullPage }); };

for (const [w, h, size] of [[1280, 900, "computer"], [390, 844, "phone"]]) {
  console.log(`\n${size}: from the story to the film`);
  const { p, ctx, S } = await open(w, h, "/studio/create/", { ideas: [{ id: "abcd1234", text: { en: "Soldiers at the border", ti: "ወተሃደራት ኣብ ዶብ" }, n: 3, url: PIC(0) }] });
  ok(await stage(p, "story"), "one box, the story first"); ok(await p.locator("textarea").count() === 1, "only one box"); ok(await p.locator("main button.btn-brand").count() === 1, "only one big button"); ok(await fits(p), "nothing is wider than the screen");
  await p.getByRole("button", { name: "Soldiers at the border" }).click(); await p.waitForTimeout(500);
  ok(/made earlier with HehuLab/.test(await p.locator("main").innerText()), "a ready picture says that it was made earlier"); const one = await p.locator("[data-ideas] img").getAttribute("src");
  await p.getByRole("button", { name: /Show another one/ }).click(); await p.waitForTimeout(400); ok(await p.locator("[data-ideas] img").getAttribute("src") !== one, "the next tap shows another picture");
  await shot(p, `flow1_${size}`);
  await p.locator("[data-flow-story]").fill(TI); await p.locator("[data-flow-go]").click();
  ok(await stage(p, "reading", 6000), "it reads the story"); await p.waitForTimeout(1200); await shot(p, `flow2_${size}`, false);
  ok(await stage(p, "look", 45000), "3 pictures and the price, no question in between");
  await p.waitForSelector("[data-flow-price]", { timeout: 8000 }).catch(() => {});
  ok(S.started?.quick === true && S.started.hold === true && S.started.scenes.length === 6 && Boolean(S.started.device), "the 3 pictures wait for the 3D scenes"); ok(JSON.stringify(S.skip) === "[2]", `scene 2 is a 3D map, so nothing is drawn for it (${JSON.stringify(S.skip)})`);
  let t = await p.locator("main").innerText(); ok(/\$12\.40/.test(t) && /1 in 3D/.test(t), "price + what our system chose"); ok(S.order?.scenes?.[1]?.footage?.shot?.id === "map", "the 3D map is in the order"); ok(S.order?.subtitles === true && S.order.lang === "ti", "Tigrinya, with subtitles");
  ok(!S.calls.some(([m, u]) => u === "/studio/warm"), "no machine starts for somebody who only looks");
  ok(await p.locator("[data-lost-place]").count() === 1 && /ጌሳን/.test(t), "a missing place is said in a red box");
  const map = p.locator("[data-tap-map]"); await map.scrollIntoViewIfNeeded(); const bb = await map.boundingBox(); await p.mouse.click(bb.x + bb.width * 0.4, bb.y + bb.height * 0.6); await p.waitForTimeout(400); await shot(p, `flow3map_${size}`, false);
  await p.getByRole("button", { name: /It is here/ }).click(); await p.waitForTimeout(700); ok(await p.locator("[data-lost-place]").count() === 0, "tapped on the map: the box is gone"); ok(S.calls.some(([, u, d]) => u === "/studio/places" && d.learn?.lat > 0), "and it is remembered");
  ok(await fits(p), "nothing is wider than the screen"); await p.evaluate(() => scrollTo(0, 0)); await shot(p, `flow3_${size}`);
  await p.locator("[data-flow-see]").click(); await p.waitForTimeout(400); ok(await p.locator("[data-flow-3d]").count() === 1, "“See or change it” opens the 3D scenes"); await p.locator("[data-three-add] select").selectOption({ index: 1 }); await p.waitForTimeout(200); ok(await p.locator("[data-three-add]").getByText(/Use a 3D scene/).count() >= 1, "any scene can get 3D by hand"); ok(await fits(p), "… and still fits"); await shot(p, `flow3b_${size}`);
  await p.locator("[data-flow-pay]").click(); await p.waitForURL(/pay\.html/, { timeout: 8000 }).catch(() => {}); ok(/pay\.html/.test(p.url()), "pay → the payment page"); ok(S.saved?.scenes?.length === 6 && S.saved.pvId === S.set.id, "his film was saved before");
  // he comes back: Stripe tells our server a little later
  await p.goto(`http://localhost:4100/studio/create/?paid=${S.set.id}`); await p.waitForTimeout(2500); ok(/checking/i.test(await p.locator("main").innerText()), "back from paying: “we are checking it”");
  S.set.approved = S.set.paid = true; S.prepaid = [{ set: S.set.id, usd: 12.4, title: "x", kind: "docu" }];
  ok(await stage(p, "all", 15000), "paid → all pictures"); await p.waitForTimeout(5500); t = await p.locator("main").innerText(); ok(/Paid/.test(t) && /0 of 10 changes used/.test(t), "Paid, 10 changes are in the price"); ok(await p.locator("[data-flow-pic]").count() === 6, "all 6 scenes");
  ok(!/\+ \$/.test(await p.locator("[data-flow-make]").locator("..").innerText()), "nothing more to pay"); ok(await fits(p), "nothing is wider than the screen"); await shot(p, `flow4_${size}`);
  await p.locator('[data-flow-pic="1"]').click(); await p.waitForTimeout(500); ok(/Change the picture of scene 1/.test(await p.locator("body").innerText()), "tap a picture → change it"); await shot(p, `flow4b_${size}`, false); await p.getByRole("button", { name: "Close" }).first().click();
  await p.locator("[data-flow-wrong]").click(); await p.getByLabel("What should change?").fill("scene 1 at night"); await p.getByLabel("Send").click(); await p.waitForTimeout(2500); ok(S.redraw >= 1, "“Something wrong?” in his own words → the picture is drawn again"); await p.waitForTimeout(5000);
  ok(await p.locator("[data-flow-make]").isEnabled(), "the film can be made"); await p.locator("[data-flow-make]").click(); await p.waitForTimeout(2500);
  ok(S.job?.scenes?.length === 6 && S.job.pv_ids?.[0] === S.set.id && S.job.scenes[1].footage?.shot, "one tap → the film is ordered, with its paid picture set"); ok(/\/studio\/video\//.test(p.url()), "→ the page that shows the progress");
  await ctx.close();
}
console.log("\nonly when our AI is not sure");
{ const { p, ctx } = await open(1280, 900, "/studio/create/", { guess: { sure: false, kind: "movie" } }); await p.locator("[data-flow-story]").fill(TI); await p.locator("[data-flow-go]").click(); ok(await stage(p, "ask", 6000), "one question with pictures"); await shot(p, "flow_ask", false); await p.locator('[data-flow-answer="docu"]').click(); ok(await stage(p, "look", 45000), "one tap → on it goes"); await ctx.close(); }
console.log("\nan idea, an ad, a voice");
{ const { p, ctx, S } = await open(1280, 900, "/studio/create/", { guess: { idea: true, kind: "movie" } }); await p.locator("[data-flow-story]").fill("a story about Keren market"); await p.locator("[data-flow-go]").click(); ok(await stage(p, "look", 45000), "our AI writes the story"); ok(S.calls.some(([, u]) => u === "/studio/write") && S.started.scenes.length === 2, "… and makes its scenes"); await ctx.close(); }
{ const { p, ctx } = await open(1280, 900, "/studio/create/", { guess: { idea: true, kind: "ad" } }); await p.locator("[data-flow-story]").fill("an ad for my coffee shop"); await p.locator("[data-flow-go]").click(); await p.waitForTimeout(1500); ok(/coffee shop/.test(await p.evaluate(() => localStorage.getItem("hehu-ad-maker") || "")) && /What do you sell/i.test(await p.locator("main").innerText()) && await p.locator("[data-flow]").count() === 0, "an ad opens the ad maker with his words"); await ctx.close(); }
{ const { p, ctx } = await open(1280, 900, "/studio/create/", { guess: { kind: "voice" } }); await p.locator("[data-flow-story]").fill(TI); await p.locator("[data-flow-go]").click(); await p.waitForTimeout(1500); ok(await p.locator("[data-flow]").count() === 0, "voice only opens its own page"); await ctx.close(); }
console.log("\nmoney");
{ const { p, ctx, S } = await open(1280, 900, "/studio/create/", { trial: true, noFree: "used" }); await p.locator("[data-flow-story]").fill(TI); await p.locator("[data-flow-go]").click(); await stage(p, "look", 45000); await p.waitForTimeout(1200); const t = await p.locator("main").innerText(); ok(/already used your 3 free pictures/.test(t) && /\$12\.40/.test(t), "no free pictures left → his scenes and the price, no error"); await shot(p, "flow_nofree"); await ctx.close(); }
for (const [who, me, set] of [["👑 the owner", { admin: true, role: "owner", areas: ["overview"], free_left: null }], ["a customer who paid for a film", { free_left: null }], ["the owner who once tapped Easy", { admin: true, free_left: null }, "0"]]) for (const w of [1280, 390]) { // Jan 2: the short page is a demo for new people
  const { p, ctx } = await open(w, 900, "/pay.html", { me, trial: false }); if (set) await ctx.addInitScript((v) => localStorage.setItem("hehu-easy-chat", v), set);
  await p.goto("http://localhost:4100/studio/create/"); let short = 0; for (let i = 0; i < 25; i++) { short += await p.locator("[data-flow]").count().catch(() => 0); await p.waitForTimeout(100); }
  const t = await p.locator("main").innerText(); ok(short === 0 && /💬 Easy/.test(t) && /🎛️ Editor/.test(t) && !/🍰|💬 Chat/.test(t), `${who} (${w}): Easy and Editor on top, the short page never shows, not even for a blink`);
  await p.getByRole("button", { name: "🎛️ Editor" }).first().click(); await p.waitForTimeout(500); ok(/💬 Easy/.test(await p.locator("main").innerText()), "… Editor opens, the switch stays"); await p.getByRole("button", { name: "💬 Easy" }).first().click(); await p.waitForTimeout(500); ok(await p.locator("[data-flow]").count() === 0 && await p.locator("textarea, input[type=text]").count() > 0, "… and back to Easy"); await shot(p, `normal_${w}`, false); await ctx.close(); }
{ const { p, ctx, S } = await open(1280, 900, "/studio/create/", {}); S.prepaid = [{ set: "1230-000000-aaaaaa", usd: 9, title: "Old film" }]; await p.reload(); await p.waitForTimeout(1800); ok(await p.locator("[data-prepaid-left]").count() === 1, "a paid film that was not made is never forgotten"); p.on("dialog", (d) => d.accept()); await p.locator("[data-prepaid-left] button").click(); await p.waitForTimeout(1500); ok(/9\.50 is back as credit/.test(await p.locator("main").innerText()), "the rest comes back as credit"); await ctx.close(); }
console.log("\na visitor without an account");
{ const { p, ctx } = await open(390, 844, "/studio/create/", { key: false }); await p.locator("[data-flow-story]").fill(TI); await p.locator("[data-flow-go]").click(); await p.waitForTimeout(600); ok(/free account/i.test(await p.locator("body").innerText()), "his pictures → the free account window"); await shot(p, "flow_signup", false);
  ok(/ጋላባት/.test(await p.evaluate(() => localStorage.getItem("hehu-guest-draft") || "")), "his story waits for him"); await p.evaluate((k) => localStorage.setItem(k, "beta"), KEY); await p.goto("http://localhost:4100/studio/create/"); ok(await stage(p, "reading", 8000) || await stage(p, "look", 40000), "after sign-up his pictures start by themselves"); await ctx.close(); }
console.log("\nlanguages");
for (const [id, word] of [["ti", "ፊልምካ ብዛዕባ እንታይ እዩ"], ["so", "Filimkaagu muxuu"], ["sw", "Filamu yako inahusu"], ["am", "ፊልምዎ ስለ ምንድን"]]) { const { p, ctx } = await open(390, 844, "/studio/create/"); await p.locator("[data-ui-lang]").selectOption(id); await p.waitForTimeout(300); ok((await p.locator("main").innerText()).includes(word) && await fits(p), `${id}: the screens change with one tap`); await p.reload(); await p.waitForTimeout(1200); ok((await p.locator("main").innerText()).includes(word), `${id}: remembered`); await ctx.close(); }
{ const { p, ctx } = await open(1280, 900, "/studio/create/", { lang: "sw-KE" }); ok(/Filamu yako/.test(await p.locator("main").innerText()), "a Swahili browser starts in Swahili"); await ctx.close(); }
console.log("\nthe other two ways are still there");
{ const { p, ctx } = await open(1280, 900, "/studio/create/"); await p.getByRole("button", { name: /choose everything myself/ }).click(); await p.locator("[data-flow-chat]").click(); await p.waitForTimeout(800); ok(/What do you want to make/.test(await p.locator("main").innerText()), "the chat with its questions"); await p.getByRole("button", { name: /🍰 Easy/ }).first().click(); await p.waitForTimeout(500); ok(await stage(p, "story", 3000), "and back"); await p.getByRole("button", { name: /choose everything myself/ }).click(); await p.getByRole("button", { name: /Editor with every button/ }).click(); await p.waitForTimeout(700); ok(/What would you like to make/.test(await p.locator("main").innerText()), "the Editor"); await ctx.close(); }
await b.close(); srv.close();
console.log(bad ? `\n❌ ${bad} problem(s)` : "\n✅ the Easy screens are a piece of cake"); process.exit(bad ? 1 : 0);
