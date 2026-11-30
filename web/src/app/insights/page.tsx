"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { AIBadge } from "@/components/AI";
import { Loading, Photo } from "@/components/bits";
import { ForecastPanel } from "@/components/ForecastPanel";
import { SiteFooter } from "@/components/SiteFooter";
import { api, type Insights } from "@/lib/api";

const FEATURE_NAMES: Record<string, string> = {
  books_in_slot: "How many books share the subject",
  title_words: "How specific the title is",
  has_publisher: "Publisher named on the list",
  is_language: "Language subject",
  is_series: "Numbered series (Book 1, 2, 3)",
  family_group: "Subject group",
  class_no: "Class level",
  curriculum_changed: "Subject changed in the new curriculum",
  is_major_publisher: "Major publisher",
  edition_age: "Edition age",
  is_core: "Core subject",
  is_literature: "Literature text",
  is_religion: "Religious studies",
  is_senior: "Senior class",
  says_new_edition: "Marked as a new edition",
  is_workbook: "Workbook",
  has_year: "Edition year given",
};

const USES = [
  { title: "Reads any school's book list", where: "Schools: Lists. Parents: Add your school.",
    body: "Gemini reads a photo, scanned PDF or Word file of a book list and returns every title, author, publisher, class and price, skipping stationery. A rule-based reader takes over for typed files if the AI is unavailable.",
    then: "Before anything is published, an AI list check matches each book to the Federal Ministry of Education's approved list (176 titles), compares it with the current list and works out the cost per pupil and how many copies families already hold that a change would make useless." },
  { title: "Predicts which books will still be needed next year", where: "Parents: Pass on. Schools: Lists.",
    body: "A gradient-boosting model trained on 287 real books, labelled by how school lists actually changed between two sessions, gives each book a chance of staying on the list.",
    then: "Every prediction comes with a \"Why?\": the two signals that moved that book's score most, measured by switching each signal off and re-scoring." },
  { title: "Forecasts Swap Day and prices", where: "Schools: Office. Parents: Pass on.",
    body: "From the families who have listed so far, PassItOn forecasts how much of each class's list families will supply by Swap Day and which books the bookshop should stock new.",
    then: "Second-hand prices are suggested from the new price, the condition and supply against demand in the class below." },
  { title: "Answers questions by text or voice", where: "Everyone: Ask PassItOn, bottom right.",
    body: "A helper that knows how PassItOn works and, once you sign in, your children, Swap Day, tickets or requests. Speak a voice note in English, Pidgin, Hausa, Yoruba or Igbo and Gemini hears it and answers.",
    then: "If one AI model is retired or busy, PassItOn moves to the next one automatically." },
];

function Bar({ label, value, max = 1, tone = "bg-wine", note }: { label: string; value: number; max?: number; tone?: string; note?: string }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <span>{label}</span>
        <span className="font-bold tabular-nums">{note ?? value.toFixed(2)}</span>
      </div>
      <div className="mt-1 h-3 rounded-full bg-sand-2"><div className={`h-full rounded-full ${tone}`} style={{ width: `${(value / max) * 100}%` }} /></div>
    </div>
  );
}

export default function InsightsPage() {
  const [d, setD] = useState<Insights | null>(null);
  useEffect(() => { api.insights().then(setD).catch(() => {}); }, []);

  return (
    <div>
      <section className="bg-board text-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 md:grid-cols-[1.2fr_1fr] md:items-center">
          <div>
            <AIBadge>AI and data</AIBadge>
            <h1 className="mt-4 text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-5xl">The intelligence behind PassItOn.</h1>
            <p className="mt-5 max-w-xl text-lg text-white/85">
              Four jobs AI and data do in the app, where you see each one, and the evidence that it works.
            </p>
          </div>
          <Photo src="/photos/books-desk.jpg" alt="A pupil's hand on a stack of used textbooks" className="aspect-[4/3]" />
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="grid gap-6 md:grid-cols-2">
          {USES.map((u) => (
            <article key={u.title} className="rounded-3xl border border-line p-7">
              <h2 className="text-2xl font-bold leading-snug">{u.title}</h2>
              <p className="mt-1 text-sm font-semibold text-gold-ink">Where: {u.where}</p>
              <p className="mt-3 text-ink-soft">{u.body}</p>
              <p className="mt-3 text-ink-soft">{u.then}</p>
            </article>
          ))}
        </div>
      </section>

      {!d ? <Loading label="Loading the evidence…" /> : (
        <>
          <section className="bg-sand py-16">
            <div className="mx-auto max-w-6xl px-4 sm:px-6">
              <h2 className="text-4xl font-extrabold tracking-tight">How good is the &quot;still needed next year&quot; model?</h2>
              <p className="mt-2 max-w-3xl text-lg text-ink-soft">
                Trained on {d.model.n} books from two real sessions of a Nigerian secondary school&apos;s lists; {Math.round(d.model.positive_rate * 100)}% stayed on.
                Scores are from 5-fold cross-validation repeated 5 times, so the model is always tested on books it didn&apos;t learn from.
              </p>
              <div className="mt-10 grid gap-6 lg:grid-cols-3">
                <div className="rounded-3xl bg-white p-6">
                  <h3 className="font-bold">It ranks books better than the obvious rule</h3>
                  <p className="mt-1 text-sm text-ink-soft">AUC: how often it scores a book that stayed above one that didn&apos;t. 0.5 is a coin flip.</p>
                  <div className="mt-5 space-y-4">
                    <Bar label="Coin flip" value={0.5} tone="bg-ink/25" />
                    <Bar label="Average for the subject" value={d.model.baseline_auc} tone="bg-gold" />
                    <Bar label="PassItOn model" value={d.model.auc} />
                    <Bar label="PassItOn, on classes it never saw" value={d.model.loco_auc} />
                  </div>
                </div>
                <div className="rounded-3xl bg-white p-6">
                  <h3 className="font-bold">Its percentages can be trusted</h3>
                  <p className="mt-1 text-sm text-ink-soft">For each label: what the model predicted on average, and how many of those books really stayed.</p>
                  <div className="mt-5 space-y-5">
                    {d.model.bands.map((b) => (
                      <div key={b.band}>
                        <p className="text-sm font-semibold">{b.band} <span className="font-normal text-ink-soft">({b.books} books)</span></p>
                        <div className="mt-1.5 space-y-1">
                          <Bar label="Predicted" value={b.predicted} tone="bg-wine/45" note={`${Math.round(b.predicted * 100)}%`} />
                          <Bar label="Actually stayed" value={b.actually_survived} note={`${Math.round(b.actually_survived * 100)}%`} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="rounded-3xl bg-white p-6">
                  <h3 className="font-bold">What moves a prediction most</h3>
                  <p className="mt-1 text-sm text-ink-soft">Share of all the &quot;Why?&quot; effects across the demo school&apos;s current lists.</p>
                  <div className="mt-5 space-y-3">
                    {d.drivers.map((x) => (
                      <Bar key={x.feature} label={FEATURE_NAMES[x.feature] ?? x.feature} value={x.share} max={d.drivers[0]?.share || 1}
                        tone="bg-[#5b57d6]" note={`${Math.round(x.share * 100)}%`} />
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-6 grid gap-6 md:grid-cols-2">
                <div className="rounded-3xl bg-white p-6">
                  <h3 className="font-bold">We checked the training labels by hand</h3>
                  <p className="mt-2 text-ink-soft">
                    &quot;Stayed&quot; or &quot;dropped&quot; was decided by matching titles across years, so we checked {d.label_audit.checked} at random.
                    {" "}{d.label_audit.correct} were right, {d.label_audit.wrong} wrong and {d.label_audit.unsure} judgement calls:
                    {" "}<strong className="text-ink">{Math.round((d.label_audit.accuracy ?? 0) * 100)}% accurate</strong>. {d.label_audit.not_a_book} were not books at all
                    (stationery, headings), so the filter was tightened and the model retrained.
                  </p>
                </div>
                <div className="rounded-3xl bg-white p-6">
                  <h3 className="font-bold">What it can&apos;t do yet</h3>
                  <p className="mt-2 text-ink-soft">{d.model.limitations} Every school that publishes a second list on PassItOn adds new training examples.</p>
                </div>
              </div>
            </div>
          </section>

          {d.school && (
            <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
              <h2 className="text-4xl font-extrabold tracking-tight">Live: the Swap Day forecast for {d.school.short_name}</h2>
              <p className="mt-2 max-w-3xl text-lg text-ink-soft">What the PTA sees in its office: how much of each class&apos;s list families will supply, and what to stock new.</p>
              <div className="mt-8 rounded-3xl border border-line p-6"><ForecastPanel data={d.forecast} /></div>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link href="/start?as=school_admin" className="stitch">Try it as a school</Link>
                <Link href="/start?as=parent" className="stitch stitch-light">Try it as a parent</Link>
              </div>
            </section>
          )}
        </>
      )}
      <SiteFooter />
    </div>
  );
}
