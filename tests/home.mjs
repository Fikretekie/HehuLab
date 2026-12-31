// 🤖 Robot customer for the Studio home page (Dec 31): type an idea → it stands in the chat; every card opens; no page is wider than the screen; no yellow left.
// Run:  npx next build && node tests/home.mjs      (SHOTS=folder saves pictures; pretend server, nothing leaves this computer)
import fs from "fs"; import http from "http"; import path from "path"; import { fileURLToPath } from "url";
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "../out"), SHOTS = process.env.SHOTS || "";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg", ".mp4": "video/mp4" };
http.createServer((q, r) => { const u = decodeURIComponent(q.url.split("?")[0]), f = path.join(root, u.endsWith("/") ? `${u}index.html` : u);
  if (u === "/studio-config.json") return r.end('{"api":"https://api.test"}');
  fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader("content-type", TYPES[path.extname(f)] || "application/octet-stream"); r.end(d); }); }).listen(4105);
const exe = ["/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", "/opt/pw-browsers/chromium-1243/chrome-linux/chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"].find((e) => fs.existsSync(e));
const b = await chromium.launch(exe ? { executablePath: exe } : {});
let bad = 0; const ok = (y, what) => { if (!y) bad++; console.log(y ? "  ✅" : "  ❌", what); };
const film = { url: "/images/3d/preview.mp4", title: "" }, SAMPLES = { news: film, ad: film, docu: film, movie: film, anim: film, voice: film };
for (const [w, h, size] of [[1440, 1000, "computer"], [390, 844, "phone"]]) for (const full of [true, false]) {
  console.log(`\n${size}, ${full ? "with" : "without"} example films`);
  const c = await b.newContext({ viewport: { width: w, height: h } });
  await c.route("https://api.test/**", (r) => r.fulfill({ status: 200, headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "*" }, contentType: "application/json", body: JSON.stringify(r.request().url().includes("/samples") ? { samples: full ? SAMPLES : {} } : {}) }));
  const p = await c.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 160)}`));
  await p.goto("http://localhost:4105/studio/"); await p.waitForTimeout(1500);
  if (SHOTS) await p.screenshot({ path: `${SHOTS}/home_${size}_${full ? "films" : "empty"}.png`, fullPage: true });
  const H = await p.evaluate(() => document.documentElement.scrollHeight); if (size === "computer") ok(H < 2100, `short page: ${H} px (was 3,398)`);
  const cards = p.getByRole("button", { name: /see an example and more/ }); ok(await cards.count() === 9 && await p.getByText("Help me choose").count() === 1, "9 cards + Help me choose");
  for (let i = 0; i < 9; i++) { await cards.nth(i).click(); const d = p.getByRole("dialog"); if (!(await d.getByText("You give:").isVisible() && await d.getByRole("link", { name: /Sign up to make this/ }).isVisible())) ok(false, `card ${i + 1} does not open`); await p.keyboard.press("Escape"); await p.waitForTimeout(60); }
  ok(await p.getByRole("dialog").count() === 0, "every card opens with everything about it, Esc closes it");
  await p.getByRole("button", { name: "See the difference" }).click(); ok(await p.getByRole("dialog").getByText("Use it for").isVisible(), "AI video or 3D opens"); await p.getByRole("button", { name: "✕ Close" }).click();
  if (full) { await p.getByLabel("What video do you want to make?").fill("ዶክመንታሪ ብዛዕባ ከረን"); await p.keyboard.press("Enter"); await p.waitForURL(/create/); await p.waitForTimeout(1500);
    ok(await p.locator("textarea").evaluateAll((l) => l.some((x) => x.value === "ዶክመንታሪ ብዛዕባ ከረን")), "the typed idea stands in the Easy chat, not sent by itself"); }
  { const asked = []; p.on("request", (r) => r.url().includes("/samples") && asked.push(r.url())); await p.goto("http://localhost:4105/studio/"); await p.waitForTimeout(900); // 🌍 Dec 31
    for (const [id, word] of [["ti", "እንታይ ቪድዮ"], ["so", "Muuqaal noocee"], ["sw", "Unataka kutengeneza"], ["am", "ምን ዓይነት ቪዲዮ"]]) { await p.locator("[data-ui-lang]").first().selectOption(id); await p.waitForTimeout(350); ok((await p.locator("h1").innerText()).includes(word) && asked.some((x) => x.endsWith(`lang=${id}`)) && await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${id}: the words and the examples change with one tap`); if (SHOTS && id === "so") await p.screenshot({ path: `${SHOTS}/home_so_${size}.png`, fullPage: true }); }
    await p.locator("[data-ui-lang]").first().selectOption("en"); }
  for (const u of ["/", "/studio/", "/studio/info/", "/studio/signup/", "/studio/login/", "/studio/make/", "/studio/library/", "/account/", "/education/"]) {
    await p.goto(`http://localhost:4105${u}`); await p.waitForTimeout(500);
    const x = await p.evaluate(() => { const y = /rgb\((24[0-9]|25[0-5]), (1[89][0-9]|20[0-9]), (6[0-9]|[78][0-9])\)/; return { wide: document.documentElement.scrollWidth > innerWidth, yellow: [...document.querySelectorAll("*")].some((e) => { const s = getComputedStyle(e); return y.test(s.backgroundColor) || y.test(s.color) || y.test(s.borderTopColor); }) }; });
    if (x.wide || x.yellow) ok(false, `${u}${x.wide ? " is wider than the screen" : ""}${x.yellow ? " still has yellow" : ""}`);
  }
  await c.close();
}
console.log(bad ? `\n❌ ${bad} problem(s)` : "\n✅ The home page works"); process.exit(bad ? 1 : 0);
