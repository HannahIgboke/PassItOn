import Link from "next/link";

import { Photo } from "@/components/bits";
import { FilmButton } from "@/components/Film";
import { SiteFooter } from "@/components/SiteFooter";

type Mark = "yes" | "some" | "no";
const COMPARE: [string, Mark, Mark, Mark][] = [
  ["Shows exactly what your child's class needs this year", "yes", "no", "no"],
  ["Warns you before a book drops off next year's list", "yes", "no", "no"],
  ["Reads the school's list from a photo", "yes", "no", "no"],
  ["Buyer and seller at the same school", "yes", "some", "no"],
  ["Hand-over at school on one day, with a pickup code", "yes", "no", "no"],
  ["Money held until you collect", "yes", "no", "no"],
  ["Fair price suggested for you", "yes", "no", "some"],
  ["Unsold books go to public schools", "yes", "no", "no"],
];

function Tick({ mark }: { mark: Mark }) {
  const label = { yes: "Yes", some: "Sometimes", no: "No" }[mark];
  return (
    <span className="inline-flex" title={label}>
      <svg viewBox="0 0 24 24" className="h-6 w-6" aria-hidden>
        {mark === "yes" && <><circle cx="12" cy="12" r="11" fill="#1e4d3a" /><path d="M7 12.5l3.2 3L17 9" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" /></>}
        {mark === "some" && <><circle cx="12" cy="12" r="10" fill="none" stroke="#b5761a" strokeWidth="2" /><path d="M7 12h10" stroke="#b5761a" strokeWidth="2.4" strokeLinecap="round" /></>}
        {mark === "no" && <path d="M7 7l10 10M17 7L7 17" stroke="#9aa59f" strokeWidth="2.2" strokeLinecap="round" />}
      </svg>
      <span className="sr-only">{label}</span>
    </span>
  );
}

const STEPS = [
  { photo: "/photos/parents-chat.jpg", title: "Your school's list, read for you",
    body: "Upload a photo of the book list. PassItOn's AI reads every title, class and price, and shows each family what their child needs next year." },
  { photo: "/photos/books-desk.jpg", title: "Pass on what your child finished",
    body: "Tick last year's books and uniforms. A model trained on real school lists tells you which books will still be on next year's list, and suggests a fair price." },
  { photo: "/photos/swap-day-hall.jpg", title: "Swap Day at school",
    body: "Families meet in the school hall on one Saturday. Show your pickup code, collect, and the seller is paid on the spot. No strangers, no delivery." },
  { photo: "/photos/public-school.jpg", title: "Leftovers go to public schools",
    body: "Books nobody buys are matched to public schools that asked for them, by class and subject. Part of every fee pays for the delivery." },
];

const DOORS = [
  { photo: "/photos/pupil-portrait.jpg", who: "Parents", filmLabel: "See it step by step", film: "parents" as const, href: "/start?as=parent", cta: "Start as a parent",
    body: "See your child's list with prices from families at the same school. Earn back on last year's books and uniforms." },
  { photo: "/photos/pta-office.jpg", who: "Schools and PTAs", filmLabel: "See it step by step", film: "schools" as const, href: "/start?as=school_admin", cta: "Set up my school",
    body: "Publish your list from a photo, run Swap Day with codes, and grow your PTA fund with every item passed on." },
  { photo: "/photos/public-school.jpg", who: "Public schools", filmLabel: "See it step by step", film: "public-schools" as const, href: "/start?as=receiver", cta: "Ask for books",
    body: "Ask for textbooks by class and subject. Follow your request until the books arrive in your classroom." },
];

export default function Landing() {
  return (
    <div>
      {/* Hero */}
      <section className="mx-auto grid max-w-6xl gap-10 px-4 pb-14 pt-10 sm:px-6 md:grid-cols-[1fr_1.15fr] md:items-center md:pt-14">
        <div className="rise">
          <p className="font-semibold text-gold-ink">For families and schools across Nigeria</p>
          <h1 className="mt-3 text-[2.6rem] font-extrabold leading-[1.02] tracking-tight sm:text-6xl">
            One child&apos;s finished books are another child&apos;s first day.
          </h1>
          <p className="mt-5 max-w-xl text-lg text-ink-soft">
            PassItOn connects families at the same school, so last year&apos;s books and uniforms go to the class below at
            about half the price, and nothing good gets thrown away.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link href="/start?as=parent" className="stitch px-7 py-4 text-base">I&apos;m a parent</Link>
            <Link href="/start?as=school_admin" className="stitch stitch-light px-7 py-4 text-base">I run a school or PTA</Link>
          </div>
          <p className="mt-4 text-sm text-ink-soft">
            A public school that needs books? <Link href="/start?as=receiver" className="biro-link">Ask for books</Link>
          </p>
        </div>
        <div className="relative grid grid-cols-2 grid-rows-[15rem_10rem] gap-3 sm:grid-rows-[19rem_14rem]">
          <Photo src="/photos/hero-family.jpg" alt="A mother at the school gate hands a stack of used textbooks to her son while his older sister watches"
            className="col-span-2 sm:col-span-1 sm:row-span-2" position="38% 50%" />
          <Photo src="/photos/books-desk.jpg" alt="A pupil's hand resting on a stack of well-used textbooks" />
          <Photo src="/photos/swap-day-hall.jpg" alt="Parents and pupils swapping books and uniforms in a school hall" />
          <FilmButton name="overview" label="Watch how it works" className="absolute -bottom-6 left-4 sm:left-6" />
        </div>
      </section>

      {/* Real numbers */}
      <section className="mt-6 border-y border-line bg-sand">
        <dl className="mx-auto grid max-w-6xl gap-6 px-4 py-8 sm:grid-cols-3 sm:px-6">
          {[
            ["₦67,000", "of new books a JSS pupil needs every year, even with an older sibling"],
            ["60%", "of last year's textbooks are still on the same class list the next year"],
            ["16", "core textbooks per JSS pupil, measured from real school lists"],
          ].map(([n, t]) => (
            <div key={n}>
              <dt className="text-4xl font-extrabold tracking-tight">{n}</dt>
              <dd className="mt-1 text-ink-soft">{t}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* How it works: a real sequence */}
      <section id="how" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-16 sm:px-6">
        <h2 className="max-w-2xl text-4xl font-extrabold tracking-tight">How it works</h2>
        <p className="mt-2 max-w-2xl text-lg text-ink-soft">Built around something every school already has: its book list.</p>
        <ol className="mt-10 grid gap-8 md:grid-cols-4">
          {STEPS.map((s, i) => (
            <li key={s.title}>
              <Photo src={s.photo} alt="" className="aspect-[4/3]" />
              <p className="mt-4 text-sm font-semibold text-gold-ink">Step {i + 1}</p>
              <h3 className="mt-1 text-xl font-bold leading-snug">{s.title}</h3>
              <p className="mt-2 text-ink-soft">{s.body}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* AI, made visible */}
      <section className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
        <div className="grid gap-6 rounded-3xl bg-[#f5f5ff] p-7 md:grid-cols-[1fr_1.4fr] md:items-center md:p-10">
          <div>
            <p className="text-sm font-bold text-[#4338ca]">AI and data</p>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight">Not just a marketplace. A list that thinks ahead.</h2>
            <Link href="/insights" className="biro-link mt-4 inline-block">See how the AI works, with the evidence</Link>
          </div>
          <ul className="grid gap-4 sm:grid-cols-2">
            {[
              ["Reads lists", "A photo of any school's book list becomes a checked, priced list in seconds."],
              ["Predicts change", "Tells parents which books will still be needed next year, and why. 77% ranking accuracy (AUC)."],
              ["Plans Swap Day", "Forecasts how much families can supply and what the bookshop should stock new."],
              ["Answers by voice", "Ask PassItOn in English, Pidgin, Hausa, Yoruba or Igbo, by typing or speaking."],
            ].map(([t, b]) => (
              <li key={t} className="rounded-2xl bg-white p-4">
                <p className="font-bold">{t}</p>
                <p className="mt-1 text-sm text-ink-soft">{b}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Three groups */}
      <section className="bg-board py-16 text-white">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-4xl font-extrabold tracking-tight">Made for everyone at the school gate</h2>
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {DOORS.map((d) => (
              <article key={d.who} className="flex flex-col overflow-hidden rounded-3xl bg-white text-ink">
                <Photo src={d.photo} alt="" className="aspect-[4/3] rounded-none" />
                <div className="flex flex-1 flex-col p-6">
                  <h3 className="text-2xl font-bold">{d.who}</h3>
                  <p className="mt-2 flex-1 text-ink-soft">{d.body}</p>
                  <Link href={d.href} className="stitch mt-5 self-start">{d.cta}</Link>
                  <FilmButton name={d.film} label={d.filmLabel} className="mt-4 self-start !shadow-none ring-1 ring-line" />
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Compared with today */}
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <h2 className="text-4xl font-extrabold tracking-tight">Why not just a WhatsApp group?</h2>
        <p className="mt-2 max-w-2xl text-lg text-ink-soft">
          Parents already swap in class groups, on Facebook and on Jiji. It works for a few families. Here is what those can&apos;t do.
        </p>
        <div className="mt-8 relative overflow-x-auto rounded-3xl border border-line">
          <table className="w-full min-w-[36rem] text-left">
            <caption className="sr-only">PassItOn compared with WhatsApp groups and Jiji or Facebook Marketplace</caption>
            <thead className="bg-sand">
              <tr>
                <th className="px-5 py-4"><span className="sr-only">Feature</span></th>
                <th className="px-4 py-4 text-center font-extrabold text-wine">PassItOn</th>
                <th className="px-4 py-4 text-center font-semibold">Class WhatsApp group</th>
                <th className="px-4 py-4 text-center font-semibold">Jiji or Facebook</th>
              </tr>
            </thead>
            <tbody>
              {COMPARE.map(([row, a, b, c]) => (
                <tr key={row} className="border-t border-line">
                  <th scope="row" className="px-5 py-3 font-normal">{row}</th>
                  <td className="bg-wine-tint/60 px-4 py-3 text-center"><Tick mark={a} /></td>
                  <td className="px-4 py-3 text-center"><Tick mark={b} /></td>
                  <td className="px-4 py-3 text-center"><Tick mark={c} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* SDG + example school */}
      <section className="mx-auto grid max-w-6xl gap-6 px-4 pb-20 sm:px-6 md:grid-cols-2">
        <Link href="/sdg" className="group relative block overflow-hidden rounded-3xl">
          <Photo src="/photos/sdg-hands.jpg" alt="An adult's hands passing a well-worn textbook to a child" className="aspect-[4/3] rounded-none transition group-hover:scale-[1.02]" />
          <div className="photo-shade absolute inset-0" />
          <div className="absolute inset-x-0 bottom-0 p-6 text-white">
            <p className="font-semibold text-[#f3c77d]">Sustainable Development Goal 12</p>
            <p className="mt-1 text-2xl font-bold leading-tight">How passing on one textbook counts towards a global goal</p>
            <span className="mt-3 inline-block font-semibold underline underline-offset-4">See the impact</span>
          </div>
        </Link>
        <Link href="/schools/goodness-and-mercy-secondary" className="group relative block overflow-hidden rounded-3xl">
          <Photo src="/photos/pta-office.jpg" alt="A PTA chairman and head teacher looking at a phone in the school office" className="aspect-[4/3] rounded-none transition group-hover:scale-[1.02]" />
          <div className="photo-shade absolute inset-0" />
          <div className="absolute inset-x-0 bottom-0 p-6 text-white">
            <p className="font-semibold text-[#f3c77d]">Example school (demo)</p>
            <p className="mt-1 text-2xl font-bold leading-tight">Goodness and Mercy Secondary School, Kaduna</p>
            <span className="mt-3 inline-block font-semibold underline underline-offset-4">See how a school runs on PassItOn</span>
          </div>
        </Link>
      </section>

      <SiteFooter />
    </div>
  );
}
