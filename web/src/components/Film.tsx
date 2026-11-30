"use client";

import { useEffect, useRef, useState } from "react";

export type FilmName = "overview" | "parents" | "schools" | "public-schools";

const FILMS: Record<FilmName, { title: string; poster: string; length: string }> = {
  overview: { title: "PassItOn in one minute", poster: "/photos/hero-family.jpg", length: "1 min" },
  parents: { title: "For parents, step by step", poster: "/photos/pupil-portrait.jpg", length: "1½ min" },
  schools: { title: "For schools and PTAs, step by step", poster: "/photos/pta-office.jpg", length: "1½ min" },
  "public-schools": { title: "For public schools, step by step", poster: "/photos/public-school.jpg", length: "45 sec" },
};

/** A play button that opens a narrated film (with sound and captions) in a full-screen player. */
export function FilmButton({ name, label, tone = "light", className = "" }: {
  name: FilmName; label?: string; tone?: "light" | "dark"; className?: string;
}) {
  const [open, setOpen] = useState(false);
  const f = FILMS[name];
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}
        className={`inline-flex items-center gap-3 rounded-full py-2 pl-2 pr-5 text-left font-semibold ${tone === "light" ? "bg-white text-ink shadow-[0_18px_40px_-16px_rgb(0_0_0/0.45)]" : "bg-white/10 text-white ring-1 ring-white/30"} ${className}`}>
        <span className="grid h-11 w-11 flex-none place-items-center rounded-full bg-gold">
          <svg width="14" height="16" viewBox="0 0 16 18" aria-hidden><path d="M2 1.5v15L15 9z" fill="#fff" /></svg>
        </span>
        <span className="leading-tight">{label ?? f.title}</span>
      </button>
      {open && <FilmPlayer name={name} onClose={() => setOpen(false)} />}
    </>
  );
}

const LANGS = [
  { id: "en", label: "English" },
  { id: "ha", label: "Hausa" },
  { id: "yo", label: "Yorùbá" },
  { id: "ig", label: "Igbo" },
] as const;
type Lang = (typeof LANGS)[number]["id"];

const src = (name: FilmName, lang: Lang, ext: "mp4" | "vtt") => `/videos/${name}${lang === "en" ? "" : `.${lang}`}.${ext}`;

/** Full-screen film player with a language choice (only languages whose film exists are offered). */
export function FilmPlayer({ name, onClose }: { name: FilmName; onClose: () => void }) {
  const f = FILMS[name];
  const [langs, setLangs] = useState<Lang[]>(["en"]);
  const [lang, setLang] = useState<Lang>(() => {
    try { return (localStorage.getItem("pio-film-lang") as Lang) || "en"; } catch { return "en"; }
  });
  const video = useRef<HTMLVideoElement>(null);
  const closeBtn = useRef<HTMLButtonElement>(null);
  const closeRef = useRef(onClose);
  useEffect(() => { closeRef.current = onClose; }, [onClose]);

  useEffect(() => {
    closeBtn.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && closeRef.current();
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    let live = true;
    Promise.all(LANGS.filter((l) => l.id !== "en").map(async (l) => {
      try { return (await fetch(src(name, l.id, "mp4"), { method: "HEAD" })).ok ? l.id : null; } catch { return null; }
    })).then((found) => live && setLangs(["en", ...(found.filter(Boolean) as Lang[])]));
    return () => { live = false; window.removeEventListener("keydown", onKey); document.body.style.overflow = ""; };
  }, [name]);

  const current: Lang = langs.includes(lang) ? lang : "en";
  function pick(l: Lang) {
    setLang(l);
    try { localStorage.setItem("pio-film-lang", l); } catch { /* private mode */ }
  }

  return (
    <div role="dialog" aria-modal="true" aria-label={f.title} className="fixed inset-0 z-[60] grid place-items-center bg-black/85 p-3"
      onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="w-[min(64rem,100%)] overflow-hidden rounded-3xl bg-black">
        <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-white">
          <p className="font-semibold">{f.title}</p>
          <div className="flex items-center gap-2">
            {langs.length > 1 && (
              <div role="radiogroup" aria-label="Language" className="flex rounded-full bg-white/10 p-1">
                {LANGS.filter((l) => langs.includes(l.id)).map((l) => (
                  <button key={l.id} role="radio" aria-checked={current === l.id} onClick={() => pick(l.id)}
                    className={`rounded-full px-3 py-1 text-sm ${current === l.id ? "bg-white text-ink" : "text-white/85 hover:text-white"}`}>
                    {l.label}
                  </button>
                ))}
              </div>
            )}
            <button ref={closeBtn} onClick={onClose} className="rounded-full px-3 py-1 text-sm hover:bg-white/10">Close</button>
          </div>
        </div>
        <video key={current} ref={video} src={src(name, current, "mp4")} poster={f.poster} controls autoPlay playsInline
          className="aspect-video w-full bg-black">
          <track kind="captions" src={src(name, current, "vtt")} srcLang={current} label={LANGS.find((l) => l.id === current)?.label} default />
        </video>
      </div>
    </div>
  );
}
