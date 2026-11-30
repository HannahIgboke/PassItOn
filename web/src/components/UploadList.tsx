"use client";

import { useRef, useState } from "react";

import { api, ApiError, CLASS_LABEL, naira, type ListCheck, type ListItem, type ParsedList } from "@/lib/api";

import { AIBadge } from "./AI";

import { Book, subjectColour } from "./Art";
import { ErrorNote } from "./bits";

/** Phone photos can be 5+ MB; shrink big images to ~2000px JPEG so uploads are fast and fit hosting limits. */
async function shrink(file: File): Promise<File> {
  if (!file.type.startsWith("image/") || file.size < 2_500_000) return file;
  try {
    const bmp = await createImageBitmap(file);
    const scale = Math.min(1, 2000 / Math.max(bmp.width, bmp.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bmp.width * scale);
    canvas.height = Math.round(bmp.height * scale);
    canvas.getContext("2d")!.drawImage(bmp, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/jpeg", 0.85));
    return blob ? new File([blob], file.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" }) : file;
  } catch {
    return file;   // e.g. HEIC the browser can't decode: send as is
  }
}

const METHOD: Record<string, string> = {
  "gemini-vision": "Read from the photo by AI",
  "gemini-text": "Read from the document by AI",
  heuristic: "Read without AI (add a Gemini key for better results)",
};

/**
 * Upload a school's book list; AI reads it; the person checks it and publishes it.
 * Used by school admins (next session's list) and by parents adding a school that isn't on PassItOn yet.
 */
export function UploadList({ onSaved, publish, title = "Upload next session\u2019s book list",
  blurb = "The PDF, Word file or a photo of the printed list. PassItOn reads it for you, and parents see the new list straight away.",
  cta = "Upload list" }: {
  onSaved: (session: string) => void;
  publish?: (session: string, items: ListItem[]) => Promise<string>;
  title?: string; blurb?: string; cta?: string;
}) {
  const ref = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState<"reading" | "saving" | null>(null);
  const [parsed, setParsed] = useState<ParsedList | null>(null);
  const [session, setSession] = useState("");
  const [removed, setRemoved] = useState<Set<number>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [check, setCheck] = useState<ListCheck | null>(null);


  const read = async (file?: File) => {
    if (!file) return;
    setError(null);
    setBusy("reading");
    try {
      const p = await api.readList(await shrink(file));
      if (!p.items.length) throw new ApiError(422, "We couldn't find any books in that file. Try a clearer photo or the original PDF/Word file.");
      setParsed(p);
      setSession(p.session || "");
      setRemoved(new Set());
      setCheck(null);
      // AI list check: what this list means for families, before anyone publishes it
      api.checkList(p.items, p.session || "2027/2028").then(setCheck).catch(() => {});
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't read that file.");
    } finally {
      setBusy(null);
      if (ref.current) ref.current.value = "";
    }
  };

  const save = async () => {
    if (!parsed) return;
    setError(null);
    setBusy("saving");
    try {
      const items = parsed.items.filter((_, i) => !removed.has(i));
      const saved = publish ? await publish(session.trim(), items) : (await api.saveSchoolList(session.trim(), items)).session;
      setParsed(null);
      onSaved(saved);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't save the list.");
    } finally {
      setBusy(null);
    }
  };

  if (busy === "reading") {
    return (
      <div className="ruled rounded-2xl border border-line bg-paper px-6 py-8" aria-busy="true">
        <p className="font-chalk text-2xl text-wine">Reading your list…</p>
        <p className="text-ink-soft">Finding every title, author, publisher and class. This takes a few seconds.</p>
      </div>
    );
  }

  if (parsed) {
    const kept = parsed.items.length - removed.size;
    return (
      <div className="overflow-hidden rounded-2xl border border-line bg-paper">
        <div className="gingham h-3" aria-hidden />
        <div className="p-3 sm:p-5">
          <p className="font-sign text-xl sm:text-2xl">Check the list before it goes live</p>
          <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-ink-soft">
            {parsed.method.startsWith("gemini") && <AIBadge>Read by AI</AIBadge>}
            {METHOD[parsed.method] ?? parsed.method}. {parsed.items.length} books found.
          </p>
          {check && <CheckPanel check={check} />}
          {parsed.warnings.map((w) => <p key={w} className="mt-2 rounded bg-gold-tint px-3 py-2 text-sm">{w}</p>)}
          <label className="mt-4 block max-w-xs text-sm font-bold">Session this list is for
            <input value={session} onChange={(e) => setSession(e.target.value)} placeholder="2027/2028"
              className="mt-1 w-full rounded-md border-2 border-line px-3 py-2 font-normal" />
          </label>
          <ul className="mt-4 max-h-96 overflow-auto rounded border border-line">
            {parsed.items.map((it, i) => (
              <li key={i} className={`flex items-center gap-2 border-b border-line px-2 py-2 sm:gap-3 sm:px-3 last:border-b-0 ${removed.has(i) ? "opacity-40" : ""}`}>
                <Book size={26} colour={subjectColour(it.subject)} className="hidden shrink-0 sm:block" />
                <span className="min-w-0 flex-1">
                  <span className="block font-bold leading-snug">{it.title}</span>
                  <span className="text-xs text-ink-soft">{[it.subject, it.class_text, it.authors, it.publisher].filter(Boolean).join(", ")}</span>
                  {check?.items[i] && <ItemFlags row={check.items[i]} />}
                </span>
                <button type="button" className="text-sm font-bold text-ink-soft hover:text-wine" onClick={() => {
                  const n = new Set(removed);
                  if (n.has(i)) n.delete(i); else n.add(i);
                  setRemoved(n);
                }}>{removed.has(i) ? "Keep" : "Remove"}</button>
              </li>
            ))}
          </ul>
          {error && <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>}
          <div className="mt-4 flex flex-wrap gap-3">
            <button type="button" className="stitch" onClick={save} disabled={busy === "saving" || !kept}>{busy === "saving" ? "Saving…" : `Publish ${kept} books`}</button>
            <button type="button" className="stitch stitch-light" onClick={() => setParsed(null)}>Cancel</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-4 rounded-2xl border border-line p-5">
      <div className="min-w-0 flex-1">
        <p className="font-bold">{title}</p>
        <p className="text-sm text-ink-soft">{blurb}</p>
      </div>
      <button type="button" className="stitch" onClick={() => ref.current?.click()}>{cta}</button>
      <input ref={ref} type="file" hidden accept=".pdf,.docx,image/*" onChange={(e) => read(e.target.files?.[0])} />
      {error && <div className="w-full"><ErrorNote>{error}</ErrorNote></div>}
    </div>
  );
}


function ItemFlags({ row }: { row: ListCheck["items"][number] }) {
  const chips: [string, string][] = [];
  if (row.approval === "approved") chips.push(["On the FME approved list", "bg-leaf-tint text-leaf"]);
  if (row.approval === "not_approved") chips.push(["Not on the FME approved list", "bg-alert-tint text-alert"]);
  if (row.carried === true) chips.push(["Same as this year", "bg-sand text-ink-soft"]);
  if (row.carried === false) chips.push(["New title", "bg-gold-tint text-gold-ink"]);
  if (row.keep_p !== null) chips.push([`${Math.round(row.keep_p * 100)}% likely to stay next year`, "bg-[#ecebff] text-[#4338ca]"]);
  if (!chips.length) return null;
  return (
    <span className="mt-1 flex flex-wrap gap-1">
      {chips.map(([t, c]) => <span key={t} className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${c}`}>{t}</span>)}
    </span>
  );
}

/** What publishing this list will mean for families, worked out before it goes live. */
function CheckPanel({ check }: { check: ListCheck }) {
  const s = check.summary;
  const facts: [string, string][] = [
    [`${s.approved}`, "on the FME approved list"],
    [`${s.not_approved}`, "not on the approved list"],
    [`${Math.round(s.reusable_next_year * 100)}%`, "average chance a book can be passed down next year"],
  ];
  if (s.carried_over !== null) facts.unshift([`${s.carried_over}`, "the same as this year's list"]);
  if (s.copies_made_unusable) facts.push([`${s.copies_made_unusable}`, "copies families hold that this change makes unusable"]);
  return (
    <div className="mt-4 rounded-2xl border border-[#dcdafc] bg-[#f7f7ff] p-4">
      <p className="flex flex-wrap items-center gap-2 font-bold"><AIBadge>List check</AIBadge> What this list means for families</p>
      <dl className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
        {facts.map(([n, t]) => (
          <div key={t} className="rounded-xl bg-white px-3 py-2">
            <dt className="text-xl font-extrabold">{n}</dt>
            <dd className="text-xs text-ink-soft">{t}</dd>
          </div>
        ))}
      </dl>
      {check.classes.length > 0 && (
        <details className="mt-3">
          <summary className="cursor-pointer text-sm font-semibold">Cost and changes by class</summary>
          <div className="relative mt-2 overflow-x-auto">
            <table className="w-full min-w-[30rem] text-left text-sm">
              <thead className="text-ink-soft"><tr><th className="py-1 pr-3">Class</th><th className="pr-3">Books</th><th className="pr-3">New titles</th><th className="pr-3">Dropped</th><th>Cost per pupil</th></tr></thead>
              <tbody>
                {check.classes.map((c) => (
                  <tr key={c.class_level} className="border-t border-line">
                    <td className="py-1.5 pr-3 font-semibold">{CLASS_LABEL[c.class_level] ?? c.class_level}</td>
                    <td className="pr-3">{c.books}</td>
                    <td className="pr-3">{c.new ?? "-"}</td>
                    <td className="pr-3">{c.dropped ?? "-"}</td>
                    <td>{naira(c.cost_per_pupil)}{c.current_cost ? <span className={c.cost_per_pupil > c.current_cost ? "text-alert" : "text-leaf"}> ({c.cost_per_pupil > c.current_cost ? "+" : "−"}{naira(Math.abs(c.cost_per_pupil - c.current_cost))})</span> : null}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </div>
  );
}
