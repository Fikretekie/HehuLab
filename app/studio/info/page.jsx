import Link from "next/link";
import SiteHeader from "../../../components/SiteHeader";
import StudioPrices from "../../../components/StudioPrices";

// 🎬 HehuLab Studio — "How it works & prices" (Dec 14: moved here from the Studio home, which Fik wanted simple:
// only the services, each with its info, sign up and a small video). Nothing removed — the menu links here.

const STEPS = [
  { n: 1, pic: "✍️", title: "Write your news", text: "Type or paste each news story. One box for each story." },
  { n: 2, pic: "🖼️", title: "Add pictures and your logo", text: "We tell you how many pictures fit each story. Your logo sits in the corner." },
  { n: 3, pic: "🎙️", title: "Pick a voice", text: "Choose an AI voice, or use your own recording." },
  { n: 4, pic: "▶️", title: "Watch, fix, download", text: "Watch it first. Change anything you like, then download and upload to YouTube." },
];

const FOR = [
  { pic: "📺", title: "YouTube creators", text: "Daily news, explainers and stories for your community, without a studio or a camera." },
  { pic: "🏪", title: "Small businesses", text: "Ads for your shop, restaurant or event, in the languages your customers speak." },
  { pic: "👨‍👩‍👧", title: "Families and communities", text: "Celebrations, history and culture, told in our own languages for the next generation." },
];

const FAQ = [
  ["Is there a free try?", "Yes. Make a short news, documentary or movie (up to 3 parts) with your logo and pictures, for free, before you buy anything."],
  ["Do I need a camera or editing skills?", "No. You bring the words and pictures; the Studio puts them together into a video."],
  ["Can I use my own voice?", "Yes. In the News Builder you can add your own recording for each story instead of the AI voice."],
  ["Will I know the price before anything is made?", "Always. Every order shows its price first. If a video cannot be made, you are not charged."],
  ["Can I change something after I see it?", "Yes. Go back to any step, add or remove pictures, fix the text, and make it again."],
  ["Is it labeled as AI?", "Yes. Every video says “Made with AI”. Our presenters and voices are made by AI — never a real person's face or voice without their written OK."],
];

export default function StudioInfo() {
  return (
    <>
      <SiteHeader area="studio" />
      <main className="pb-24">
        {/* 2b. Free try */}
        <section className="wrap py-6">
          <div className="flex flex-wrap items-center justify-between gap-6 rounded-xl3 border-2 border-good/50 bg-good/10 p-8">
            <div>
              <p className="mb-1 text-3xl font-bold">🎁 Try it free first</p>
              <p className="text-lg text-muted">Make a short news, documentary or movie with your own logo and pictures. No account, no card.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link href="/studio/try/#news" className="btn-brand">📰 News</Link>
              <Link href="/studio/try/#docu" className="btn-brand">🎞️ Documentary</Link>
              <Link href="/studio/try/#movie" className="btn-brand">🎬 Short movie</Link>
            </div>
          </div>
        </section>

        {/* 3. How daily news works */}
        <section id="how" className="wrap scroll-mt-6 py-14">
          <div className="card p-8 lg:p-12">
            <p className="chip mb-4">📰 Daily news</p>
            <h2 className="mb-2 text-4xl font-bold">How it works: 4 easy steps</h2>
            <p className="mb-10 text-lg text-muted">Your first news video takes about 10 minutes. After that, even less.</p>
            <ol className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
              {STEPS.map((s) => (
                <li key={s.n} className="relative">
                  <div className="mb-4 flex items-center gap-3">
                    <span className="flex h-12 w-12 items-center justify-center rounded-full bg-brand font-display text-xl font-bold text-white">{s.n}</span>
                    <span className="text-3xl" aria-hidden="true">{s.pic}</span>
                  </div>
                  <h3 className="mb-1 text-xl font-bold">{s.title}</h3>
                  <p className="text-muted">{s.text}</p>
                </li>
              ))}
            </ol>
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <Link href="/studio/create/?kind=news" className="btn-brand px-7 text-lg">Try it now →</Link>
              <span className="text-muted">Add intro, outro and short breaks between stories too.</span>
            </div>
          </div>
        </section>

        {/* 4. Who it is for */}
        <section className="wrap py-10">
          <h2 className="mb-8 text-4xl font-bold">Made for our community</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {FOR.map((f) => (
              <div key={f.title} className="card p-6">
                <span className="mb-3 block text-4xl" aria-hidden="true">{f.pic}</span>
                <h3 className="mb-1 text-xl font-bold">{f.title}</h3>
                <p className="text-muted">{f.text}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 6. Prices, simply */}
        <section id="prices" className="wrap scroll-mt-6 py-10">
          <StudioPrices />
        </section>

        {/* 7. Questions */}
        <section className="wrap py-10">
          <h2 className="mb-6 text-4xl font-bold">Questions</h2>
          <div className="grid gap-3 lg:grid-cols-2">
            {FAQ.map(([q, a]) => (
              <details key={q} className="card group p-5">
                <summary className="cursor-pointer list-none text-lg font-bold">
                  <span className="mr-2 inline-block text-brand transition group-open:rotate-90">▸</span>{q}
                </summary>
                <p className="mt-3 text-muted">{a}</p>
              </details>
            ))}
          </div>
        </section>

        {/* 8. Last call */}
        <section className="wrap pt-10">
          <div className="rounded-xl3 bg-brand p-10 text-center text-white lg:p-14">
            <h2 className="mb-3 text-4xl font-bold">Ready to make your first news?</h2>
            <p className="mb-8 text-lg text-white/85">Write it, add your pictures, and watch it come to life.</p>
            <div className="flex flex-wrap justify-center gap-3">
              <Link href="/studio/try/" className="btn-sun px-8 text-lg">🎁 Try it free</Link>
              <Link href="/studio/create/?kind=news" className="btn-line border-white/40 bg-transparent px-8 text-lg text-white">📰 Make my daily news</Link>
            </div>
          </div>
          <p className="mt-8 text-center">
            <Link href="/education/" className="font-extrabold text-brand hover:underline">📚 Go to HehuLab Education →</Link>
          </p>
        </section>
      </main>
      <footer className="bg-ink text-white">
        <div className="wrap flex flex-wrap justify-between gap-4 py-8 text-sm">
          <span className="font-display text-xl font-bold">HehuLab Studio</span>
          <span>Our presenters and voices are made by AI. Every video is marked “Made with AI”.</span>
          <span>Mesob International · <Link href="/privacy/" className="underline">Privacy</Link> · <Link href="/terms/" className="underline">Terms</Link></span>
        </div>
      </footer>
    </>
  );
}
