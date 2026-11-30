"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { ErrorNote, Loading, Photo } from "@/components/bits";
import { SiteFooter } from "@/components/SiteFooter";
import { api, ApiError, CLASS_LABEL, fmtDate, naira, type SchoolProfile } from "@/lib/api";

function Node({ title, sub, tone = "white" }: { title: string; sub?: string; tone?: "green" | "white" | "ochre" }) {
  const cls = tone === "green" ? "bg-wine text-white" : tone === "ochre" ? "bg-gold-tint ring-1 ring-gold/40" : "bg-white ring-1 ring-line";
  return (
    <div className={`rounded-2xl px-4 py-3 text-center ${cls}`}>
      <p className="font-bold leading-tight">{title}</p>
      {sub && <p className={`mt-0.5 text-sm ${tone === "green" ? "text-white/80" : "text-ink-soft"}`}>{sub}</p>}
    </div>
  );
}

const Down = () => <div className="mx-auto h-6 w-0.5 bg-line" aria-hidden />;

export default function SchoolPage() {
  const { slug } = useParams<{ slug: string }>();
  const [p, setP] = useState<SchoolProfile | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.schoolProfile(slug).then(setP).catch((e) => setError(e instanceof ApiError ? e.message : "Couldn't load this school."));
  }, [slug]);

  if (error) return <div className="mx-auto max-w-3xl px-4 py-16"><ErrorNote>{error}</ErrorNote></div>;
  if (!p) return <Loading />;
  const s = p.school;
  const families = s.families ?? 0;
  const facts: [string, string][] = [
    ["Founded", s.founded_year ? String(s.founded_year) : "Not given"],
    ["Pupils", s.pupils ? `About ${s.pupils}` : "Not given"],
    ["Families on PassItOn", String(families)],
    ["Books on its lists", String(p.books_on_lists)],
  ];

  return (
    <div>
      <section className="relative overflow-hidden">
        <Photo src="/photos/swap-day-hall.jpg" alt="" className="absolute inset-0 rounded-none" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/40 to-black/10" />
        <div className="relative mx-auto max-w-6xl px-4 pb-10 pt-40 text-white sm:px-6">
          {s.is_demo && <span className="rounded-full bg-white/15 px-3 py-1 text-sm ring-1 ring-white/40">Demo school</span>}
          <h1 className="mt-3 text-4xl font-extrabold tracking-tight sm:text-5xl">{s.name}</h1>
          <p className="mt-2 text-lg text-white/90">{[s.city, s.state].filter(Boolean).join(", ")}{s.motto ? `. “${s.motto}”` : ""}</p>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-[1.3fr_1fr]">
        <div>
          <h2 className="text-2xl font-bold">About the school</h2>
          <p className="mt-3 text-lg text-ink-soft">{s.bio || "This school was added to PassItOn by its parents."}</p>
          {s.is_demo && (
            <p className="mt-3 text-sm text-ink-soft">
              Goodness and Mercy Secondary School is a made-up school for the demo. Its book lists are real lists from a Nigerian secondary school.
            </p>
          )}
        </div>
        <dl className="grid grid-cols-2 gap-4">
          {facts.map(([k, v]) => (
            <div key={k} className="rounded-2xl bg-sand p-4">
              <dt className="text-sm text-ink-soft">{k}</dt>
              <dd className="mt-1 text-2xl font-extrabold">{v}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* Organogram */}
      <section className="bg-sand py-14">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-3xl font-extrabold tracking-tight">Who does what</h2>
          <p className="mt-2 max-w-2xl text-ink-soft">How books and uniforms move through {s.short_name}, and out to public schools.</p>

          <div className="mt-10" role="figure" aria-label={`Organogram of ${s.name} on PassItOn`}>
            <div className="mx-auto max-w-sm"><Node title={s.name} sub="The school" tone="green" /></div>
            <Down />
            <div className="mx-auto grid max-w-2xl gap-3 sm:grid-cols-2">
              <Node title={p.principal || "Principal"} sub="Principal: approves the book list" />
              <Node title={p.pta[0] || "PTA chair"} sub="PTA chair: runs PassItOn and Swap Day" />
            </div>
            <Down />
            <div className="rounded-3xl bg-white p-4 ring-1 ring-line">
              <p className="text-center text-sm font-semibold text-ink-soft">Classes. Each year a class&apos;s finished books go to the pupils moving into that class.</p>
              <ol className="mt-3 grid grid-cols-3 gap-2 sm:grid-cols-6">
                {p.classes.map((c) => (
                  <li key={c.class_level} className="relative rounded-2xl bg-sand px-2 py-3 text-center">
                    <p className="font-extrabold">{CLASS_LABEL[c.class_level] ?? c.class_level}</p>
                    <p className="text-sm text-ink-soft">{c.families} families</p>
                    <p className="mt-1 text-xs text-ink-soft">{c.passing_on} passing on</p>
                  </li>
                ))}
              </ol>
            </div>
            <Down />
            <div className="mx-auto grid max-w-3xl gap-3 sm:grid-cols-[1fr_auto_1fr] sm:items-center">
              <Node title={`${families} families`} sub="Pass on, reserve, and collect on Swap Day" />
              <span className="mx-auto text-sm font-semibold text-gold-ink">leftovers</span>
              <div className="rounded-2xl bg-gold-tint p-4 ring-1 ring-gold/40">
                <p className="text-center font-bold">Partner public schools</p>
                {p.partners.length ? (
                  <ul className="mt-2 space-y-1 text-sm">
                    {p.partners.map((x) => (
                      <li key={x.school} className="flex justify-between gap-3"><span>{x.school}</span><span className="font-semibold">{x.books} books</span></li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1 text-center text-sm text-ink-soft">None yet. Donations are matched after Swap Day.</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-6 px-4 py-14 sm:px-6 md:grid-cols-3">
        <div className="rounded-3xl bg-board p-6 text-white md:col-span-1">
          <p className="text-sm text-white/75">Swap Day</p>
          <p className="mt-1 text-2xl font-extrabold">{s.swap_day ? fmtDate(s.swap_day) : "Not set yet"}</p>
          <p className="mt-1 text-white/80">{s.swap_venue}</p>
          <Link href={`/start?as=parent&school=${s.slug}`} className="stitch stitch-board mt-5">Join as a parent</Link>
        </div>
        <div className="grid grid-cols-2 gap-4 md:col-span-2">
          {[
            ["Items passed on", p.impact.items_reused.toLocaleString()],
            ["Saved by families", naira(p.impact.naira_saved)],
            ["Books donated", p.impact.donated.toLocaleString()],
            ["CO₂e avoided", `${Math.round(p.impact.co2e_kg).toLocaleString()} kg`],
          ].map(([k, v]) => (
            <div key={k} className="rounded-2xl border border-line p-5">
              <p className="text-sm text-ink-soft">{k}</p>
              <p className="mt-1 text-3xl font-extrabold tracking-tight">{v}</p>
            </div>
          ))}
        </div>
      </section>
      <SiteFooter />
    </div>
  );
}
