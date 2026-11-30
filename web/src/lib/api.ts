// Typed client for the PassItOn API (proxied at /api by next.config.ts).

export type Role = "parent" | "school_admin" | "receiver";
export type SchoolInfo = {
  id: number; slug: string; name: string; short_name: string; city: string; state: string; colour: string;
  motto: string; swap_day: string | null; swap_venue: string; status: "live" | "starting"; launch_target: number;
  families?: number; bio?: string; founded_year?: number | null; pupils?: number; is_demo?: boolean;
};
export type ChildInfo = {
  id: number; name: string; finished_class: string; next_class: string; language: string; religion: string;
  stream: string; uniform_size: string; school: SchoolInfo;
};
export type Me = {
  id: number; name: string; phone: string; role: Role; area: string; school: SchoolInfo | null; children: ChildInfo[];
  wallet: { earned: number; pending: number; listed: number; donated: number }; is_demo: boolean;
};
export type PlanLine = {
  item_id: number; key: string; kind: "book" | "uniform"; title: string; subject: string; authors: string;
  new_price: number; price_is_listed: boolean; optional: boolean; size: string; offers: number;
  best: { listing_id: number; price: number; condition: Condition } | null; approval: "approved" | "not_approved" | null;
};
export type Plan = {
  child_id: number; child: string; school: string; class_level: string; list_session: string; swap_day: string | null;
  swap_venue: string; lines: PlanLine[]; required: number; available: number; new_total: number; relay_total: number;
  savings: number;
};
export type Condition = "like_new" | "good" | "fair";
export type PassLine = {
  item_id: number; key: string; kind: "book" | "uniform"; title: string; subject: string; new_price: number; size: string;
  optional: boolean; prices: Record<Condition, number>; demand: number; supply: number; keep_p: number;
  keep: "very_likely" | "likely" | "at_risk"; why: { text: string; effect: number | null; feature: string }[];
  listing: { id: number; condition: Condition; price: number; donate: boolean; status: string } | null;
};
export type PassOn = {
  child_id: number; child: string; school?: string; class_level: string; list_session?: string; lines: PassLine[];
  potential: number; families_waiting: number; swap_day?: string | null; note?: string;
};
export type OrderInfo = {
  id: number; pickup_code: string; status: string; items_total: number; fee: number; new_value: number; saved: number;
  created_at: string; child: string; class_level: string; buyer: string; school: SchoolInfo;
  items: { id: number; item_key: string; title: string; kind: string; condition: Condition; price: number; size: string; seller: string }[];
};
export type ListingInfo = {
  id: number; item_key: string; title: string; kind: string; class_level: string; size: string; condition: Condition; price: number;
  donate: boolean; status: string; request_id: number | null;
};
export type Impact = {
  items_reused: number; books: number; uniforms: number; donated: number; naira_saved: number; paper_kg: number;
  textile_kg: number; co2e_kg: number;
};
export type AdminOverview = {
  school: SchoolInfo; invite_code: string; families: number; listed: number; available: number; reserved: number;
  collected: number; donations_waiting: number; orders_to_collect: number;
  per_class: { class_level: string; listed: number; reserved: number; donated: number }[];
  impact: Impact; recent: OrderInfo[]; funds: Funds;
};
export type Why = { text: string; effect: number | null; feature: string };
export type ListCheck = {
  summary: { books: number; approved: number; not_approved: number; not_ranked_yet: number; carried_over: number | null;
    copies_made_unusable: number | null; reusable_next_year: number };
  classes: { class_level: string; books: number; carried_over: number | null; new: number | null; dropped: number | null;
    dropped_titles: string[]; cost_per_pupil: number; current_cost: number | null; copies_made_unusable: number | null;
    reusable_next_year: number }[];
  items: { index: number; classes: string[]; approval: "approved" | "not_approved" | "not_ranked_yet" | "unknown";
    carried: boolean | null; keep_p: number | null; note: string }[];
};
export type Forecast = { classes: { class_level: string; families: number; needed: number; now: number; expected: number;
  coverage_now: number; coverage_expected: number; growth: number; naira_saved_expected: number;
  short_books: { title: string; subject: string; needed: number; now: number; expected: number; short: number; new_price: number }[] }[] };
export type Insights = {
  model: { name: string; auc: number; baseline_auc: number; loco_auc: number; n: number; positive_rate: number;
    bands: { band: string; books: number; predicted: number; actually_survived: number }[]; trained_at: string; limitations: string };
  drivers: { feature: string; share: number }[];
  label_audit: { checked: number; correct: number; unsure: number; wrong: number; not_a_book: number; accuracy: number | null };
  forecast: Forecast; school: SchoolInfo | null; ai: { enabled: boolean };
};
export type ChatTurn = { role: "user" | "assistant"; text: string };
export type ChatReply = { reply: string; heard: string; model: string; offline?: boolean; error?: string };
export type SchoolProfile = {
  school: SchoolInfo; principal: string; pta: string[];
  classes: { class_level: string; families: number; passing_on: number; getting: number }[];
  partners: { school: string; lga: string; state: string; books: number }[];
  books_on_lists: number; impact: Impact;
};
export type Funds = { passiton: number; pta_fund: number; delivery_fund: number; items: number };
export type Projection = {
  books_per_pupil: number; share_still_on_list: number; median_new_price: number; resale_share: number;
  kg_paper_per_book: number; kg_co2e_per_book: number; source: string;
};
export type BookRequestInfo = {
  id: number; school_name: string; lga: string; state: string; class_level: string; subject: string; quantity: number;
  pupils: number; allocated: number; received: number; status: "open" | "matched" | "delivered"; note: string;
  created_at: string;
};
export type PublicImpact = {
  totals: Impact & { families: number; schools: number };
  by_school: (Impact & { school: SchoolInfo })[];
  requests: { open: number; books_requested: number; books_matched: number; books_delivered: number; pupils_waiting: number };
  factors: { kg_co2e_per_book: number; kg_co2e_per_kg_textile: number };
  sources: string[]; funds: Funds; fee_split: Omit<Funds, "items">; projection: Projection;
};
export type ListItem = {
  subject: string; title: string; authors: string; publisher: string; edition_year: number | null; class_text: string;
  is_workbook: boolean; is_supplementary: boolean; price_ngn?: number | null;
};
export type ParsedList = { school: string; session: string; items: ListItem[]; method: string; warnings: string[] };
export type Options = { school: SchoolInfo; classes: string[]; languages: string[]; religions: string[]; streams: string[]; sizes: string[] };

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

const TOKEN_KEY = "pio-token";
export const token = {
  get: () => {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set: (t: string | null) => {
    try {
      if (t) localStorage.setItem(TOKEN_KEY, t);
      else localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* private mode */
    }
  },
};

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const t = token.get();
  if (t) headers.set("Authorization", `Bearer ${t}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(path, { ...init, headers });
  } catch {
    throw new ApiError(0, "Can't reach PassItOn. Check your connection and try again.");
  }
  if (!res.ok) {
    let msg = `Something went wrong (${res.status}).`;
    try {
      const b = await res.json();
      if (typeof b?.detail === "string") msg = b.detail;
    } catch {
      /* not JSON */
    }
    if (res.status >= 500 && res.status !== 503) msg = "PassItOn hit a problem on our side. Try again shortly.";
    throw new ApiError(res.status, msg);
  }
  return res.json() as Promise<T>;
}

const post = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  start: (phone: string) => request<{ sent: boolean; is_new: boolean; dev_code: string | null }>("/api/auth/start", post({ phone })),
  verify: (b: { phone: string; code: string; name?: string; role?: Role }) =>
    request<{ token: string; user: Me }>("/api/auth/verify", post(b)),
  me: () => request<Me>("/api/me"),
  schools: (q = "") => request<SchoolInfo[]>(`/api/schools?q=${encodeURIComponent(q)}`),
  options: (slug: string) => request<Options>(`/api/schools/${slug}/options`),
  addChild: (b: Partial<ChildInfo> & { school_id: number; next_class: string; name: string }) =>
    request<ChildInfo>("/api/children", post(b)),
  removeChild: (id: number) => request(`/api/children/${id}`, { method: "DELETE" }),
  plan: (id: number) => request<Plan>(`/api/children/${id}/plan`),
  passOn: (id: number) => request<PassOn>(`/api/children/${id}/pass-on`),
  savePassOn: (id: number, items: { item_id: number; condition: Condition; price?: number; donate?: boolean }[]) =>
    request<{ saved: number; for_sale: number; donated: number; value: number }>(`/api/children/${id}/pass-on`, post({ items })),
  withdraw: (listingId: number) => request(`/api/listings/${listingId}`, { method: "DELETE" }),
  myListings: () => request<ListingInfo[]>("/api/listings/mine"),
  order: (child_id: number, listing_ids: number[]) => request<OrderInfo>("/api/orders", post({ child_id, listing_ids })),
  myOrders: () => request<OrderInfo[]>("/api/orders/mine"),
  adminJoin: (school_id: number) => request<Me>("/api/admin/join", post({ school_id })),
  adminOverview: () => request<AdminOverview>("/api/admin/overview"),
  setSwapDay: (swap_day: string, swap_venue: string) =>
    request<SchoolInfo>("/api/admin/swap-day", { method: "PUT", body: JSON.stringify({ swap_day, swap_venue }) }),
  checkin: (code: string) => request<OrderInfo>("/api/admin/checkin", post({ code })),
  confirmCheckin: (id: number) => request<OrderInfo>(`/api/admin/checkin/${id}/confirm`, { method: "POST" }),
  sendDonations: () => request<{ matched: number; left_in_pool: number }>("/api/admin/send-donations", { method: "POST" }),
  adminLists: () =>
    request<{
      session: string; keep_overall: number;
      model: { name: string; auc: number | null; baseline_auc: number | null; n: number | null };
      classes: Record<string, { title: string; subject: string; new_price: number; keep_p: number; survivor: boolean; why: Why[] }[]>;
    }>("/api/admin/lists"),
  readList: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<ParsedList>("/api/lists/read", { method: "POST", body: fd });
  },
  chat: (messages: ChatTurn[], page: string) => request<ChatReply>("/api/chat", post({ messages, page })),
  chatVoice: (audio: Blob, history: ChatTurn[], page: string) => {
    const fd = new FormData();
    const ext = audio.type.includes("mp4") ? "m4a" : audio.type.includes("ogg") ? "ogg" : "webm";
    fd.append("audio", audio, `voice.${ext}`);
    fd.append("history", JSON.stringify(history));
    fd.append("page", page);
    return request<ChatReply>("/api/chat/voice", { method: "POST", body: fd });
  },
  checkList: (items: ListItem[], session: string) => request<ListCheck>("/api/lists/check", post({ items, session })),
  forecast: () => request<Forecast>("/api/admin/forecast"),
  insights: () => request<Insights>("/api/insights"),
  schoolProfile: (slug: string) => request<SchoolProfile>(`/api/schools/${slug}/profile`),
  startSchool: (b: { name: string; city: string; state: string; session: string; items: ListItem[] }) =>
    request<{ school: SchoolInfo; added: number }>("/api/schools", post(b)),
  saveSchoolList: (session: string, items: ListItem[]) =>
    request<{ added: number; session: string }>("/api/admin/lists", post({ session, items })),
  myRequests: () => request<BookRequestInfo[]>("/api/requests/mine"),
  createRequest: (b: Omit<BookRequestInfo, "id" | "allocated" | "received" | "status" | "created_at">) =>
    request<BookRequestInfo>("/api/requests", post(b)),
  received: (id: number, received: number) => request<BookRequestInfo>(`/api/requests/${id}/received`, post({ received })),
  impact: () => request<PublicImpact>("/api/impact"),
};

/** Where each item's service fee goes (mirrors FEE_SPLIT_NGN in api/app/config.py). */
export const FEE_SPLIT = { passiton: 100, pta_fund: 50, delivery_fund: 50 };
export const FEE_PER_ITEM = FEE_SPLIT.passiton + FEE_SPLIT.pta_fund + FEE_SPLIT.delivery_fund;

export const naira = (n: number) => "₦" + Math.round(n).toLocaleString("en-NG");
export const CLASS_LABEL: Record<string, string> = {
  JSS1: "JSS 1", JSS2: "JSS 2", JSS3: "JSS 3", SS1: "SS 1", SS2: "SS 2", SS3: "SS 3", ALL: "All classes",
};
export const CONDITION_LABEL: Record<Condition, string> = { like_new: "Like new", good: "Good", fair: "Fair" };
export const CONDITION_HINT: Record<Condition, string> = {
  like_new: "Clean, no writing, cover intact",
  good: "A little use, all pages, no answers written in",
  fair: "Some writing or a worn cover, still usable",
};
export const fmtDate = (iso: string | null, opts: Intl.DateTimeFormatOptions = { weekday: "long", day: "numeric", month: "long" }) =>
  iso ? new Date(iso + (iso.length === 10 ? "T12:00:00" : "")).toLocaleDateString("en-NG", opts) : "";
export const cap = (s: string) => (s ? s[0].toUpperCase() + s.slice(1) : s);
