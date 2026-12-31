import Link from "next/link";
import SiteHeader from "../../../components/SiteHeader";
import StudioFooter from "../../../components/StudioFooter";
import StudioPrices from "../../../components/StudioPrices";

// 🎬 HehuLab Studio — "How it works & prices" (Dec 14: moved here from the Studio home, which Fik wanted simple:
// only the services, each with its info, sign up and a small video). Nothing removed — the menu links here.

const STEPS = [
  { n: 1, pic: "✍️", title: "Paste your story", text: "Or type your idea in a few words. One box, any language." },
  { n: 2, pic: "🖼️", title: "See 3 pictures and the price", text: "Three pictures of your own story, free. We choose the narrator, 3D, music and subtitles; you can change it all." },
  { n: 3, pic: "💳", title: "Pay, then look at every picture", text: "We draw all pictures. Tap one that is wrong and say what should change. 10 changes are in the price." },
  { n: 4, pic: "▶️", title: "Get your film", text: "We make it and email you. Watch it, download it and put it on YouTube, Facebook or TikTok." },
];

const FOR = [
  { pic: "📺", title: "YouTube creators", text: "Daily news, explainers and stories for your community, without a studio or a camera." },
  { pic: "🏪", title: "Small businesses", text: "Ads for your shop, restaurant or event, in the languages your customers speak." },
  { pic: "👨‍👩‍👧", title: "Families and communities", text: "Celebrations, history and culture, told in our own languages for the next generation." },
];

const FAQ = [
  ["Is there a free try?", "Yes. You get 3 pictures of your own story for free, once for each person, without a card. You also see your scenes and the exact price before you pay."],
  ["Do I need a camera or editing skills?", "No. You bring the words and pictures; the Studio puts them together into a video."],
  ["What if I change my mind after I paid?", "As long as we did not start making the film, you can stop. You pay only the pictures that are drawn already. The rest stays on your account as credit for another film."],
  ["Will I know the price before anything is made?", "Always. Every order shows its price first. If a video cannot be made, you are not charged."],
  ["Can I change something after I see it?", "Yes. You can change every picture before we make the film. After it is ready you can edit it, and you pay only for the parts you change."],
  ["Is it labeled as AI?", "Yes. Every video says “Made with AI”. Our presenters and voices are made by AI — never a real person's face or voice without their written OK."],
];

export default function StudioInfo() {
  return (
    <>
      <SiteHeader area="studio" />
      <main className="pb-12">
        {/* 2b. Free try */}
        <section className="wrap-studio py-6">
          <div className="flex flex-wrap items-center justify-between gap-6 rounded-xl3 border-2 border-good/50 bg-good/10 p-8">
            <div>
              <p className="mb-1 text-3xl font-bold">🎁 Try it free first</p>
              <p className="text-lg text-muted">3 pictures of your own story, free. You need a free account, no card.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link href="/studio/try/#news" className="btn-brand">📰 News</Link>
              <Link href="/studio/try/#docu" className="btn-brand">🎞️ Documentary</Link>
              <Link href="/studio/try/#movie" className="btn-brand">🎬 Short movie</Link>
            </div>
          </div>
        </section>

        {/* 3. How daily news works */}
        <section id="how" className="wrap-studio scroll-mt-6 py-8">
          <div className="card p-8">
            <p className="chip mb-4">📰 Daily news</p>
            <h2 className="mb-2 text-4xl font-bold">How it works: 4 easy steps</h2>
            <p className="mb-7 text-lg text-muted">Your first news video takes about 10 minutes. After that, even less.</p>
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
            <div className="mt-7 flex flex-wrap items-center gap-4">
              <Link href="/studio/create/?kind=news" className="btn-brand px-7 text-lg">Try it now →</Link>
              <span className="text-muted">Add intro, outro and short breaks between stories too.</span>
            </div>
          </div>
        </section>

        {/* 4. Who it is for */}
        <section className="wrap-studio py-6">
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
        <section id="prices" className="wrap-studio scroll-mt-6 py-6">
          <StudioPrices />
        </section>

        {/* 7. Questions */}
        <section className="wrap-studio py-6">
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
        <section className="wrap-studio pt-6">
          <div className="rounded-xl3 border border-brand/50 bg-gradient-to-br from-[#12305c] to-[#0c1a30] p-10 text-center">
            <h2 className="mb-3 text-4xl font-bold">Ready to make your first news?</h2>
            <p className="mb-8 text-lg text-muted">Write it, add your pictures, and watch it come to life.</p>
            <div className="flex flex-wrap justify-center gap-3">
              <Link href="/studio/try/" className="btn-brand px-8 text-lg">🎁 Try it free</Link>
              <Link href="/studio/create/?kind=news" className="btn-line bg-transparent px-8 text-lg">📰 Make my daily news</Link>
            </div>
          </div>
          <p className="mt-8 text-center">
            <Link href="/education/" className="font-extrabold text-brand hover:underline">📚 Go to HehuLab Education →</Link>
          </p>
        </section>
      </main>
      <StudioFooter />
    </>
  );
}
