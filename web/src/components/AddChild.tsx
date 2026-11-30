"use client";

import { useEffect, useState } from "react";

import { api, ApiError, cap, CLASS_LABEL, type Options, type SchoolInfo } from "@/lib/api";

import { ErrorNote } from "./bits";
import { StartSchool } from "./StartSchool";

/** Tiles that look like labels on exercise-book covers, used instead of pills. */
function Tiles<T extends string>({ name, value, options, onChange, label }: {
  name: string; value: T | ""; options: { id: T; label: string }[]; onChange: (v: T) => void; label: string;
}) {
  return (
    <fieldset>
      <legend className="font-bold">{label}</legend>
      <div className="mt-2 flex flex-wrap gap-2">
        {options.map((o) => (
          <label key={o.id}
            className={`cursor-pointer rounded-[4px] border-2 px-3 py-2 font-bold ${value === o.id ? "border-wine bg-wine text-white" : "border-line bg-paper hover:border-ink/40"}`}>
            <input type="radio" name={name} value={o.id} checked={value === o.id} onChange={() => onChange(o.id)} className="sr-only" />
            {o.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

const NEXT_CLASSES = ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"];

export function AddChild({ onDone, onCancel }: { onDone: () => void; onCancel?: () => void }) {
  const [schools, setSchools] = useState<SchoolInfo[]>([]);
  const [school, setSchool] = useState<SchoolInfo | null>(null);
  const [opts, setOpts] = useState<Options | null>(null);
  const [name, setName] = useState("");
  const [next, setNext] = useState("");
  const [language, setLanguage] = useState("");
  const [religion, setReligion] = useState("");
  const [stream, setStream] = useState("");
  const [size, setSize] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    api.schools().then((list) => {
      setSchools(list);
      // Came from a school's WhatsApp invite? Pick that school.
      let invited: string | null = null;
      try { invited = localStorage.getItem("pio-school"); } catch { /* private mode */ }
      const s = list.find((x) => x.slug === invited);
      if (s) setSchool(s);
    }).catch(() => setError("Couldn't load schools."));
  }, []);
  useEffect(() => {
    if (school) api.options(school.slug).then(setOpts).catch(() => {});
  }, [school]);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!school) return setError("Choose your child's school.");
    if (!name.trim()) return setError("What's your child's name?");
    if (!next) return setError("Which class is your child going into?");
    setBusy(true);
    try {
      await api.addChild({ name, school_id: school.id, next_class: next, language, religion, stream, uniform_size: size });
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't save.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={save} className="grid gap-6 rounded-xl border border-line bg-paper p-4 sm:p-5">
      <div className="gingham -mx-4 -mt-4 sm:-mx-5 sm:-mt-5 h-3 rounded-t-[10px]" aria-hidden />
      <p className="font-sign text-2xl">Add a child</p>

      <fieldset>
        <legend className="font-bold">School</legend>
        <div className="mt-2 grid gap-2">
          {schools.map((s) => (
            <label key={s.id} className={`flex cursor-pointer items-center gap-3 rounded-2xl border-2 p-3 ${school?.id === s.id ? "border-wine" : "border-line"}`}>
              <input type="radio" name="school" checked={school?.id === s.id} onChange={() => setSchool(s)} className="sr-only" />
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded font-sign text-white" style={{ background: s.colour }}>{s.short_name[0]}</span>
              <span>
                <span className="block font-bold leading-tight">{s.name}</span>
                <span className="block text-sm text-ink-soft">{[s.city, s.state].filter(Boolean).join(", ")}</span>
                {s.status === "starting" && (
                  <span className="block text-sm text-biro">Getting started: {s.families ?? 0} of {s.launch_target} families</span>
                )}
              </span>
            </label>
          ))}
        </div>
        {adding ? (
          <div className="mt-3">
            <StartSchool onCancel={() => setAdding(false)} onCreated={(s) => {
              setSchools((list) => [...list, s]);
              setSchool(s);
              setAdding(false);
            }} />
          </div>
        ) : (
          <p className="mt-3 text-sm">
            School not here?{" "}
            <button type="button" className="biro-link" onClick={() => setAdding(true)}>Add it with its book list</button>
          </p>
        )}
      </fieldset>

      <label className="block">
        <span className="font-bold">Child&apos;s first name</span>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Tolu"
          className="mt-2 w-full rounded-2xl border-2 border-line px-4 py-3 focus:border-wine" />
      </label>

      {school && (
        <>
          <Tiles name="next" label="Going into (September)" value={next} onChange={setNext}
            options={(opts?.classes ?? NEXT_CLASSES).map((c) => ({ id: c, label: CLASS_LABEL[c] }))} />
          {!!opts?.languages.length && (
            <Tiles name="lang" label="Nigerian language they take" value={language} onChange={setLanguage}
              options={opts.languages.map((l) => ({ id: l, label: cap(l) }))} />
          )}
          {!!opts?.religions.length && (
            <Tiles name="rel" label="Religious studies" value={religion} onChange={setReligion}
              options={opts.religions.map((r) => ({ id: r, label: r.toUpperCase() }))} />
          )}
          {next.startsWith("SS") && (
            <Tiles name="stream" label="Stream" value={stream} onChange={setStream}
              options={(opts?.streams ?? []).map((s) => ({ id: s, label: cap(s) }))} />
          )}
          <Tiles name="size" label="Uniform size" value={size} onChange={setSize}
            options={(opts?.sizes ?? []).map((s) => ({ id: s, label: s }))} />
        </>
      )}

      {error && <ErrorNote>{error}</ErrorNote>}
      <div className="flex flex-wrap gap-3">
        <button className="stitch" disabled={busy}>{busy ? "Saving…" : "Save child"}</button>
        {onCancel && <button type="button" onClick={onCancel} className="stitch stitch-light">Cancel</button>}
      </div>
    </form>
  );
}
