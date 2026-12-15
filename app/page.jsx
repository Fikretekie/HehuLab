import Link from "next/link";

// 🚪 HehuLab front door (Dec 15, 2026 — Fik: "two pages, hehulab/education and hehulab/studio").
// Two big doors, nothing else: 📚 Education (kids learn our languages with Rodas) · 🎬 Studio (make videos).
// The full pages live at /education/ and /studio/ (everything that was on the old home is on /education/).

const DOORS = [
  {
    href: "/education/",
    pic: "/images/hero.jpg",
    alt: "A girl learning the fidel on a tablet with Rodas",
    eyebrow: "📚 HehuLab Education",
    title: "Kids learn our languages",
    text: "Tigrinya, Amharic, Somali and Swahili — letters, words, math and bedtime stories with Rodas, our AI teacher.",
    go: "Start learning →",
  },
  {
    href: "/studio/",
    pic: "/images/rodas.jpg",
    alt: "Rodas, also our AI news presenter, in a white zuria",
    eyebrow: "🎬 HehuLab Studio",
    title: "Make videos in our languages",
    text: "News, ads, documentaries, movies and cartoons — type an idea, our AI writes, draws, speaks and edits it.",
    go: "Open the Studio →",
  },
];

export default function FrontDoor() {
  return (
    <main className="min-h-screen">
      <header className="wrap flex items-center gap-2.5 py-6">
        <span className="rounded-xl bg-brand px-2.5 py-0.5 font-geez text-lg font-bold text-white">ሀሁ</span>
        <span className="font-display text-2xl font-bold text-ink">HehuLab</span>
      </header>
      <section className="wrap pb-16 pt-4">
        <h1 className="mb-2 text-center text-5xl font-bold">Welcome to HehuLab</h1>
        <p className="mb-10 text-center text-lg text-muted">Our languages, made for the next generation — by people and our own AI.</p>
        <div className="grid gap-8 md:grid-cols-2">
          {DOORS.map((d) => (
            <Link key={d.href} href={d.href} className="card group flex flex-col overflow-hidden p-0 no-underline transition hover:-translate-y-1 hover:border-brand">
              <div className="aspect-[16/10] overflow-hidden bg-soft">
                <img src={d.pic} alt={d.alt} className="h-full w-full object-cover transition duration-500 group-hover:scale-105" />
              </div>
              <div className="flex flex-1 flex-col p-7">
                <p className="eyebrow text-brand">{d.eyebrow}</p>
                <h2 className="mt-1 text-3xl font-bold text-ink">{d.title}</h2>
                <p className="mb-6 mt-2 text-lg text-muted">{d.text}</p>
                <span className="btn-brand mt-auto self-start px-6">{d.go}</span>
              </div>
            </Link>
          ))}
        </div>
        <p className="mt-10 text-center text-sm text-muted">
          🤖 Made with HehuLab AI: our teachers, voices, pictures and videos are made by our own AI, built from real family voices.
        </p>
      </section>
      <footer className="wrap flex flex-wrap justify-between gap-2 border-t border-line py-6 text-sm text-muted">
        <span>© HehuLab · Mesob International</span>
        <span><a href="/privacy/" className="hover:text-ink">Privacy</a> · <a href="/terms/" className="hover:text-ink">Terms</a></span>
      </footer>
    </main>
  );
}
