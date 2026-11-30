"use client";

import { useEffect, useState } from "react";

import { Book, subjectColour } from "@/components/Art";
import { FilmButton } from "@/components/Film";
import { ChalkHeading, ErrorNote, Loading } from "@/components/bits";
import { api, ApiError, CLASS_LABEL, type BookRequestInfo } from "@/lib/api";
import { useRequire } from "@/lib/session";

const SUBJECTS = ["Mathematics", "English Language", "Intermediate Science", "Social and Citizenship Studies", "Digital Technologies",
  "Basic Technology", "Business Studies", "History", "Christian Religious Studies", "Islamic Studies", "Biology", "Chemistry", "Physics", "Economics"];
const CLASSES = ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"];

const STEPS = ["Requested", "Books found", "Delivered"] as const;
const stepOf = (r: BookRequestInfo) => (r.status === "delivered" ? 2 : r.allocated > 0 ? 1 : 0);

export default function Receive() {
  const { me } = useRequire("receiver");
  const [rows, setRows] = useState<BookRequestInfo[] | null>(null);
  const [form, setForm] = useState(false);
  const load = () => api.myRequests().then(setRows).catch(() => setRows([]));
  useEffect(() => {
    if (me) load();
  }, [me]);

  if (!me || rows === null) return <Loading />;
  const pupils = rows.reduce((s, r) => s + (r.status === "delivered" ? r.pupils : 0), 0);
  const received = rows.reduce((s, r) => s + r.received, 0);

  return (
    <div className="mx-auto max-w-3xl px-4 pb-10 pt-6">
      <ChalkHeading sub={`${me.name}. Ask for the books your pupils need. Families at private schools donate what their children have finished with.`}>
        Books for your pupils
      </ChalkHeading>
      <div className="mb-6"><FilmButton name="public-schools" label="See it step by step" className="!shadow-none ring-1 ring-line" /></div>

      <div className="mt-6 grid grid-cols-2 gap-3">
        <div className="rounded-2xl border border-line bg-paper p-4"><p className="text-sm text-ink-soft">Books received</p><p className="font-sign text-3xl text-leaf">{received}</p></div>
        <div className="rounded-2xl border border-line bg-paper p-4"><p className="text-sm text-ink-soft">Pupils with books now</p><p className="font-sign text-3xl text-leaf">{pupils}</p></div>
      </div>

      {form ? <RequestForm onDone={() => { setForm(false); load(); }} onCancel={() => setForm(false)} /> : (
        <button className="stitch mt-6 w-full sm:w-auto" onClick={() => setForm(true)}>Request books</button>
      )}

      <ul className="mt-8 grid gap-4">
        {rows.map((r) => <RequestCard key={r.id} r={r} onChange={load} />)}
      </ul>
    </div>
  );
}

function RequestCard({ r, onChange }: { r: BookRequestInfo; onChange: () => void }) {
  const [count, setCount] = useState(String(r.allocated - r.received));
  const [error, setError] = useState<string | null>(null);
  const step = stepOf(r);
  const waiting = r.allocated - r.received;
  return (
    <li className="overflow-hidden rounded-2xl border border-line bg-paper">
      <div className="flex items-start gap-3 p-4">
        <Book size={40} colour={subjectColour(r.subject)} />
        <div className="flex-1">
          <p className="font-bold">{r.quantity} {r.subject} books for {CLASS_LABEL[r.class_level]}</p>
          <p className="text-sm text-ink-soft">{r.school_name}{r.lga ? `, ${r.lga}` : ""}. {r.pupils} pupils.</p>
        </div>
      </div>
      <ol className="grid grid-cols-3 border-t-2 border-dashed border-line text-center text-sm" aria-label="Progress">
        {STEPS.map((s, i) => (
          <li key={s} className={`px-2 py-2 font-bold ${i <= step ? "text-leaf" : "text-ink-soft/60"}`} aria-current={i === step ? "step" : undefined}>
            <span className={`mx-auto mb-1 block h-2 w-full rounded-sm ${i <= step ? "bg-leaf" : "bg-line"}`} />
            {s}{i === 1 && r.allocated ? ` (${r.allocated})` : ""}
          </li>
        ))}
      </ol>
      {waiting > 0 && (
        <form className="flex flex-wrap items-end gap-2 border-t border-line bg-leaf-tint/50 p-4"
          onSubmit={async (e) => {
            e.preventDefault();
            setError(null);
            try { await api.received(r.id, Number(count)); onChange(); } catch (err) { setError(err instanceof ApiError ? err.message : "Couldn't confirm."); }
          }}>
          <label className="text-sm font-bold">How many arrived?
            <input type="number" min={0} max={waiting} value={count} onChange={(e) => setCount(e.target.value)} className="mt-1 block w-28 rounded-md border-2 border-line px-3 py-2" />
          </label>
          <button className="stitch stitch-board">Confirm delivery</button>
          {error && <ErrorNote>{error}</ErrorNote>}
        </form>
      )}
    </li>
  );
}

function RequestForm({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
  const [v, setV] = useState({ school_name: "", lga: "", state: "", class_level: "JSS1", subject: "Mathematics", quantity: "40", pupils: "", note: "" });
  const [error, setError] = useState<string | null>(null);
  const set = (k: keyof typeof v) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setV({ ...v, [k]: e.target.value });
  const input = "mt-1 w-full rounded-md border-2 border-line px-3 py-2 font-normal";
  return (
    <form className="mt-6 grid gap-4 rounded-2xl border border-line bg-paper p-5 sm:grid-cols-2"
      onSubmit={async (e) => {
        e.preventDefault();
        setError(null);
        if (!v.school_name.trim()) return setError("Add your school's name.");
        try {
          await api.createRequest({ ...v, quantity: Number(v.quantity), pupils: Number(v.pupils || 0) });
          onDone();
        } catch (err) { setError(err instanceof ApiError ? err.message : "Couldn't send the request."); }
      }}>
      <p className="font-sign text-2xl sm:col-span-2">New request</p>
      <label className="text-sm font-bold sm:col-span-2">School name<input className={input} value={v.school_name} onChange={set("school_name")} placeholder="e.g. Government Secondary School, Kakuri" /></label>
      <label className="text-sm font-bold">Local government<input className={input} value={v.lga} onChange={set("lga")} /></label>
      <label className="text-sm font-bold">State<input className={input} value={v.state} onChange={set("state")} /></label>
      <label className="text-sm font-bold">Class<select className={input} value={v.class_level} onChange={set("class_level")}>{CLASSES.map((c) => <option key={c} value={c}>{CLASS_LABEL[c]}</option>)}</select></label>
      <label className="text-sm font-bold">Subject<select className={input} value={v.subject} onChange={set("subject")}>{SUBJECTS.map((s) => <option key={s}>{s}</option>)}</select></label>
      <label className="text-sm font-bold">Books needed<input type="number" min={1} className={input} value={v.quantity} onChange={set("quantity")} /></label>
      <label className="text-sm font-bold">Pupils in the class<input type="number" min={0} className={input} value={v.pupils} onChange={set("pupils")} /></label>
      {error && <div className="sm:col-span-2"><ErrorNote>{error}</ErrorNote></div>}
      <div className="flex gap-3 sm:col-span-2">
        <button className="stitch">Send request</button>
        <button type="button" className="stitch stitch-light" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
