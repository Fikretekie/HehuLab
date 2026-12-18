"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import SiteHeader from "./SiteHeader";
import { PRICE, money, saveAccount } from "./Account";
import { promoCheck, rememberPromo, applyRememberedPromo, rememberSignupAbout, applySignupAbout, guessCountry, COUNTRIES } from "./studioApi";
import { authReady, signUp, confirmSignUp, resendCode, signIn, forgotPassword, resetPassword, socialReady, socialStart, socialFinish } from "./auth";

// Sign up and Log in share this page: social buttons on top (Google, Apple), then email.
// DEMO: nothing is sent anywhere yet. Real accounts come with AWS Cognito (Google and Apple need their own app keys).

const Google = () => (
  <svg width="22" height="22" viewBox="0 0 48 48" aria-hidden="true">
    <path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3 0 5.8 1.1 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z" />
    <path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3 0 5.8 1.1 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z" />
    <path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z" />
    <path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z" />
  </svg>
);
const Facebook = () => (
  <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
    <path fill="#fff" d="M24 12a12 12 0 1 0-13.9 11.9v-8.4H7.1V12h3V9.4c0-3 1.8-4.7 4.5-4.7 1.3 0 2.7.2 2.7.2v2.9h-1.5c-1.5 0-2 .9-2 1.9V12h3.4l-.5 3.5h-2.9v8.4A12 12 0 0 0 24 12z" />
  </svg>
);
const Apple = () => (
  <svg width="20" height="22" viewBox="0 0 384 512" aria-hidden="true">
    <path fill="currentColor" d="M318.7 268.7c-.2-36.7 16.4-64.4 50-84.8-18.8-26.9-47.2-41.7-84.7-44.6-35.5-2.8-74.3 20.7-88.5 20.7-15 0-49.4-19.7-76.4-19.7C63.3 141.2 4 184.8 4 273.5q0 39.3 14.4 81.2c12.8 36.7 59 126.7 107.2 125.2 25.2-.6 43-17.9 75.8-17.9 31.8 0 48.3 17.9 76.4 17.9 48.6-.7 90.4-82.5 102.6-119.3-65.2-30.7-61.7-90-61.7-91.9zm-56.6-164.2c27.3-32.4 24.8-61.9 24-72.5-24.1 1.4-52 16.4-67.9 34.9-17.5 19.8-27.8 44.3-25.6 71.9 26.1 2 49.9-11.4 69.5-34.3z" />
  </svg>
);

// area="studio": the same form for Studio creators (its own menu, wording and links).
export default function AuthForm({ mode, area = "edu" }) {
  const signup = mode === "signup";
  const studio = area === "studio";
  const base = studio ? "/studio" : "";
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [note, setNote] = useState("");
  // Studio uses REAL accounts (AWS Cognito) once studio_auth.sh has run; the kids' side is still a demo.
  const [real, setReal] = useState(false);
  const [stage, setStage] = useState("form"); // form · code (check your email) · forgot · reset
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [promo, setPromo] = useState(""); // 🎁 Studio promo code (from a link ?promo=CODE or typed)
  const [promoInfo, setPromoInfo] = useState(null);
  const [country, setCountry] = useState(""); // 👤 sign-up: country (guessed, changeable) + what they came for
  const [product, setProduct] = useState("studio");
  // 🔞 Dec 17: the Studio (and its AI writer) is for adults only — needed by our AI providers' terms
  const [adult, setAdult] = useState(false);
  const needAdult = signup && (studio || product === "studio" || product === "both");
  // ⭐ came from a plan button (?product=education|studio|both): that choice is already ticked
  useEffect(() => {
    const p = new URLSearchParams(window.location.search).get("product");
    if (["studio", "education", "both"].includes(p)) setProduct(p);
  }, []);
  // where a new account goes first: Studio → make a video · Education / both → pick the plan
  const firstStop = (name) => (product === "studio" ? `/studio/create/?welcome=${encodeURIComponent(name || "")}` : `/account/?plan=${product}`);
  useEffect(() => {
    if (!studio) return;
    authReady().then(setReal);
    setCountry(guessCountry());
    const fromLink = new URLSearchParams(window.location.search).get("promo");
    if (fromLink) setPromo(fromLink.toUpperCase());
    // back from Google / Facebook: finish the login here
    const qs = new URLSearchParams(window.location.search);
    if (qs.get("code")) {
      setBusy(true);
      setNote("Logging you in…");
      socialFinish(qs.get("code"), qs.get("state"))
        .then(async (u) => { await applyRememberedPromo(); await applySignupAbout(); router.replace(`/studio/create/?welcome=${encodeURIComponent(u?.name || "")}`); })
        .catch((e) => { setNote(e.message); setBusy(false); });
    } else if (qs.get("error")) {
      setNote("The login was stopped. You can try again, or use your email.");
    }
  }, [studio]);

  async function run(fn) {
    setBusy(true);
    setNote("");
    try {
      await fn();
    } catch (e) {
      if (e.message === "NOT_CONFIRMED") {
        await resendCode(email).catch(() => {});
        setStage("code");
        setNote("Please confirm your email first. We just sent you a new code.");
      } else setNote(e.message);
    }
    setBusy(false);
  }
  useEffect(() => {
    if (!studio || promo.trim().length < 3) return setPromoInfo(null);
    const t = setTimeout(() => promoCheck(promo).then(setPromoInfo), 400);
    return () => clearTimeout(t);
  }, [promo, studio]);
  const logIn = () => run(async () => {
    if (promo.trim()) rememberPromo(promo);
    const u = await signIn(email, password);
    await applyRememberedPromo();
    await applySignupAbout();
    router.push(`/studio/create/?welcome=${encodeURIComponent(u.name || "")}`);
  });

  function done(account) {
    saveAccount({ ...account, since: new Date().toISOString().slice(0, 10) });
    // New families choose a plan; returning families go straight to learning.
    router.push(studio ? "/studio/create/" : signup ? "/checkout/" : "/app/");
  }

  function social(provider) {
    if (needAdult && !adult) return setNote("Please tick “I'm 18 or older” first — the Studio is for adults.");
    if (real) {
      return socialReady(provider).then((ok) =>
        ok ? (promo.trim() && rememberPromo(promo), signup && rememberSignupAbout({ country, product }), socialStart(provider)) : setNote(`${provider} login is coming very soon. For now, please use your email below.`));
    }
    setNote(`${provider} sign-in is a demo for now. It works for real once HehuLab is online.`);
    setTimeout(() => done({ name: name || "Parent", email: email || `demo@${provider.toLowerCase()}`, provider }), 900);
  }

  function submit(e) {
    e.preventDefault();
    if (needAdult && !adult) return setNote("Please tick “I'm 18 or older” — the Studio is for adults.");
    if (real) {
      if (signup) return run(async () => {
        if (promo.trim()) rememberPromo(promo);
        rememberSignupAbout({ country, product });
        await signUp(email, password, name);
        setStage("code");
        setNote(`We sent a 6-number code to ${email}. Type it below.`);
      });
      return logIn();
    }
    if (password.length < 8) return setNote("Please use at least 8 letters or numbers for the password.");
    done({ name: name || email.split("@")[0], email, provider: "email" }); // the password is never stored
  }

  return (
    <>
      <SiteHeader area={area} />
      <main className="bg-soft">
        <div className="wrap grid items-center gap-10 py-14 md:grid-cols-[1fr_0.9fr]">
          <section className="card mx-auto w-full max-w-lg p-8">
            <p className="eyebrow text-brand">
              {studio ? (signup ? "🎬 HehuLab Studio · for creators" : "🎬 HehuLab Studio") : signup ? "For parents and grown-up learners" : "Welcome back"}
            </p>
            <h1 className="mt-1 text-4xl font-bold">
              {studio ? (signup ? "Create your Studio account" : "Log in to Studio") : signup ? "Create your family account" : "Log in"}
            </h1>
            <p className="mt-2 text-muted">
              {studio
                ? signup ? "Free to join. Pay only for the videos you make." : "Your videos, your look and your pictures are waiting."
                : signup ? "One account for the whole family. Add each child after." : "Pick up where you left off."}
            </p>

            <div className="mt-6 grid gap-3">
              <button type="button" onClick={() => social("Google")} className="btn-line w-full">
                <Google /> Continue with Google
              </button>
              <button type="button" onClick={() => social("Facebook")} className="btn w-full bg-[#1877F2] text-white hover:bg-[#0f63d6]">
                <Facebook /> Continue with Facebook
              </button>
              <button type="button" onClick={() => social("Apple")} className="btn w-full bg-ink text-white hover:bg-black">
                <Apple /> Continue with Apple
              </button>
            </div>

            <div className="my-6 flex items-center gap-3 text-sm font-bold text-muted">
              <span className="h-0.5 flex-1 bg-line" /> or with email <span className="h-0.5 flex-1 bg-line" />
            </div>

            {real && stage !== "form" ? (
              <form className="grid gap-4" onSubmit={(e) => {
                e.preventDefault();
                if (stage === "code") return run(async () => { await confirmSignUp(email, code); await signIn(email, password).then(async () => { await applyRememberedPromo(); await applySignupAbout(); router.push(firstStop(name)); }).catch(() => { setStage("form"); setNote("✅ Email confirmed! Now log in."); }); });
                if (stage === "forgot") return run(async () => { await forgotPassword(email); setStage("reset"); setNote(`If ${email} has an account, we sent it a code.`); });
                if (stage === "reset") return run(async () => { await resetPassword(email, code, password); await logIn(); });
              }}>
                <h2 className="text-2xl font-bold">
                  {stage === "code" ? "📬 Check your email" : stage === "forgot" ? "Forgot your password?" : "Make a new password"}
                </h2>
                <label className="grid gap-1.5 font-extrabold">
                  Email
                  <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" disabled={stage === "code"}
                    className="rounded-2xl border-2 border-line px-4 py-3 font-semibold outline-none focus:border-brand" />
                </label>
                {stage !== "forgot" && (
                  <label className="grid gap-1.5 font-extrabold">
                    The code from the email
                    <input value={code} onChange={(e) => setCode(e.target.value)} required inputMode="numeric" autoComplete="one-time-code"
                      className="rounded-2xl border-2 border-line px-4 py-3 text-2xl font-bold tracking-[0.4em] outline-none focus:border-brand" />
                  </label>
                )}
                {stage === "reset" && (
                  <label className="grid gap-1.5 font-extrabold">
                    New password
                    <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} autoComplete="new-password"
                      className="rounded-2xl border-2 border-line px-4 py-3 font-semibold outline-none focus:border-brand" />
                    <span className="text-sm font-semibold text-muted">At least 8 letters, with at least one number</span>
                  </label>
                )}
                {note && <p role="status" className="rounded-2xl bg-accent-soft px-4 py-3 text-sm font-bold text-accent">{note}</p>}
                <button type="submit" disabled={busy} className="btn-brand w-full text-lg">
                  {busy ? "One moment…" : stage === "code" ? "Confirm my email" : stage === "forgot" ? "Send me a code" : "Save and log in"}
                </button>
                <div className="flex justify-between text-sm font-bold">
                  {stage === "code" ? (
                    <button type="button" className="text-brand" onClick={() => run(async () => { await resendCode(email); setNote("A new code is on its way."); })}>Send a new code</button>
                  ) : <span />}
                  <button type="button" className="text-muted" onClick={() => { setStage("form"); setNote(""); }}>← Back</button>
                </div>
              </form>
            ) : (
            <form onSubmit={submit} className="grid gap-4">
              {signup && (
                <label className="grid gap-1.5 font-extrabold">
                  Your name
                  <input value={name} onChange={(e) => setName(e.target.value)} required autoComplete="name"
                    className="rounded-2xl border-2 border-line px-4 py-3 font-semibold outline-none focus:border-brand" />
                </label>
              )}
              <label className="grid gap-1.5 font-extrabold">
                Email
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email"
                  className="rounded-2xl border-2 border-line px-4 py-3 font-semibold outline-none focus:border-brand" />
              </label>
              <label className="grid gap-1.5 font-extrabold">
                Password
                <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8}
                  autoComplete={signup ? "new-password" : "current-password"}
                  className="rounded-2xl border-2 border-line px-4 py-3 font-semibold outline-none focus:border-brand" />
                {signup && <span className="text-sm font-semibold text-muted">At least 8 letters, with at least one number</span>}
              </label>
              {!signup && (
                <button type="button" className="-mt-2 text-left text-sm font-bold text-brand"
                  onClick={() => (real ? (setStage("forgot"), setNote("")) : setNote("Password reset works once accounts are switched on."))}>
                  Forgot password?
                </button>
              )}
              {note && <p role="status" className="rounded-2xl bg-accent-soft px-4 py-3 text-sm font-bold text-accent">{note}</p>}
              {(studio || real) && signup && (
                <div className="grid grid-cols-2 gap-3">
                  <label className="grid gap-1.5 font-extrabold">
                    Country
                    <select value={country} onChange={(e) => setCountry(e.target.value)}
                      className="rounded-2xl border-2 border-line px-4 py-3 font-semibold outline-none focus:border-brand">
                      <option value="">Choose…</option>
                      {COUNTRIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </label>
                  <div className="grid gap-1.5 font-extrabold sm:col-span-2">
                    What would you like?
                    <div className="grid grid-cols-3 gap-2">
                      {[["education", "📚", "Learning", "for my child"], ["studio", "🎬", "Making videos", "pay per video"], ["both", "⭐", "Both", "save $4 a month"]].map(([id, icon, name, note]) => (
                        <button key={id} type="button" onClick={() => setProduct(id)}
                          className={`rounded-2xl border-2 px-3 py-3 text-center ${product === id ? "border-brand bg-soft" : "border-line"}`}>
                          <span className="block text-2xl">{icon}</span>
                          <b className="block">{name}</b>
                          <span className="text-xs font-semibold text-muted">{note}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              )}
              {studio && signup && (
                <label className="grid gap-1.5 font-extrabold">
                  🎁 Promo code <span className="-mt-1 text-sm font-semibold text-muted">(optional)</span>
                  <input value={promo} onChange={(e) => setPromo(e.target.value.toUpperCase())} placeholder="for example SELAM-AMEN"
                    className="rounded-2xl border-2 border-line px-4 py-3 font-semibold uppercase outline-none focus:border-brand" />
                  {promoInfo?.valid && <span className="text-sm font-bold text-good">✅ {promoInfo.text}{promoInfo.from ? ` · from ${promoInfo.from}` : ""}</span>}
                  {promoInfo && !promoInfo.valid && promoInfo.error && <span className="text-sm font-bold text-accent">{promoInfo.error}</span>}
                </label>
              )}
              {needAdult && (
                <label className="flex items-start gap-3 font-bold">
                  <input type="checkbox" required checked={adult} onChange={(e) => setAdult(e.target.checked)} className="mt-1 h-5 w-5" />
                  <span>🔞 I'm 18 or older <span className="block text-sm font-semibold text-muted">The Studio and its AI writer are for adults. Children learn in Education with a parent's account.</span></span>
                </label>
              )}
              <button type="submit" disabled={busy} className="btn-brand w-full text-lg">{busy ? "One moment…" : signup ? "Create account" : "Log in"}</button>
            </form>
            )}

            <p className="mt-5 text-center font-semibold text-muted">
              {signup ? "Already have an account? " : "New to HehuLab? "}
              <Link href={signup ? `${base}/login/` : `${base}/signup/`} className="font-extrabold text-brand">
                {signup ? "Log in" : "Create an account"}
              </Link>
            </p>
            {signup && (
              <p className="mt-3 text-center text-xs text-muted">
                By creating an account you agree to the Terms and Privacy policy. {studio ? "Videos made with AI are marked “Made with AI”." : "We never show ads to children."}
              </p>
            )}
          </section>

          {studio ? (
            <aside className="hidden md:block">
              <div className="card p-8">
                <p className="text-5xl">🎬</p>
                <h2 className="mt-3 text-3xl font-bold">Make videos in our languages</h2>
                <ul className="mt-5 space-y-3 text-lg font-bold">
                  <li>📰 News, stories, ads and documentaries</li>
                  <li>🎙️ AI voices in Tigrinya, more languages coming</li>
                  <li>📸 Your own pictures, or our culture library</li>
                  <li>💳 Pay per video, from {"$"}5 · no monthly plan needed</li>
                </ul>
              </div>
            </aside>
          ) : (
        <aside className="hidden md:block">
              <img src="/images/rodas.jpg" alt="Rodas, the AI teacher, smiling in a white zuria"
                className="aspect-[4/5] w-full max-w-sm rounded-[28px] border-[6px] border-white object-cover" />
              <ul className="mt-6 space-y-2 text-lg font-bold">
                <li>⭐ A short placement test finds the right level</li>
                <li>🎮 Games, stories and lessons for every grade</li>
                <li>📬 A report for parents every Friday</li>
                <li>💳 {money(PRICE)} a month per child · cancel any time</li>
              </ul>
            </aside>
          )}
        </div>
      </main>
    </>
  );
}
