"use client";

import { useEffect, useState } from "react";

import { ChalkHeading, Loading } from "@/components/bits";
import { AIBadge, WhyList } from "@/components/AI";
import { UploadList } from "@/components/UploadList";
import { api, CLASS_LABEL, naira } from "@/lib/api";
import { useRequire } from "@/lib/session";

type Lists = Awaited<ReturnType<typeof api.adminLists>>;
type Row = Lists["classes"][string][number];

const GROUPS = [
  { key: "risk", title: "At risk of changing", hint: "Parents should not rely on passing these down.", test: (p: number) => p < 0.5, bar: "bg-alert", open: false },
  { key: "likely", title: "Likely to stay", hint: "Probably still needed next year.", test: (p: number) => p >= 0.5 && p < 0.75, bar: "bg-gold", open: false },
  { key: "safe", title: "Very likely to stay", hint: "Safe to pass down.", test: (p: number) => p >= 0.75, bar: "bg-leaf", open: false },
];

function BookRow({ r, bar }: { r: Row; bar: string }) {
  return (
    <li className="flex items-center gap-4 px-4 py-3">
      <div className="min-w-0 flex-1">
        <p className="font-semibold leading-snug">{r.title}</p>
        <p className="text-sm text-ink-soft">{r.subject}{r.survivor ? ", on last year's list too" : ", new this year"}</p>
        <WhyList why={r.why} chance={r.keep_p} />
      </div>
      <div className="w-24 shrink-0 text-right">
        <p className="text-sm font-bold tabular-nums">{Math.round(r.keep_p * 100)}%</p>
        <div className="mt-1 h-1.5 rounded-full bg-line"><div className={`h-full rounded-full ${bar}`} style={{ width: `${r.keep_p * 100}%` }} /></div>
      </div>
    </li>
  );
}

export default function SchoolLists() {
  const { me } = useRequire("school_admin");
  const [data, setData] = useState<Lists | null>(null);
  const [cls, setCls] = useState("JSS1");
  const [saved, setSaved] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const load = () => api.adminLists().then(setData).catch(() => {});
  useEffect(() => {
    if (me?.school) load();
  }, [me]);

  if (!data) return <Loading label="Opening the book lists…" />;
  const classes = Object.keys(data.classes).sort();
  const rows = data.classes[cls] ?? [];
  const total = rows.reduce((s, r) => s + r.new_price, 0);
  const all = Object.values(data.classes).flat();
  const riskAll = all.filter((r) => r.keep_p < 0.5).length;

  return (
    <div className="mx-auto max-w-4xl px-4 pb-24 pt-8 sm:px-6">
      <ChalkHeading sub={`The ${data.session} lists for ${me?.school?.short_name ?? "your school"}.`}>Book lists</ChalkHeading>

      <dl className="mt-6 grid grid-cols-3 gap-3">
        {[
          [String(all.length), "books across all classes"],
          [`${Math.round(data.keep_overall * 100)}%`, "stayed on the list from last session"],
          [String(riskAll), "at risk of changing next year"],
        ].map(([n, t]) => (
          <div key={t} className="rounded-2xl bg-sand p-4">
            <dt className="text-2xl font-extrabold sm:text-3xl">{n}</dt>
            <dd className="text-sm text-ink-soft">{t}</dd>
          </div>
        ))}
      </dl>

      {/* Upload: one clear action, expanded only when needed */}
      <div className="mt-6 rounded-3xl border border-line p-5">
        {uploading ? (
          <>
            <UploadList onSaved={(session) => { setSaved(session); setUploading(false); load(); }} />
            <button onClick={() => setUploading(false)} className="mt-3 text-sm font-semibold text-ink-soft hover:text-ink">Close</button>
          </>
        ) : (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="font-bold">Next session&apos;s list ready?</p>
              <p className="text-sm text-ink-soft">Upload a photo, PDF or Word file. AI reads it, you check it.</p>
            </div>
            <button onClick={() => setUploading(true)} className="stitch">Upload new list</button>
          </div>
        )}
        {saved && <p className="mt-3 rounded-xl bg-leaf-tint px-4 py-3 font-semibold text-leaf">The {saved} list is live. Parents see it in their plans now.</p>}
      </div>

      {/* One class at a time */}
      <div className="mt-8">
        <label htmlFor="cls" className="text-sm font-semibold text-ink-soft">Class</label>
        <div className="mt-2 flex flex-wrap gap-2" role="tablist" aria-label="Class">
          {classes.map((c) => (
            <button key={c} id={c === cls ? "cls" : undefined} role="tab" aria-selected={cls === c} onClick={() => setCls(c)}
              className={`rounded-full px-4 py-2 text-sm font-semibold ${cls === c ? "bg-wine text-white" : "bg-sand hover:bg-sand-2"}`}>
              {CLASS_LABEL[c]}
            </button>
          ))}
        </div>
        <p className="mt-4 text-ink-soft">
          {CLASS_LABEL[cls]}: <strong className="text-ink">{rows.length} books</strong>, about <strong className="text-ink">{naira(total)}</strong> new per pupil.
        </p>

        <div className="mt-4 space-y-3">
          {GROUPS.map((g) => {
            const list = rows.filter((r) => g.test(r.keep_p));
            if (!list.length) return null;
            return (
              <details key={`${cls}-${g.key}`} open={g.open} className="group overflow-hidden rounded-2xl border border-line">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 hover:bg-sand">
                  <span className="flex items-center gap-3">
                    <span className={`h-3 w-3 rounded-full ${g.bar}`} aria-hidden />
                    <span>
                      <span className="block font-bold">{g.title} ({list.length})</span>
                      <span className="block text-sm text-ink-soft">{g.hint}</span>
                    </span>
                  </span>
                  <svg className="h-5 w-5 flex-none transition group-open:rotate-180" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden><path d="M6 9l6 6 6-6" /></svg>
                </summary>
                <ul className="divide-y divide-line border-t border-line">
                  {list.map((r, i) => <BookRow key={i} r={r} bar={g.bar} />)}
                </ul>
              </details>
            );
          })}
        </div>
      </div>

      <details className="mt-8 rounded-2xl bg-sand px-5 py-4">
        <summary className="cursor-pointer font-semibold"><AIBadge>Model</AIBadge> How is &quot;likely to stay&quot; worked out?</summary>
        <p className="mt-3 text-ink-soft">
          Books that stay on the list can be passed down; books that change every year can&apos;t, and parents pay full price again.
          {data.model.auc ? ` A ${data.model.name.toLowerCase()} model trained on ${data.model.n} books from how real school lists changed between sessions scores each book. In testing it put books in the right order ${Math.round(data.model.auc * 100)}% of the time (AUC ${data.model.auc.toFixed(2)}), against ${Math.round((data.model.baseline_auc ?? 0.5) * 100)}% for a simple per-subject average.` : ""}
        </p>
      </details>
    </div>
  );
}
