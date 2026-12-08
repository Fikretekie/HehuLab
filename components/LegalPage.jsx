import SiteHeader from "./SiteHeader";

// Shared look for the Privacy and Terms pages (public, readable, desktop first).
export default function LegalPage({ title, updated, children }) {
  return (
    <>
      <SiteHeader />
      <main className="bg-soft">
        <article className="mx-auto max-w-3xl px-6 py-12 leading-relaxed [&_h2]:mb-2 [&_h2]:mt-8 [&_h2]:text-2xl [&_h2]:font-bold [&_li]:mb-1 [&_p]:mb-3 [&_ul]:mb-3 [&_ul]:list-disc [&_ul]:pl-6">
          <h1 className="text-4xl font-bold">{title}</h1>
          <p className="mt-2 text-muted">Last updated: {updated}</p>
          {children}
        </article>
      </main>
    </>
  );
}
