"""The PassItOn helper: answers questions by text or voice, with what it knows about the person asking.

Uses the AI chain in gemini.py (Gemini models, then Groq). With no AI key it falls back to a small FAQ so the
demo still answers the common questions.
"""
from __future__ import annotations

import re

from sqlmodel import Session, select

from ..config import FEE_SPLIT_NGN, LAUNCH_TARGET_FAMILIES, settings
from ..models import BookRequest, Child, Listing, Order, School, User
from . import gemini

PRODUCT = f"""You are the PassItOn helper, inside the PassItOn app (Nigeria). Be warm, short and practical:
answer in 1 to 4 short sentences or a few bullet points, plain English (Nigerian parents, PTA members, head teachers).
If someone writes in Pidgin, Hausa, Yoruba or Igbo, reply in the same language. Never invent prices, dates or books
that are not in the context below; say you don't know and point to the right screen instead.

WHAT PASSITON IS
- Families at the SAME secondary school pass books and uniforms down the "class ladder": what a JSS 1 child finished
  with goes to next year's JSS 1 child, at about half the new price. Items nobody buys go to public schools.
- Works from the school's own book list. AI reads the list (photo, PDF or Word). A model trained on real lists
  predicts if a book will still be on next year's list ("Very likely", "Likely", "At risk").
- Hand-over is on Swap Day at the school, with a pickup code (ticket). Money is held until the buyer collects;
  the seller is paid when the PTA checks the code in.
- Fee: N{sum(FEE_SPLIT_NGN.values())} per item: N{FEE_SPLIT_NGN['pta_fund']} to the school's PTA fund,
  N{FEE_SPLIT_NGN['delivery_fund']} to deliver donated books to public schools, N{FEE_SPLIT_NGN['passiton']} runs PassItOn.
- Prices: suggested from the new price, the condition (like new 60%, good 50%, fair 35%) and demand at the school.
- A school not on PassItOn can be added by any parent or PTA member by uploading its book list; swaps work well
  once about {LAUNCH_TARGET_FAMILIES} families from that school join.
- Payments and SMS are in test mode in this demo; sign-in codes show on screen.

SCREENS
- Parents: Home, Get (the child's list for next class, reserve and pay), Pass on (tick finished items, price or
  donate), Tickets (pickup codes).
- School/PTA: Office (overview, PTA fund, invite), Swap Day (date, venue, check-in codes), Lists (upload next
  session's list, see which books keep changing), Donations (match leftovers to public schools).
- Public schools: Requests (ask for books by class and subject, confirm delivery), Impact.
- Everyone: Impact (savings, books reused, CO2e avoided), SDG 12 page, school pages.
"""


def context_for(db: Session, user: User | None) -> str:
    if user is None:
        return "The person is not signed in (a visitor on the website)."
    lines = [f"The person: {user.name}, role {user.role}."]
    school = db.get(School, user.school_id) if user.school_id else None
    if user.role == "parent":
        for c in db.exec(select(Child).where(Child.parent_id == user.id)).all():
            s = db.get(School, c.school_id)
            lines.append(f"- Child {c.name}: finished {c.finished_class}, moving to {c.next_class} at "
                         f"{s.name if s else '?'}; Swap Day {s.swap_day if s and s.swap_day else 'not set'} "
                         f"at {s.swap_venue if s else ''}.")
        mine = db.exec(select(Listing).where(Listing.seller_id == user.id)).all()
        if mine:
            lines.append(f"- They have {len(mine)} items listed ({sum(1 for l in mine if l.status == 'available')} "
                         f"still available, {sum(1 for l in mine if l.donate)} donated).")
        orders = db.exec(select(Order).where(Order.buyer_id == user.id)).all()
        if orders:
            lines.append(f"- {len(orders)} order(s); pickup codes: {', '.join(o.pickup_code for o in orders)}.")
    elif user.role == "school_admin" and school:
        lines.append(f"- They run {school.name} ({school.city}, {school.state}); Swap Day {school.swap_day}, "
                     f"venue {school.swap_venue}.")
    elif user.role == "receiver":
        reqs = db.exec(select(BookRequest).where(BookRequest.requester_id == user.id)).all()
        for r in reqs[:6]:
            lines.append(f"- Request: {r.school_name}, {r.class_level} {r.subject}, {r.quantity} books, "
                         f"{r.allocated} found, status {r.status}.")
    return "\n".join(lines)


FAQ = [
    (r"how .*work|what is passiton|what does passiton", "Families at the same school pass last year's books and "
     "uniforms to the class below at about half the price. Your school's list is read by AI, you reserve what your "
     "child needs, and you collect it on Swap Day at school with a pickup code. Unsold books go to public schools."),
    (r"fee|charge|200|cost|free\b", f"Each item has a ₦{sum(FEE_SPLIT_NGN.values())} fee: ₦{FEE_SPLIT_NGN['pta_fund']} "
     f"goes to your school's PTA fund, ₦{FEE_SPLIT_NGN['delivery_fund']} pays to deliver donated books to public "
     f"schools, and ₦{FEE_SPLIT_NGN['passiton']} keeps PassItOn running."),
    (r"swap ?day|collect|pick ?up|ticket|code", "On Swap Day you bring your ticket to the school hall. The PTA checks "
     "your pickup code, you collect your items, and the seller is paid at that moment. Your tickets are under Tickets."),
    (r"ask for books|request|need books", "Public schools tap 'Request books', choose the class and subject and say how "
     "many pupils need them. When families' books are matched to you, you'll see 'Books found', then 'Delivered'."),
    (r"arriv|deliver|who pays", "Matched books are delivered to your school, paid from the PassItOn delivery fund "
     "(₦50 from every item passed on). Confirm how many arrived on your Requests page."),
    (r"price|how much|sell|earn", "PassItOn suggests a price from the new price, the condition (like new 60%, good 50%, "
     "fair 35%) and how many families in the class below need that book. You can accept it or donate instead."),
    (r"upload|publish|new list|next (session|year)'?s list", "Go to Lists and tap 'Upload new list'. Choose a photo, "
     "PDF or Word file of the list. AI reads every book; you remove anything wrong, type the session (e.g. 2027/2028) "
     "and publish. Parents see it straight away."),
    (r"list|next year|still|valid|change|at risk|likely", "Our model, trained on real school lists, tells you how likely "
     "each book is to stay on next year's list: Very likely, Likely or At risk. Pass on the likely ones first."),
    (r"school.*(not|isn)|add.*school|my school", "If your school isn't on PassItOn, add it: choose 'Add it with its "
     "book list', upload a photo or PDF of the list, check it and publish. Then invite other parents on WhatsApp."),
    (r"donat|public school|give", "Anything you mark as a donation, or that nobody buys, is matched to public schools "
     "that asked for books in the same class and subject. The delivery is paid from the delivery fund."),
    (r"safe|trust|money|refund|pay", "Your money is held until you collect on Swap Day. If an item isn't there, you "
     "aren't charged for it. Payments are in test mode in this demo."),
]


def faq_answer(question: str) -> str:
    q = question.lower()
    for pattern, answer in FAQ:
        if re.search(pattern, q):
            return answer
    return ("I can help with getting your child's books, passing on old ones, Swap Day, prices and fees, adding your "
            "school, and donations to public schools. What would you like to know?")


def answer(db: Session, user: User | None, history: list[dict], audio: bytes | None = None,
           audio_mime: str = "audio/webm", page: str = "") -> dict:
    history = [h for h in history if h.get("text")][-12:]
    system = PRODUCT + "\nCONTEXT\n" + context_for(db, user) + (f"\nThey are on the page: {page}" if page else "")
    error = ""
    if settings.ai_enabled:
        try:
            return gemini.chat(system, history, audio=audio, audio_mime=audio_mime) | {"offline": False}
        except Exception as exc:  # every model failed: fall back to the FAQ so the helper still answers
            error = str(exc)[:300]
    else:
        error = "No AI key is set."
    if audio is not None:
        return {"reply": "I can't listen to voice notes right now. Please type your question.", "heard": "",
                "model": "faq", "offline": True, "error": error}
    last = next((h["text"] for h in reversed(history) if h.get("role") == "user"), "")
    return {"reply": faq_answer(last), "heard": "", "model": "faq", "offline": True, "error": error}
