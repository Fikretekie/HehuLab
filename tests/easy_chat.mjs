// 🤖 Robot customer for the Easy chat (Dec 29, Fik: "if you keep forgetting, build a script"). It opens EVERY kind of video like a real customer and
// fails when the chat asks for something it knows already. Run before every push:  npx next build && node tests/easy_chat.mjs
// Pretend server: nothing is paid, nothing leaves this computer. Needs playwright (PLAYWRIGHT=/path/to/playwright/index.mjs).
import fs from "fs"; import http from "http"; import path from "path"; import { fileURLToPath } from "url";
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, "../out"), SHOTS = process.env.SHOTS || "";
const KEY = fs.readFileSync(path.join(here, "../components/studioApi.js"), "utf8").match(/KEY_STORE\s*=\s*"([^"]+)"/)[1];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json" };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]), f = path.join(root, u.endsWith("/") ? `${u}index.html` : u);
  if (u === "/studio-config.json") return r.end('{"api":"https://api.test"}');
  fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader("content-type", TYPES[path.extname(f)] || "application/octet-stream"); r.end(d); });
}).listen(4100);
const exe = ["/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", "/opt/pw-browsers/chromium-1243/chrome-linux/chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"].find((e) => fs.existsSync(e));
const b = await chromium.launch(exe ? { executablePath: exe } : {});
const TI = "ኩሉ ዓይኒ ናብ ጋላባት እዩ ዝጥምት ዘሎ።\n\nሰራዊት ሱዳን ናብ ዶካ ገጹ ይምለስ ኣሎ። እቲ ውግእ ኣብ ዶብ እዩ።\n\nናይ ሎሚ ዜና ከምዚ ይመስል።";
const AM = "ሰዎች በመንገድ ላይ ነበሩ። ከተማው ውስጥ ብዙ ሰው አለ። ይህ ታሪክ እውነት ነው።";
const EN = "The goat went to the market. It was happy and it ate all of the bread.";
let bad = 0;
const ok = (yes, what) => { if (!yes) bad++; console.log(yes ? "  ✅" : "  ❌", what); };

async function open(w, h, url, me = {}) {
  const ctx = await b.newContext({ viewport: { width: w, height: h } }), hehu = [], wrote = [];
  const cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
  await ctx.route("https://api.test/**", async (r) => {
    const q = r.request(), u = q.url().replace("https://api.test", ""), m = q.method(); let a = {};
    if (m === "OPTIONS") return r.fulfill({ status: 200, headers: cors });
    if (u === "/studio/me" || u === "/studio/admin/me") a = { email: "f@x", name: "Fik", admin: true, role: "owner", areas: ["overview"], can_order: true, status: "approved", plan: "", brand: {}, ...me };
    else if (u === "/studio/me/draft") a = m === "POST" ? { ok: true } : { draft: null, previous: null };
    else if (u === "/studio/voices") a = { voices: [{ id: "w5", name: "Senait", sex: "f", public: true }, { id: "m1", name: "Liban", sex: "m", public: true }] };
    else if (u === "/studio/hehu") { hehu.push(q.postData()); a = { say: "What kind of video do you want?", chips: ["📰 News", "🎞️ A documentary"], actions: [] }; } // (an AI that forgets: the page must not)
    else if (u === "/studio/write") { wrote.push(JSON.parse(q.postData())); a = { title: "Keren", scenes: [{ text: "ከረን ጽብቕቲ ከተማ እያ።", draw: "x" }, { text: "ዕዳጋኣ ዓቢ እዩ።", draw: "x" }] }; }
    else if (u === "/studio/titles") a = { titles: ["A", "B"] };
    else if (u === "/studio/footage") a = { id: "abcdefabcdef", status: "done", offers: [] };
    else if (u === "/studio/music") a = { tracks: [] };
    return r.fulfill({ status: 200, headers: { ...cors, "content-type": "application/json" }, body: JSON.stringify(a) });
  });
  const p = await ctx.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 160)}`));
  await ctx.addInitScript((k) => { localStorage.setItem(k, "beta"); localStorage.setItem("hehu-ui-mode", "easy"); }, KEY);
  await p.goto(`http://localhost:4100${url}`); await p.waitForTimeout(1800);
  return { p, ctx, hehu, wrote };
}
const box = (p) => p.locator("textarea").first();
const say = async (p, t) => { await box(p).fill(t); await box(p).press("Enter"); await p.waitForTimeout(900); };
const last = async (p) => (await p.locator("main").innerText());
const wantsKind = (t) => /What do you want to make\?|What kind of video/.test(t.slice(t.lastIndexOf("👉") - 700)); 
const narr = (t) => /Who should narrate|Which voice should narrate/.test(t);

const CHAT = [["news", "Daily news", /photos for your news/], ["docu", "Documentaries", /logo/i], ["docu3d", "3D films", /3D scene/], ["movie", "Short movies", /logo/i], ["cartoon", "Animation · cartoon story", /logo/i], ["lesson", "Animation · kids lesson", /logo/i]];
if (!process.env.QUICK) for (const [w, h, size] of [[1280, 900, "computer"], [390, 844, "phone"]]) {
  for (const [id, name, after] of CHAT) {
    console.log(`\n${size} · ${name}`);
    const { p, ctx, hehu } = await open(w, h, "/studio/create/");
    if (id === "news") {
      const n = await p.locator("main button:has(span.text-xl)").count(); ok(n === 10, `all 10 kinds are in the chat (${n})`);
      if (size === "computer") ok(await p.locator("main button:has(span.text-xl)").evaluateAll((l) => l.every((x) => { const r = x.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; })), "all of them fit on one screen");
      ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing is wider than the screen");
      if (SHOTS) await p.screenshot({ path: `${SHOTS}/kinds_${size}.png` });
    }
    await p.getByRole("button", { name: new RegExp(name.replace("·", ".")) }).first().click(); await p.waitForTimeout(700);
    let t = await last(p); ok(/Now paste your (script|news) here/.test(t) && !wantsKind(t), "tap the kind → it asks for the script");
    if (SHOTS && id === "docu") await p.screenshot({ path: `${SHOTS}/script_${size}.png` });
    await say(p, TI); t = await last(p);
    ok(narr(t) && !wantsKind(t), "paste the script → it asks who narrates"); ok(/Voice language: Tigrinya/.test(t), "it hears Tigrinya from the script"); ok(hehu.length === 0, "no AI question in between");
    if (SHOTS && id === "docu") await p.screenshot({ path: `${SHOTS}/voice_${size}.png` });
    await p.getByRole("button", { name: /Senait/ }).first().click(); await p.waitForTimeout(900);
    t = await last(p); ok(after.test(t.slice(-900)) && !wantsKind(t), "narrator → the next question");
    await ctx.close();
  }
}
console.log("\nkinds with their own page");
for (const [name, sees] of [["Ads", /What do you sell/i], ["Voice only", /MP3|voice/i], ["Book → audio", /chapter/i], ["Series & seasons", /Episodes per season/i]]) {
  const { p, ctx } = await open(1280, 900, "/studio/create/");
  await p.getByRole("button", { name: new RegExp(name) }).first().click(); await p.waitForTimeout(1500);
  const t = await last(p); if (SHOTS) await p.screenshot({ path: `${SHOTS}/own_${name.slice(0, 3)}.png` }); ok(sees.test(t), `${name} opens`); await ctx.close();
}
console.log("\na card on the Studio home page");
for (const [url, name] of [["?kind=docu", "Documentaries"], ["?kind=news", "Daily news"], ["?kind=movie", "Short movies"], ["?kind=anim", "Animation"], ["?kind=docu&three=1", "3D films"]]) {
  const { p, ctx } = await open(1280, 900, `/studio/create/${url}`); let t = await last(p);
  ok(t.includes(`${name}`) && /Now paste your/.test(t) && !wantsKind(t), `${url} → the script at once`); await say(p, TI); t = await last(p); ok(narr(t) && !wantsKind(t), `${url} → narrator`); await ctx.close();
}
console.log("\ntyped, not tapped");
{
  let x = await open(1280, 900, "/studio/create/"); await say(x.p, "documentary"); let t = await last(x.p); ok(/Now paste your script/.test(t), "typed “documentary” → the script"); 
  await say(x.p, EN); t = await last(x.p); ok(narr(t) && /Voice language: English/.test(t), "a SHORT typed script is the script, in English"); ok(!x.hehu.length, "no AI"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/"); await say(x.p, AM.repeat(4)); t = await last(x.p); ok(/What should I make from it/.test(t) && /Amharic/.test(t), "script first, no kind → it asks the kind ONCE");
  await x.p.getByRole("button", { name: /Documentaries/ }).click(); await x.p.waitForTimeout(700); t = await last(x.p); ok(narr(t), "… then the narrator, never the script again"); 
  await x.p.getByRole("button", { name: /Change the language/ }).click(); await x.p.waitForTimeout(500); await x.p.getByRole("button", { name: /Tigrinya/ }).last().click(); await x.p.waitForTimeout(700); t = await last(x.p); ok(narr(t) && /Not Tigrinya/.test(t), "change the language → narrator again"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/?kind=docu"); await say(x.p, "write about Keren market"); t = await last(x.p); ok(/finished script, or an idea/.test(t), "an idea instead of a script → it asks which");
  await x.p.getByRole("button", { name: /It is an idea/ }).click(); await x.p.waitForTimeout(500); await x.p.getByRole("button", { name: /Tigrinya/ }).last().click(); await x.p.waitForTimeout(1200); t = await last(x.p);
  ok(x.wrote.length === 1 && x.wrote[0].lang === "ti" && x.wrote[0].kind === "docu", `our AI writes it once, right kind + language ${JSON.stringify(x.wrote[0] || {}).slice(0, 90)}`); ok(narr(t), "… then the narrator"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/"); await say(x.p, "Make a documentary about the coffee ceremony in Tigrinya"); t = await last(x.p); ok(/Shall I write it in Tigrinya/.test(t), "kind + idea + language in one sentence → one tap"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/"); await say(x.p, "How does this work?"); t = await last(x.p); ok(/Ads/.test(t) && x.hehu.length === 1, "a question → the AI answers, the cards stay"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/?kind=movie"); await say(x.p, "How long can it be?"); t = await last(x.p); ok(/paste your script here/i.test(t.slice(-900)), "a question at the script → answered, the script question stays"); await x.ctx.close();
}
await b.close(); srv.close();
console.log(bad ? `\n❌ ${bad} problem(s): do NOT push` : "\n✅ The Easy chat remembers everything it was told"); process.exit(bad ? 1 : 0);
