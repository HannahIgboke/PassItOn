import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-line bg-sand">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-8 text-sm text-ink-soft sm:px-6">
        <p>PassItOn. Built for the 10Alytics Global Hackathon 2026, Education track, SDG 12.</p>
        <nav className="flex gap-5" aria-label="Footer">
          <Link href="/for-schools" className="hover:text-ink">For schools</Link>
          <Link href="/insights" className="hover:text-ink">AI and data</Link>
          <Link href="/sdg" className="hover:text-ink">SDG 12</Link>
          <Link href="/impact" className="hover:text-ink">Impact</Link>
        </nav>
      </div>
    </footer>
  );
}
