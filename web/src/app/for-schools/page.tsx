import Link from "next/link";

import { Photo } from "@/components/bits";
import { FilmButton } from "@/components/Film";
import { SiteFooter } from "@/components/SiteFooter";

/** Onboarding a new school, in the order it happens through the school year. */
const FLOW = [
  { when: "Any time", who: "A parent or the PTA", title: "Add the school with its book list",
    body: "Upload a photo, PDF or Word file of the list. Anyone at the school can start; it takes about two minutes." },
  { when: "Two minutes later", who: "PassItOn AI", title: "The list is read and checked",
    body: "AI pulls out every title, class, subject and price and skips stationery. You remove anything wrong and publish." },
  { when: "May to June", who: "PTA and class reps", title: "Invite families on WhatsApp",
    body: "A register on the school page fills as families join. Swaps work well from about 25 families." },
  { when: "June", who: "PTA chair", title: "Set Swap Day",
    body: "Pick a Saturday before resumption and a venue, usually the school hall. Every family sees the date." },
  { when: "End of term", who: "Families", title: "Pass on and reserve",
    body: "Parents tick what their child finished, get suggested prices, and reserve what their child needs next. Payment is held." },
  { when: "Swap Day", who: "PTA volunteers", title: "Check in codes, hand over",
    body: "Each family shows a pickup code. One tap confirms the hand-over and pays the seller. No cash, no spreadsheet." },
  { when: "After Swap Day", who: "PTA and PassItOn", title: "Leftovers go to public schools",
    body: "Unsold and donated books are matched to public-school requests by class and subject, and delivered from the delivery fund." },
];

const GAINS = [
  ["A PTA fund that grows itself", "₦50 from every item passed on goes to your PTA, with no levy on parents."],
  ["Less office work", "No retyping lists, no book-sale spreadsheets, no lost cash. AI reads the list; codes handle the hand-over."],
  ["Happier parents", "Families save about half on books and uniforms, and see that the school takes the cost seriously."],
  ["A record of your impact", "Books reused, naira saved and CO₂e avoided, on a public page you can share with parents and the state."],
];

export default function ForSchools() {
  return (
    <div>
      <section className="mx-auto grid max-w-6xl gap-10 px-4 pb-14 pt-10 sm:px-6 md:grid-cols-2 md:items-center md:pt-14">
        <div>
          <p className="font-semibold text-gold-ink">For schools and PTAs</p>
          <h1 className="mt-3 text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-5xl">Bring your school onto PassItOn in an afternoon.</h1>
          <p className="mt-5 max-w-xl text-lg text-ink-soft">
            All you need is this year&apos;s book list. Families do the rest, on one Saturday, at your school.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-3">
            <Link href="/start?as=school_admin" className="stitch px-7 py-4 text-base">Add my school</Link>
            <FilmButton name="schools" label="See it step by step" className="!shadow-none ring-1 ring-line" />
          </div>
        </div>
        <Photo src="/photos/pta-office.jpg" alt="A PTA chairman and a head teacher look at a phone together in the school office" className="aspect-[4/3]" />
      </section>

      <section className="bg-sand py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-4xl font-extrabold tracking-tight">How a new school comes on board</h2>
          <p className="mt-2 max-w-2xl text-lg text-ink-soft">Seven steps, in the order they happen through the school year.</p>
          <ol className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            {FLOW.map((f, i) => (
              <li key={f.title} className={`relative rounded-3xl bg-white p-6 ${i === 0 ? "lg:col-span-1" : ""}`}>
                <div className="flex items-center gap-3">
                  <span className="grid h-10 w-10 flex-none place-items-center rounded-full bg-wine text-lg font-extrabold text-white">{i + 1}</span>
                  <p className="text-sm font-semibold text-gold-ink">{f.when}</p>
                </div>
                <h3 className="mt-4 text-lg font-bold leading-snug">{f.title}</h3>
                <p className="mt-2 text-ink-soft">{f.body}</p>
                <p className="mt-4 text-sm font-semibold text-ink-soft">Who: {f.who}</p>
              </li>
            ))}
            <li className="flex flex-col justify-between rounded-3xl bg-board p-6 text-white">
              <p className="text-lg font-bold">Ready to start?</p>
              <p className="mt-2 text-white/80">You can add your school today and invite families whenever you like.</p>
              <Link href="/start?as=school_admin" className="stitch stitch-board mt-5 self-start">Add my school</Link>
            </li>
          </ol>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-10 px-4 py-16 sm:px-6 md:grid-cols-[1.1fr_1fr] md:items-center">
        <div>
          <h2 className="text-4xl font-extrabold tracking-tight">What your school gets</h2>
          <dl className="mt-8 grid gap-6 sm:grid-cols-2">
            {GAINS.map(([t, b]) => (
              <div key={t}>
                <dt className="text-lg font-bold">{t}</dt>
                <dd className="mt-1 text-ink-soft">{b}</dd>
              </div>
            ))}
          </dl>
          <Link href="/schools/goodness-and-mercy-secondary" className="biro-link mt-8 inline-block">See an example school page</Link>
        </div>
        <Photo src="/photos/swap-day-hall.jpg" alt="Swap Day in a school hall: tables of used books and uniforms, a PTA volunteer with a clipboard" className="aspect-[4/3]" />
      </section>
      <SiteFooter />
    </div>
  );
}
