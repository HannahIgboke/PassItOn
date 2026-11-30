"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { ChalkHeading, ErrorNote, Loading, Notice } from "@/components/bits";
import { FilmButton } from "@/components/Film";
import { ForecastPanel } from "@/components/ForecastPanel";
import { LaunchMeter } from "@/components/LaunchMeter";
import { StartSchool } from "@/components/StartSchool";
import { api, ApiError, CLASS_LABEL, FEE_SPLIT, fmtDate, naira, type AdminOverview, type Forecast, type SchoolInfo } from "@/lib/api";
import { useRequire } from "@/lib/session";

export default function SchoolOffice() {
  const { me, refresh } = useRequire("school_admin");
  const [data, setData] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [forecast, setForecast] = useState<Forecast | null>(null);

  useEffect(() => {
    if (me?.school) api.adminOverview().then(setData).catch((e) => setError(e instanceof ApiError ? e.message : "Couldn't load."));
    if (me?.school) api.forecast().then(setForecast).catch(() => {});
  }, [me]);

  if (!me) return <Loading />;
  if (!me.school) return <JoinSchool onDone={refresh} />;
  if (error) return <div className="mx-auto max-w-5xl px-4 py-8"><ErrorNote>{error}</ErrorNote></div>;
  if (!data) return <Loading label="Opening the PTA office…" />;

  const invite = typeof window !== "undefined" ? `${window.location.origin}/start?as=parent&school=${data.school.slug}` : "";
  const message = `Dear parents, ${data.school.short_name} is on PassItOn. Pass last year's books and uniforms to the class below and get this year's at about half price. Swap Day: ${fmtDate(data.school.swap_day)}. Join here: ${invite}`;
  const maxListed = Math.max(...data.per_class.map((c) => c.listed), 1);

  return (
    <div className="mx-auto max-w-5xl px-4 pb-10 pt-6">
      <ChalkHeading sub={`${me.name}. ${data.families} families taking part.`}>{data.school.name}</ChalkHeading>
      <div className="mb-6 flex flex-wrap items-center gap-4"><FilmButton name="schools" label="See it step by step" className="!shadow-none ring-1 ring-line" /><Link href={`/schools/${data.school.slug}`} className="biro-link font-semibold">Your school page (bio and team)</Link></div>

      <dl className="mt-6 grid grid-cols-2 gap-3 md:grid-cols-4">
        {[
          ["Saved by your families", naira(data.impact.naira_saved), "text-leaf"],
          ["Items passed on", String(data.impact.items_reused), "text-wine"],
          ["On offer now", String(data.available), "text-ink"],
          ["To hand over on Swap Day", String(data.reserved), "text-ink"],
        ].map(([k, v, tone]) => (
          <div key={k} className="rounded-2xl border border-line bg-paper p-4">
            <dt className="text-sm text-ink-soft">{k}</dt>
            <dd className={`font-sign text-3xl ${tone}`}>{v}</dd>
          </div>
        ))}
      </dl>

      <div className="mt-8 grid gap-8 md:grid-cols-[1.4fr_1fr]">
        <section>
          <h2 className="font-sign text-2xl">Class by class</h2>
          <p className="text-sm text-ink-soft">Items families have put up for the class below.</p>
          <table className="mt-3 w-full text-left">
            <caption className="sr-only">Items listed per class</caption>
            <thead><tr className="text-sm text-ink-soft"><th className="whitespace-nowrap py-1 pr-3 font-normal">Class</th><th className="py-1 font-normal">On offer and reserved</th><th className="py-1 text-right font-normal">Donated</th></tr></thead>
            <tbody>
              {data.per_class.map((c) => (
                <tr key={c.class_level} className="border-t border-line">
                  <td className="whitespace-nowrap py-2 pr-3 font-bold">{CLASS_LABEL[c.class_level]}</td>
                  <td className="w-full py-2 pr-3">
                    <div className="flex items-center gap-2">
                      <div className="h-3 flex-1 rounded-sm bg-line/60">
                        <div className="flex h-full overflow-hidden rounded-sm" style={{ width: `${(c.listed / maxListed) * 100}%` }}>
                          <span className="h-full bg-wine" style={{ width: `${c.listed ? (c.reserved / c.listed) * 100 : 0}%` }} title={`${c.reserved} reserved or collected`} />
                          <span className="h-full flex-1 bg-wine/35" />
                        </div>
                      </div>
                      <span className="w-20 text-right text-sm tabular-nums">{c.reserved} / {c.listed}</span>
                    </div>
                  </td>
                  <td className="py-2 text-right tabular-nums">{c.donated}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-ink-soft">Dark: reserved or collected. Light: still on offer.</p>
        </section>

        <aside className="grid gap-6">
          <Notice tilt={1}>
            <p className="font-chalk text-xl text-wine">Swap Day</p>
            <p className="font-sign text-2xl leading-tight">{data.school.swap_day ? fmtDate(data.school.swap_day) : "Not set yet"}</p>
            <p className="text-sm text-ink-soft">{data.school.swap_venue}</p>
            <Link href="/school/swap-day" className="stitch mt-3 w-full">Open check-in</Link>
          </Notice>
          <div className="rounded-2xl border border-line bg-paper p-4">
            <p className="font-bold">Your PTA fund</p>
            <p className="font-sign text-3xl text-leaf">{naira(data.funds.pta_fund)}</p>
            <p className="mt-1 text-sm text-ink-soft">
              {naira(FEE_SPLIT.pta_fund)} from every item {data.funds.items ? `(${data.funds.items} so far)` : ""} goes to your PTA.
              Another {naira(data.funds.delivery_fund)} is set aside to deliver donated books to public schools.
            </p>
          </div>
          {data.school.status === "starting" || data.families < data.school.launch_target ? (
            <LaunchMeter school={data.school} families={data.families} />
          ) : (
            <div className="rounded-2xl border border-line p-4">
              <p className="font-bold">Invite your parents</p>
              <p className="mt-1 text-sm text-ink-soft">Send this to your class WhatsApp groups.</p>
              <a href={`https://wa.me/?text=${encodeURIComponent(message)}`} target="_blank" rel="noreferrer" className="stitch stitch-board mt-3 w-full">Share on WhatsApp</a>
            </div>
          )}
        </aside>
      </div>

      {forecast && (
        <section className="mt-10 rounded-3xl border border-line p-5 sm:p-6">
          <h2 className="font-sign text-2xl">Swap Day forecast</h2>
          <p className="mb-4 text-sm text-ink-soft">How much of each class&apos;s list families will supply, and what your bookshop should stock new. Updated as families list and reserve.</p>
          <ForecastPanel data={forecast} />
        </section>
      )}

      <section className="mt-10">
        <h2 className="font-sign text-2xl">Waiting for Swap Day</h2>
        {data.recent.length === 0 ? <p className="mt-2 text-ink-soft">No reservations waiting.</p> : (
          <ul className="mt-3 grid gap-2">
            {data.recent.map((o) => (
              <li key={o.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-line bg-paper px-4 py-3">
                <span><strong>{o.buyer}</strong> for {o.child}, {o.items.length} items</span>
                <span className="font-sign tracking-widest">{o.pickup_code}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function JoinSchool({ onDone }: { onDone: () => void }) {
  const [schools, setSchools] = useState<SchoolInfo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  useEffect(() => { api.schools().then(setSchools).catch(() => {}); }, []);
  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <ChalkHeading sub="Choose your school, or add it by uploading its book list.">Which school do you run?</ChalkHeading>
      <ul className="mt-6 grid gap-3">
        {schools.map((s) => (
          <li key={s.id}>
            <button className="flex w-full items-center gap-3 rounded-2xl border-2 border-line bg-paper p-4 text-left hover:border-wine"
              onClick={async () => {
                try { await api.adminJoin(s.id); onDone(); } catch (e) { setError(e instanceof ApiError ? e.message : "Couldn't join."); }
              }}>
              <span className="grid h-10 w-10 place-items-center rounded font-sign text-white" style={{ background: s.colour }}>{s.short_name[0]}</span>
              <span><span className="block font-bold">{s.name}</span><span className="text-sm text-ink-soft">{[s.city, s.state].filter(Boolean).join(", ")}</span></span>
            </button>
          </li>
        ))}
      </ul>
      <div className="mt-6">
        {adding ? (
          <StartSchool onCancel={() => setAdding(false)} onCreated={() => onDone()} />
        ) : (
          <button className="biro-link" onClick={() => setAdding(true)}>My school isn&apos;t here: add it</button>
        )}
      </div>
      {error && <div className="mt-4"><ErrorNote>{error}</ErrorNote></div>}
    </div>
  );
}
