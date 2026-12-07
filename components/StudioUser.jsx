"use client";

import { useEffect, useState } from "react";
import { currentUser, signOut } from "./auth";

// Studio header: "Log in" when nobody is logged in, or "👤 Name · Log out" when someone is.
export default function StudioUser() {
  const [user, setUser] = useState(null);
  useEffect(() => {
    const read = () => setUser(currentUser());
    read();
    window.addEventListener("hehu-session", read);
    window.addEventListener("storage", read);
    return () => {
      window.removeEventListener("hehu-session", read);
      window.removeEventListener("storage", read);
    };
  }, []);
  if (!user) return <a href="/studio/login/" className="hover:text-brand">Log in</a>;
  return (
    <span className="flex items-center gap-2">
      <span className="chip" title={user.email}>👤 {user.name}</span>
      <button className="text-muted hover:text-brand" onClick={() => { signOut(); window.location.href = "/studio/"; }}>Log out</button>
    </span>
  );
}
