"use client";

import { useEffect, useState } from "react";
import { currentUser, signOut } from "./auth";
import { getMe } from "./studioApi";

// Studio header: "Log in · Try it free" when nobody is logged in, or "👤 Name (→ My videos) · Log out" when someone is.
export default function StudioUser({ menu = false }) { // menu = "My plan" + the name with a small menu (My videos page, Dec 29)
  const [open, setOpen] = useState(false);
  const [user, setUser] = useState(null);
  const [team, setTeam] = useState(false); // on the HehuLab team -> show the ⚙️ Owner link
  useEffect(() => {
    try { setTeam(sessionStorage.getItem("hehu.team") === "1"); } catch {}
    if (currentUser()) {
      getMe().then((m) => {
        const on = (m.areas || []).length > 0;
        setTeam(on);
        try { sessionStorage.setItem("hehu.team", on ? "1" : "0"); } catch {}
      }).catch(() => {});
    }
    const read = () => setUser(currentUser());
    read();
    window.addEventListener("hehu-session", read);
    window.addEventListener("storage", read);
    return () => {
      window.removeEventListener("hehu-session", read);
      window.removeEventListener("storage", read);
    };
  }, []);
  if (!user) {
    return (
      <>
        <a href="/studio/login/" className="hover:text-brand">Log in</a>
        <a href="/studio/try/" className={menu ? "rounded-xl border border-line px-4 py-2 text-sm font-bold hover:border-brand hover:text-brand" : "btn-brand px-5 py-2.5"}>Try it free</a>
      </>
    );
  }
  const leave = () => { signOut(); try { sessionStorage.removeItem("hehu.team"); } catch {} window.location.href = "/studio/"; };
  if (menu) {
    const item = "block w-full rounded-lg px-3 py-2 text-left hover:bg-soft hover:text-brand";
    return (
      <span className="flex items-center gap-4">
        <a href="/account/" className="hidden whitespace-nowrap hover:text-brand sm:inline" title="My plan and Studio credit">My plan</a>
        <span className="relative" onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>
          <button type="button" aria-expanded={open} aria-haspopup="true" onClick={() => setOpen(!open)} className="flex items-center gap-2 rounded-lg border border-line bg-panel px-4 py-2 hover:border-brand">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><circle cx="12" cy="8" r="4" /><path d="M5 21v-1a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1" /></svg>
            <span className="max-w-[10rem] truncate">{user.name}</span><span aria-hidden="true" className="text-xs">⌄</span>
          </button>
          {open && <button type="button" tabIndex={-1} aria-label="Close the menu" className="fixed inset-0 z-30 cursor-default" onClick={() => setOpen(false)} />}
          {open && (
            <span className="absolute right-0 z-40 mt-2 block w-52 rounded-xl border border-line bg-panel p-1.5 shadow-2xl">
              <span className="block truncate px-3 py-1.5 text-xs text-muted">{user.email}</span>
              {team && <a href="/admin/" className={item}>⚙️ Owner page</a>}
              <a href="/account/" className={item}>⭐ My plan</a>
              <button type="button" className={item} onClick={leave}>Log out</button>
            </span>
          )}
        </span>
      </span>
    );
  }
  return (
    <span className="flex items-center gap-2">
      {team && <a href="/admin/" className="text-xl hover:text-brand" title="HehuLab Owner page" aria-label="Owner page">⚙️</a>}
      <a href="/studio/my/" className="chip" title={`${user.email} · My videos`}>👤 {user.name}</a>
      <a href="/account/" className="chip" title="My plan and Studio credit">⭐ My plan</a>
      <button className="text-muted hover:text-brand" onClick={leave}>Log out</button>
    </span>
  );
}
