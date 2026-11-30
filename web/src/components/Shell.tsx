"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { useSession } from "@/lib/session";

import { Helper } from "./Helper";
import { InstallPrompt } from "./InstallPrompt";

type NavItem = { href: string; label: string; icon: keyof typeof ICONS };

/** Simple line icons, drawn for PassItOn (no icon kit). */
const ICONS = {
  home: "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  bag: "M6 8h12l1 12H5zM9 8V6a3 3 0 0 1 6 0v2",
  give: "M4 14h4l4 3h6a2 2 0 0 0 0-4h-4M4 14v6M14 13l3-3a2 2 0 0 0-3-3l-2 2-2-2a2 2 0 0 0-3 3l5 5",
  ticket: "M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4zM10 7v10",
  calendar: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  list: "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01",
  school: "M3 10l9-5 9 5-9 5zM6 12v5c3 2 9 2 12 0v-5",
  chart: "M4 20V10M10 20V4M16 20v-7M22 20H2",
};

export function Icon({ name, size = 22 }: { name: keyof typeof ICONS; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d={ICONS[name]} />
    </svg>
  );
}

const NAV: Record<string, NavItem[]> = {
  parent: [
    { href: "/home", label: "Home", icon: "home" },
    { href: "/home#get", label: "Get", icon: "bag" },
    { href: "/home#give", label: "Pass on", icon: "give" },
    { href: "/tickets", label: "Tickets", icon: "ticket" },
  ],
  school_admin: [
    { href: "/school", label: "Office", icon: "school" },
    { href: "/school/swap-day", label: "Swap Day", icon: "calendar" },
    { href: "/school/lists", label: "Lists", icon: "list" },
    { href: "/school/donations", label: "Donations", icon: "give" },
  ],
  receiver: [
    { href: "/receive", label: "Requests", icon: "give" },
    { href: "/impact", label: "Impact", icon: "chart" },
  ],
};

const PUBLIC = [
  { href: "/#how", label: "How it works" },
  { href: "/for-schools", label: "For schools" },
  { href: "/insights", label: "AI and data" },
  { href: "/sdg", label: "SDG 12" },
  { href: "/impact", label: "Impact" },
  { href: "/schools/goodness-and-mercy-secondary", label: "Example school" },
];

const BARE = ["/", "/start", "/impact", "/sdg", "/for-schools", "/insights"];

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const { me, signOut } = useSession();
  const [menu, setMenu] = useState(false);

  useEffect(() => {
    if ("serviceWorker" in navigator && process.env.NODE_ENV === "production") {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
    }
  }, []);

  const nav = me ? NAV[me.role] : [];
  const isPublic = BARE.includes(path) || path.startsWith("/schools/");
  const showNav = me && !isPublic;
  const active = (href: string) => href.split("#")[0] === path && !href.includes("#");
  const home = me ? (me.role === "parent" ? "/home" : me.role === "receiver" ? "/receive" : "/school") : "/";

  return (
    <div className={`min-h-dvh ${showNav ? "pb-[calc(5rem+env(safe-area-inset-bottom))] md:pb-0" : ""}`}>
      <header className="sticky top-0 z-40 border-b border-line bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <Link href={home} className="flex items-center gap-2" onClick={() => setMenu(false)}>
            <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden>
              <rect width="32" height="32" rx="9" fill="#1e4d3a" />
              <path d="M9 21h6v-5h6v-5h4" stroke="#fff" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="9" cy="21" r="2.4" fill="#e2a13b" />
            </svg>
            <span className="text-xl font-extrabold tracking-tight">PassItOn</span>
          </Link>

          {showNav ? (
            <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
              {nav.map((n) => (
                <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
                  className={`rounded-full px-4 py-2 text-sm font-semibold ${active(n.href) ? "bg-wine-tint text-wine" : "text-ink-soft hover:text-ink"}`}>
                  {n.label}
                </Link>
              ))}
            </nav>
          ) : (
            <nav aria-label="Site" className="hidden items-center gap-6 text-[15px] font-medium md:flex">
              {PUBLIC.map((n) => (
                <Link key={n.href} href={n.href} className={`hover:text-wine ${path === n.href ? "text-wine" : ""}`}>{n.label}</Link>
              ))}
            </nav>
          )}

          <div className="flex items-center gap-2">
            {me ? (
              <>
                {isPublic && <Link href={home} className="stitch px-4 py-2 text-sm">Open my app</Link>}
                <button onClick={signOut} className="rounded-full px-3 py-2 text-sm font-semibold text-ink-soft hover:text-ink">Sign out</button>
              </>
            ) : (
              path !== "/start" && <Link href="/start" className="stitch px-5 py-2.5 text-sm">Get started</Link>
            )}
            {!showNav && (
              <button className="grid h-10 w-10 place-items-center rounded-full hover:bg-sand md:hidden" aria-label="Menu"
                aria-expanded={menu} onClick={() => setMenu((m) => !m)}>
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
                  <path d={menu ? "M6 6l12 12M18 6L6 18" : "M4 7h16M4 12h16M4 17h16"} strokeLinecap="round" />
                </svg>
              </button>
            )}
          </div>
        </div>
        {menu && !showNav && (
          <nav aria-label="Site" className="border-t border-line bg-white px-4 py-2 md:hidden">
            {PUBLIC.map((n) => (
              <Link key={n.href} href={n.href} onClick={() => setMenu(false)} className="block py-3 text-lg font-semibold">{n.label}</Link>
            ))}
          </nav>
        )}
      </header>

      <main>{children}</main>

      {showNav && (
        <nav aria-label="Main" className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-white pb-[env(safe-area-inset-bottom)] md:hidden">
          <ul className="grid" style={{ gridTemplateColumns: `repeat(${nav.length}, 1fr)` }}>
            {nav.map(({ href, label, icon }) => (
              <li key={href}>
                <Link href={href} aria-current={active(href) ? "page" : undefined}
                  className={`flex flex-col items-center gap-1 py-2.5 text-[12px] font-semibold ${active(href) ? "text-wine" : "text-ink-soft"}`}>
                  <Icon name={icon} size={24} />
                  {label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      )}
      <Helper raised={!!showNav} />
      <InstallPrompt />
    </div>
  );
}
