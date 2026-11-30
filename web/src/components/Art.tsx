// Hand-drawn school objects. Used instead of generic icon sets.
import type { SVGProps } from "react";

type P = SVGProps<SVGSVGElement> & { size?: number };
const base = (size = 40, p: P) => ({ width: size, height: size, viewBox: "0 0 48 48", fill: "none", "aria-hidden": true, ...p });

const SUBJECT_COLOURS: Record<string, string> = {
  mathematics: "#5a4fcf", english: "#3567d6", science: "#2b8a57", digital: "#3aa0b8", citizenship: "#d9963a",
  history: "#9479e6", business: "#5a6b85", cca: "#e46aa1", phe: "#f08c4a", crs: "#5b6fe0", irs: "#2f9e73",
  literature: "#d0587a", french: "#4f86e8", yoruba: "#c99a3a", hausa: "#3d9b5c", igbo: "#d9534f",
};
export function subjectColour(subject: string) {
  const s = subject.toLowerCase();
  const hit = Object.keys(SUBJECT_COLOURS).find((k) => s.includes(k.slice(0, 5)));
  if (hit) return SUBJECT_COLOURS[hit];
  let h = 0;
  for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return `hsl(${h} 45% 36%)`;
}

export function Book({ size, colour = "#3567d6", ...p }: P & { colour?: string }) {
  return (
    <svg {...base(size, p)}>
      <path d="M10 8h24a4 4 0 0 1 4 4v28H14a4 4 0 0 1-4-4V8Z" fill={colour} />
      <path d="M10 36a4 4 0 0 1 4-4h24v8H14a4 4 0 0 1-4-4Z" fill="#fff" stroke={colour} strokeWidth="2" />
      <path d="M15 35.5h18" stroke={colour} strokeOpacity=".35" strokeWidth="1.5" />
      <rect x="16" y="13" width="16" height="7" rx="1.5" fill="#fff" fillOpacity=".9" />
      <path d="M13 8v24" stroke="#000" strokeOpacity=".18" strokeWidth="2" />
    </svg>
  );
}

export function Shirt({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M17 7 9 11l-5 9 7 3 2-3v21h22V20l2 3 7-3-5-9-8-4c-1 3-4 5-7 5s-6-2-7-5Z" fill="#fff" stroke="#25324a" strokeWidth="2" strokeLinejoin="round" />
      <path d="M17 7c1 3 4 5 7 5s6-2 7-5" stroke="#25324a" strokeWidth="2" />
      <path d="M24 12v28" stroke="#25324a" strokeOpacity=".25" strokeWidth="1.5" strokeDasharray="2 3" />
      <rect x="27" y="18" width="5" height="5" rx="1" fill="#3567d6" />
    </svg>
  );
}

export function Trousers({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M13 6h22l2 36h-9l-4-24-4 24h-9l2-36Z" fill="#5a4fcf" stroke="#25324a" strokeWidth="2" strokeLinejoin="round" />
      <path d="M13 11h22" stroke="#25324a" strokeWidth="2" />
    </svg>
  );
}

export function Sportswear({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M16 8 8 12l-3 8 6 2 1-3v21h24V19l1 3 6-2-3-8-8-4-4 4h-8l-4-4Z" fill="#ffc845" stroke="#25324a" strokeWidth="2" strokeLinejoin="round" />
      <path d="M12 26h24M12 31h24" stroke="#25324a" strokeWidth="2" />
    </svg>
  );
}

export function Cardigan({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M16 7 8 11 5 40h9V20l2 22h16l2-22v20h9l-3-29-8-4-8 16-8-16Z" fill="#3567d6" stroke="#25324a" strokeWidth="2" strokeLinejoin="round" />
      <circle cx="24" cy="29" r="1.4" fill="#fff" /><circle cx="24" cy="35" r="1.4" fill="#fff" />
    </svg>
  );
}

export function Sandal({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M14 6c-5 0-7 6-7 14 0 9 2 22 8 22s7-8 7-17c0-11-3-19-8-19Z" fill="#8a5a2b" stroke="#25324a" strokeWidth="2" />
      <path d="M9 18h11M10 26h11" stroke="#f3e2c7" strokeWidth="3" strokeLinecap="round" />
      <path d="M33 6c-5 0-7 6-7 14 0 9 2 22 8 22s7-8 7-17c0-11-3-19-8-19Z" fill="#8a5a2b" stroke="#25324a" strokeWidth="2" />
      <path d="M28 18h11M29 26h11" stroke="#f3e2c7" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

export function Bag({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M17 13a7 7 0 0 1 14 0" stroke="#25324a" strokeWidth="2.5" />
      <rect x="9" y="13" width="30" height="29" rx="6" fill="#2e5d54" stroke="#25324a" strokeWidth="2" />
      <rect x="15" y="27" width="18" height="10" rx="2" fill="#2b8a57" stroke="#25324a" strokeWidth="1.5" />
      <path d="M9 22h30" stroke="#ffc845" strokeWidth="2.5" />
    </svg>
  );
}

export function Bell({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M24 6c-7 0-11 5-11 12v9l-4 7h30l-4-7v-9c0-7-4-12-11-12Z" fill="#ffc845" stroke="#25324a" strokeWidth="2" strokeLinejoin="round" />
      <circle cx="24" cy="38" r="3.5" fill="#25324a" />
      <path d="M24 3v3" stroke="#25324a" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  );
}

export function SchoolHouse({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M6 20 24 8l18 12" stroke="currentColor" strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M10 18v22h28V18" stroke="currentColor" strokeWidth="2.5" />
      <rect x="20" y="28" width="8" height="12" stroke="currentColor" strokeWidth="2.5" />
      <path d="M24 8V3h6" stroke="currentColor" strokeWidth="2" />
      <circle cx="24" cy="19" r="3" stroke="currentColor" strokeWidth="2" />
    </svg>
  );
}

export function HandsBook({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M14 10h20v18H14z" fill="currentColor" fillOpacity=".15" stroke="currentColor" strokeWidth="2.5" />
      <path d="M24 10v18" stroke="currentColor" strokeWidth="2" />
      <path d="M4 30c4 0 7 2 10 5h10a3 3 0 0 0 0-6h-6M44 30c-4 0-7 2-10 5" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M4 30v12M44 30v12" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" />
    </svg>
  );
}

export function IdCardIcon({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <rect x="7" y="10" width="34" height="30" rx="4" stroke="currentColor" strokeWidth="2.5" />
      <path d="M20 10V6h8v4" stroke="currentColor" strokeWidth="2.5" />
      <circle cx="17" cy="24" r="4" stroke="currentColor" strokeWidth="2.2" />
      <path d="M11 34c1-3 3-4 6-4s5 1 6 4M27 21h9M27 27h7" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

export function SatchelIcon({ size, ...p }: P) {
  return (
    <svg {...base(size, p)}>
      <path d="M17 14a7 7 0 0 1 14 0" stroke="currentColor" strokeWidth="2.5" />
      <rect x="8" y="14" width="32" height="27" rx="5" stroke="currentColor" strokeWidth="2.5" />
      <path d="M8 23h32M24 23v6" stroke="currentColor" strokeWidth="2.5" />
    </svg>
  );
}

export function Pin({ colour = "#c2272d" }: { colour?: string }) {
  return (
    <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden>
      <circle cx="11" cy="9" r="7" fill={colour} />
      <circle cx="8.5" cy="6.5" r="2" fill="#fff" fillOpacity=".55" />
    </svg>
  );
}

const UNIFORM_ART: Record<string, (p: P) => React.ReactElement> = {
  "uniform:shirt": Shirt,
  "uniform:trousers-skirt": Trousers,
  "uniform:sportswear": Sportswear,
  "uniform:cardigan": Cardigan,
  "uniform:sandals": Sandal,
  "uniform:bag": Bag,
};

/** The right drawing for a list item. */
export function ItemArt({ itemKey, kind, subject, size = 40 }: { itemKey: string; kind: string; subject: string; size?: number }) {
  if (kind === "uniform") {
    const A = UNIFORM_ART[itemKey] ?? Shirt;
    return <A size={size} />;
  }
  return <Book size={size} colour={subjectColour(subject)} />;
}
