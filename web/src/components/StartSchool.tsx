"use client";

import { useState } from "react";

import { api, type SchoolInfo } from "@/lib/api";

import { UploadList } from "./UploadList";

/** A parent whose school isn't on PassItOn adds it: name the school, upload its book list, check, publish. */
export function StartSchool({ onCreated, onCancel }: { onCreated: (s: SchoolInfo) => void; onCancel: () => void }) {
  const [name, setName] = useState("");
  const [city, setCity] = useState("");
  const [state, setState] = useState("");
  const named = name.trim().length >= 4;

  return (
    <div className="-mx-2 grid gap-4 rounded-2xl border-2 border-dashed border-biro/40 bg-wall p-3 sm:mx-0 sm:p-4">
      <div>
        <p className="font-bold">Add your school</p>
        <p className="text-sm text-ink-soft">
          Upload the book list your school gave you. PassItOn reads it, you check it, and your school is ready for other
          parents to join.
        </p>
      </div>
      <label className="block">
        <span className="text-sm font-bold">School name</span>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Oakridge Model College"
          className="mt-1 w-full rounded-2xl border-2 border-line bg-paper px-3 py-2 focus:border-wine" />
      </label>
      <div className="grid grid-cols-2 gap-3">
        <label className="block">
          <span className="text-sm font-bold">Town or city</span>
          <input value={city} onChange={(e) => setCity(e.target.value)} placeholder="Akure"
            className="mt-1 w-full rounded-2xl border-2 border-line bg-paper px-3 py-2 focus:border-wine" />
        </label>
        <label className="block">
          <span className="text-sm font-bold">State</span>
          <input value={state} onChange={(e) => setState(e.target.value)} placeholder="Ondo"
            className="mt-1 w-full rounded-2xl border-2 border-line bg-paper px-3 py-2 focus:border-wine" />
        </label>
      </div>
      {named ? (
        <UploadList
          title="Upload your school's book list"
          blurb="A photo of the printed list, or the PDF or Word file from the school."
          cta="Upload the list"
          publish={async (session, items) => {
            const r = await api.startSchool({ name, city, state, session, items });
            onCreated(r.school);
            return session;
          }}
          onSaved={() => {}}
        />
      ) : (
        <p className="text-sm text-ink-soft">Write the school&apos;s name first, then upload its list.</p>
      )}
      <button type="button" onClick={onCancel} className="justify-self-start text-sm font-bold text-ink-soft hover:text-wine">
        Back to the school list
      </button>
    </div>
  );
}
