// Client-side mirror of api/app/normalize.py:parse_class_levels (used only for filtering in the UI).
export const CLASS_ORDER = ["P1", "P2", "P3", "P4", "P5", "P6", "JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"];

const DASH = String.raw`\s*(?:-|–|—|to|&|and|/)\s*`;
const PATTERNS: [RegExp, string][] = [
  [new RegExp(String.raw`\b(?:s\.?\s?s\.?\s?s?\.?|senior\s+sec(?:ondary)?(?:\s+school)?)\s*([1-3])(?:${DASH}(?:s\.?s\.?s?\.?\s*)?([1-3]))?\b`, "gi"), "SS"],
  [new RegExp(String.raw`\b(?:j\.?\s?s\.?\s?s?\.?|junior\s+sec(?:ondary)?(?:\s+school)?)\s*([1-3])(?:${DASH}(?:j\.?s\.?s?\.?\s*)?([1-3]))?\b`, "gi"), "JSS"],
  [new RegExp(String.raw`\b(?:primary|pry|pri)\.?\s*([1-6])(?:${DASH}([1-6]))?\b`, "gi"), "P"],
  [new RegExp(String.raw`\bp\s?([1-6])(?:${DASH}p?\s?([1-6]))?\b`, "gi"), "P"],
];
const BASIC = new RegExp(String.raw`\bbasic\s*([1-9])(?:${DASH}([1-9]))?\b`, "gi");

export function parseClassLevels(text: string | null | undefined): string[] {
  if (!text) return [];
  const found = new Set<string>();
  for (const [re, prefix] of PATTERNS) {
    for (const m of text.matchAll(re)) {
      const lo = Number(m[1]);
      const hi = m[2] ? Number(m[2]) : lo;
      for (let i = Math.min(lo, hi); i <= Math.max(lo, hi); i++) found.add(`${prefix}${i}`);
    }
  }
  for (const m of text.matchAll(BASIC)) {
    const lo = Number(m[1]);
    const hi = m[2] ? Number(m[2]) : lo;
    for (let n = Math.min(lo, hi); n <= Math.max(lo, hi); n++) found.add(n <= 6 ? `P${n}` : `JSS${n - 6}`);
  }
  return CLASS_ORDER.filter((c) => found.has(c));
}
