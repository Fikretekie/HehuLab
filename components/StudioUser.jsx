"use client";

import { useEffect, useState } from "react";
import { currentUser, signOut } from "./auth";
import { getMe } from "./studioApi";

// Studio header: "Log in · Try it free" when nobody is logged in, or "👤 Name (→ My videos) · Log out" when someone is.
export default function StudioUser() {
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
        <a href="/studio/try/" className="btn-brand px-5 py-2.5">Try it free</a>
      </>
    );
  }
  return (
    <span className="flex items-center gap-2">
      {team && <a href="/admin/" className="text-xl hover:text-brand" title="HehuLab Owner page" aria-label="Owner page">⚙️</a>}
      <a href="/studio/my/" className="chip" title={`${user.email} · My videos`}>👤 {user.name}</a>
      <a href="/account/" className="chip" title="My plan and Studio credit">⭐ My plan</a>
      <button className="text-muted hover:text-brand" onClick={() => { signOut(); try { sessionStorage.removeItem("hehu.team"); } catch {} window.location.href = "/studio/"; }}>Log out</button>
    </span>
  );
}
