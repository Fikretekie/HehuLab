"use client";

import { useEffect, useState } from "react";
import SiteHeader from "../../../components/SiteHeader";
import StudioKeyBox from "../../../components/StudioKeyBox";
import { LIBRARY_GROUPS, libraryList, libraryAdd, libraryEdit, libraryDelete, getKey } from "../../../components/studioApi";

// 📸 HehuLab picture library (Fik, Dec 7): our own culture photos — jebena, zuria, injera, camels…
// Each photo can have an explanation (optional) and a group. Creators pick them in Studio → Create → Pictures,
// and later the explanations teach our AI to make pictures that know our culture.

const groupOf = (id) => LIBRARY_GROUPS.find((g) => g.id === id) || LIBRARY_GROUPS[LIBRARY_GROUPS.length - 1];

export default function PictureLibrary() {
  const [items, setItems] = useState([]);
  const [counts, setCounts] = useState({});
  const [filter, setFilter] = useState("");
  const [drafts, setDrafts] = useState([]); // new photos waiting: {file, url, caption, group}
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null); // {id, caption, group}
  const [hasKey, setHasKey] = useState(false);

  const load = async () => {
    setError("");
    try {
      const r = await libraryList();
      setItems(r.items || []);
      setCounts(r.counts || {});
    } catch (e) {
      setError(e.message);
    }
  };
  useEffect(() => {
    setHasKey(Boolean(getKey()));
    load();
  }, []);

  const addFiles = (files) => {
    const imgs = [...files].filter((f) => f.type.startsWith("image/")).slice(0, 30);
    setDrafts((d) => [...d, ...imgs.map((file) => ({ file, url: URL.createObjectURL(file), caption: "", group: filter || "other" }))]);
  };
  const setDraft = (i, patch) => setDrafts((d) => d.map((x, k) => (k === i ? { ...x, ...patch } : x)));

  const saveAll = async () => {
    setError("");
    try {
      for (let i = 0; i < drafts.length; i++) {
        setBusy(`Saving photo ${i + 1} of ${drafts.length}…`);
        await libraryAdd(drafts[i].file, drafts[i].caption.trim(), drafts[i].group);
      }
      drafts.forEach((d) => URL.revokeObjectURL(d.url));
      setDrafts([]);
      await load();
    } catch (e) {
      setError(e.message);
    }
    setBusy("");
  };

  const saveEdit = async () => {
    setError("");
    try {
      await libraryEdit(editing.id, { caption: editing.caption.trim(), group: editing.group });
      setEditing(null);
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const remove = async (it) => {
    if (!window.confirm("Delete this photo from the library? This cannot be undone.")) return;
    try {
      await libraryDelete(it.id);
      await load();
    } catch (e) {
      setError(e.message);
    }
  };

  const shown = filter ? items.filter((it) => it.group === filter) : items;
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  const noCaption = items.filter((it) => !it.caption).length;

  return (
    <main className="min-h-screen bg-soft">
      <SiteHeader area="studio" />
      <div className="mx-auto max-w-6xl px-6 py-10">
        <div className="mb-6 flex items-start justify-between gap-4">
          <div>
            <h1 className="text-4xl font-bold">📸 Picture library</h1>
            <p className="mt-2 max-w-2xl text-lg text-muted">
              Our own culture photos for every creator. Add a short explanation if you can (optional) — it helps people find the photo,
              and later it teaches our AI what a jebena or a zuria looks like.
            </p>
          </div>
          <StudioKeyBox onChange={(k) => { setHasKey(k); load(); }} />
        </div>

        {!hasKey && (
          <div className="card mb-6 p-5 text-lg">🔑 Press <b>Beta key</b> at the top right and paste the Studio key to see and add photos.</div>
        )}
        {error && <div className="card mb-6 border-accent p-4 font-bold text-accent">⚠️ {error}</div>}

        {/* Add photos */}
        <label
          className="card mb-6 flex cursor-pointer flex-col items-center justify-center border-dashed p-8 text-center hover:border-brand"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}
        >
          <span className="mb-1 text-4xl">➕</span>
          <span className="text-lg font-extrabold">Add photos — drop them here, or click to choose</span>
          <span className="text-sm text-muted">JPG or PNG · up to 30 at a time · explanation optional</span>
          <input type="file" accept="image/jpeg,image/png,image/webp" multiple className="hidden"
            onChange={(e) => { addFiles(e.target.files); e.target.value = ""; }} />
        </label>

        {drafts.length > 0 && (
          <section className="card mb-8 p-5">
            <h2 className="mb-1 text-2xl font-bold">New photos ({drafts.length})</h2>
            <p className="mb-4 text-muted">Pick a group and write what is in the photo (Tigrinya, English or both). You can leave the explanation empty.</p>
            <div className="grid gap-4 md:grid-cols-2">
              {drafts.map((d, i) => (
                <div key={d.url} className="flex gap-3 rounded-2xl border-2 border-line p-3">
                  <img src={d.url} alt="" className="h-28 w-40 flex-none rounded-xl object-cover" />
                  <div className="flex min-w-0 flex-1 flex-col gap-2">
                    <select className="input py-1.5" value={d.group} onChange={(e) => setDraft(i, { group: e.target.value })}>
                      {LIBRARY_GROUPS.map((g) => <option key={g.id} value={g.id}>{g.icon} {g.name}</option>)}
                    </select>
                    <textarea className="input flex-1 py-1.5" rows={2} maxLength={300}
                      placeholder={`Explanation (optional) — e.g. ${groupOf(d.group).hint}`}
                      value={d.caption} onChange={(e) => setDraft(i, { caption: e.target.value })} />
                  </div>
                  <button className="self-start text-muted hover:text-accent" aria-label="Remove"
                    onClick={() => { URL.revokeObjectURL(d.url); setDrafts(drafts.filter((_, k) => k !== i)); }}>✕</button>
                </div>
              ))}
            </div>
            <div className="mt-4 flex items-center gap-3">
              <button className="btn-brand" disabled={Boolean(busy)} onClick={saveAll}>
                {busy || `💾 Save ${drafts.length} photo${drafts.length > 1 ? "s" : ""} to the library`}
              </button>
              {!busy && <button className="btn-line" onClick={() => { drafts.forEach((d) => URL.revokeObjectURL(d.url)); setDrafts([]); }}>Cancel</button>}
            </div>
          </section>
        )}

        {/* Groups */}
        <div className="mb-5 flex flex-wrap gap-2">
          <button className={`chip ${!filter ? "border-brand text-brand" : ""}`} onClick={() => setFilter("")}>All · {total}</button>
          {LIBRARY_GROUPS.map((g) => (
            <button key={g.id} className={`chip ${filter === g.id ? "border-brand text-brand" : ""}`} onClick={() => setFilter(g.id)}>
              {g.icon} {g.name} · {counts[g.id] || 0}
            </button>
          ))}
        </div>
        {noCaption > 0 && <p className="mb-4 text-sm text-muted">💡 {noCaption} photo{noCaption > 1 ? "s have" : " has"} no explanation yet — press ✏️ to add one when you have time.</p>}

        {/* The library */}
        {shown.length === 0 ? (
          <div className="card p-10 text-center text-lg text-muted">
            {hasKey ? "No photos here yet. Add the first one above! ☕" : "Photos show here after you add the beta key."}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            {shown.map((it) => (
              <div key={it.id} className="card overflow-hidden p-0">
                <img src={it.url} alt={it.caption || groupOf(it.group).name} className="aspect-video w-full object-cover" />
                {editing?.id === it.id ? (
                  <div className="flex flex-col gap-2 p-3">
                    <select className="input py-1.5" value={editing.group} onChange={(e) => setEditing({ ...editing, group: e.target.value })}>
                      {LIBRARY_GROUPS.map((g) => <option key={g.id} value={g.id}>{g.icon} {g.name}</option>)}
                    </select>
                    <textarea className="input py-1.5" rows={3} maxLength={300} placeholder="Explanation (optional)"
                      value={editing.caption} onChange={(e) => setEditing({ ...editing, caption: e.target.value })} />
                    <div className="flex gap-2">
                      <button className="btn-brand py-1.5" onClick={saveEdit}>Save</button>
                      <button className="btn-line py-1.5" onClick={() => setEditing(null)}>Cancel</button>
                    </div>
                  </div>
                ) : (
                  <div className="p-3">
                    <div className="mb-1 text-xs font-extrabold text-muted">{groupOf(it.group).icon} {groupOf(it.group).name}</div>
                    <p className={`min-h-[2.5rem] text-sm ${it.caption ? "" : "italic text-muted"}`}>{it.caption || "No explanation yet"}</p>
                    <div className="mt-2 flex gap-3 text-sm font-extrabold">
                      <button className="text-brand" onClick={() => setEditing({ id: it.id, caption: it.caption || "", group: it.group })}>✏️ Edit</button>
                      <button className="text-accent" onClick={() => remove(it)}>🗑 Delete</button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
