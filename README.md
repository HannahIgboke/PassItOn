# PassItOn

**One child's finished books are another child's first day.**

Every September, Nigerian families throw out good textbooks and uniforms and buy everything new. PassItOn lines up
families at the same school: what a JSS 1 child finished with goes to next year's JSS 1 child, at about half the
price, handed over at school on Swap Day. Books nobody buys go to public schools that are short of textbooks.

PassItOn works for any Nigerian secondary school. The demo runs on a made-up school, **Goodness and Mercy Secondary
School, Kaduna**, whose book lists are real lists from a Nigerian secondary school (see section 12).

Built for the **10Alytics Global Hackathon 2026**, Education track, case study **SDG 12: Responsible Consumption and
Production** (targets 12.2 efficient use of resources, 12.5 reduce waste through reuse, 12.8 information for
sustainable lifestyles).

---

## Contents
1. [The problem](#1-the-problem)
2. [Who we're building for](#2-who-were-building-for)
3. [What PassItOn does](#3-what-passiton-does)
4. [The AI and data science](#4-the-ai-and-data-science)
5. [Impact, business model and how it grows](#5-impact-business-model-and-how-it-grows)
   - [How PassItOn moves SDG 12](#how-passiton-moves-sdg-12)
   - [Onboarding a new school](#onboarding-a-new-school)
6. [How it's built](#6-how-its-built)
7. [Run it locally](#7-run-it-locally)
8. [Test the AI list reader](#8-test-the-ai-list-reader)
9. [Deploy](#9-deploy)
10. [Data pipeline and retraining](#10-data-pipeline-and-retraining)
11. [Configuration](#11-configuration)
12. [Real vs simulated, limitations, roadmap](#12-real-vs-simulated-limitations-roadmap)
13. [Sources](#13-sources)

---

## 1. The problem

- **Back-to-school costs are crushing families.** At 2026/27 resumption, one Oyo college billed new entrants ₦320,000;
  one parent was told books alone would be about ₦75,000, and another paid ₦15,000 each for a uniform, sportswear and a
  cardigan for a JSS 1 child (Nigerian Tribune, Sept 2026). In 2025 a parent's textbook list came to ₦62,000
  (Daily Trust).
- **Good books and uniforms are thrown away.** Schools change titles and editions, so an older sibling's books often
  can't be used. The Federal Government's January 2026 textbook policy says parents are made to buy new books every year
  over minor layout changes; it now asks for textbooks that last four to six years and bans bundling disposable
  workbooks. Edo (four years), Ogun (six-year cycle), Benue and Plateau have moved the same way.
- **Even when a book is still valid, there's no easy way to pass it on.** Parents vent in WhatsApp groups and turn to
  second-hand markets (Leadership, BusinessDay), but nothing connects the family that has a JSS 1 book with the family
  that needs it next September, at the same school.
- **Measured from real lists** (notebook §2): at one Nigerian secondary school, **60%** of 2025/26 textbooks were still required in
  2026/27. A JSS pupil needs about **16** core textbooks, and **13 to 19 per class** change each year, about
  **₦67,000** of new books per pupil a year even with an older sibling.

**Why now:** the 2026 reuse policy means more books stay valid for years. That turns reuse from a favour between
siblings into a real market. PassItOn is the missing infrastructure for it.

## 2. Who we're building for

We could not run interviews in the hackathon window, so these profiles are built from what parents, proprietors and
officials told Nigerian newspapers in 2025 and 2026 (see [Sources](#13-sources)). Quotes are paraphrased.

| Who | Situation | What they need | What PassItOn gives them |
|---|---|---|---|
| **The squeezed parent** (primary user). Salaried or trader, 2 to 3 children in a low- to mid-fee private school in Lagos, Ibadan, Abuja, Port Harcourt | Fees up 25 to 100%; books ₦60k to ₦75k per child; multiplies everything by three children. Some are considering moving children to public school over cost | Spend less in September without arguing with the school; get something back for last year's things | The child's exact list with second-hand prices from families at the same school; a suggested price for what they pass on; money held until hand-over |
| **The PTA chair / school office** | Gets parent complaints about book costs; under new state and federal rules to allow reuse; runs book sales on paper and WhatsApp | A simple, visible way to show the school supports reuse, without extra admin | AI reads the book list from a photo; Swap Day check-in with pickup codes; a PTA fund from every swap; a model that shows which titles keep changing |
| **The public-school head teacher** | Pupils share textbooks; no budget | Books for specific classes and subjects | Request by class and subject, track delivery, confirm receipt |
| **The proprietor** (influencer) | Defends fees by blaming inflation; worried about losing pupils to public schools | Keep parents happy and enrolled | A free benefit for families, PTA income, a public impact report |

Target market: about **33,000 junior secondary schools, roughly 20,000 of them private**, and **7.4 million JSS
students** (Federal Ministry of Education data for 2018/19 via Statista). We start where list-driven private schools
cluster: Lagos, Ibadan, Abuja.

## 3. What PassItOn does

**Four user groups, one flow:**

| Who | What they do in the app |
|---|---|
| **Parents** | Add a child and their school. See the September list with prices from families at the school, reserve in one tap, pay (held until hand-over), get an ID-card ticket for Swap Day. Tick what the child finished with, see whether each book is likely to stay on next year's list, accept a suggested price or donate. **School not on PassItOn?** Upload its book list (photo, PDF or Word): the AI reads it and the school is created on the spot, with a register showing how many families have joined and a WhatsApp invite. |
| **School / PTA admins** | Upload next session's list (AI reads it), set Swap Day, invite parents, check in pickup codes (sellers get paid on hand-over), see activity by class, the PTA fund, which books keep changing, and send donations to public schools. |
| **Public-school heads** | Request books by class and subject, follow "requested → books found → delivered", confirm delivery. |
| **Everyone** | A public termly impact report with a projection of what more schools would add up to, an SDG 12 page, a page for each school (who runs it, its classes and families, the public schools it supplies), a "For schools" onboarding page, and **Ask PassItOn**: a helper that answers by text or voice. |

**Narrated films.** Four short films with voice-over and captions explain PassItOn: one on the home page and one for
each group (parents, schools and PTAs, public schools), shown on the pages each group uses.

**Ask PassItOn (text or voice).** A floating helper on every page. Type, or tap the mic and speak (English, Pidgin,
Hausa, Yoruba or Igbo). It knows how PassItOn works and, when you're signed in, your children, Swap Day, tickets or
requests, so it can answer "when do I collect Tolu's books?" directly. Voice notes go to Gemini, which hears the audio
and answers in one step (Groq Whisper is the backup); the answer can be read aloud. Without an AI key it answers the
common questions from a built-in FAQ.

**School pages and the organogram.** `/schools/<slug>` shows a school's story, facts, Swap Day and impact, and a
"who does what" diagram: the school, then the principal (approves the list) and the PTA chair (runs PassItOn), then
each class with its families, then the partner public schools that receive leftovers.

**Compared with what parents already do:**

| | PassItOn | Class WhatsApp group | Jiji / Facebook |
|---|:-:|:-:|:-:|
| Shows exactly what your child's class needs this year | ✓ | ✗ | ✗ |
| Warns you before a book drops off next year's list | ✓ | ✗ | ✗ |
| Reads the school's list from a photo | ✓ | ✗ | ✗ |
| Buyer and seller at the same school | ✓ | sometimes | ✗ |
| Hand-over at school on one day, with a pickup code | ✓ | ✗ | ✗ |
| Money held until you collect | ✓ | ✗ | ✗ |
| Fair price suggested | ✓ | ✗ | sometimes |
| Unsold books go to public schools | ✓ | ✗ | ✗ |

## 4. The AI and data science

**Notebook: [`notebooks/01_passiton_models.ipynb`](notebooks/01_passiton_models.ipynb)** loads the real data,
measures the problem, hand-checks the labels, trains and validates the model, and **saves it to
`api/models/keep_model.joblib`** with a model card (`keep_model.json`) and the impact basis (`impact_basis.json`).
The API loads all three on start-up. Features are defined once in `api/app/ml/features.py` and shared by the notebook
and the API.

| Component | What it does | Evidence | Where |
|---|---|---|---|
| **AI list reader** | Turns a photo, scanned PDF or Word file of a school's book list into structured data: subject, title, author, publisher, class, edition year, price. Skips stationery. The user reviews before publishing. | Gemini 2.5 Flash with a JSON schema (`temperature=0`); rule-based reader for three real list layouts when no key is set. Test files and a scorer in `samples/ai-reading/` | `api/app/services/parser.py` |
| **"Will this book still be on next year's list?"** | Gradient-boosting classifier on 16 features (series, edition age, publisher, subject group, curriculum change, workbook…). Drives the label parents see when passing a book on and the school's Lists page. | 287 real books. **Cross-validated AUC 0.77** vs 0.64 for a per-subject average; **0.80** on classes it never saw; calibrated (*At risk* books survived 36% of the time, *Very likely* 85%) | notebook §3–7, `api/app/ml/` |
| **Label audit** | 60 automatic "survived/dropped" labels checked by hand. | **93% correct** strictly, **96%** counting judgement calls; every error was a false "dropped", so the survival rate and savings are slight *under*-estimates. The check also caught 6 non-books, now filtered out | notebook §2b, `data/processed/label_audit.csv` |
| **AI list check** (new) | The moment a list is read, every book is checked: on the FME approved list or not, carried over from last year or new, the keep model's chance it survives another year, cost per pupil, and how many copies families already own that the change makes unusable. Shown to the PTA before they publish. | Uses the catalogue index, last session's list and the keep model | `services/listcheck.py`, `components/UploadList.tsx` |
| **"Why?" on every prediction** (new) | Each keep/at-risk label carries its top two reasons in plain words ("Same series as last year +18 points", "New edition this year −12 points"). Parents see them when passing a book on; PTAs see them on Lists. | Ablation: each feature is set to the typical value and the book is re-scored | `ml/keep.py: explain`, `components/AI.tsx` |
| **Swap Day forecast** (new) | Per class: copies needed, copies families hold now, copies expected to come in, and the shortfall, which is the school's bookshop order. | Growth from finishers ÷ joiners at the school, keep model for survival | `relay.forecast`, `/api/admin/forecast`, `components/ForecastPanel.tsx` |
| **AI and data page** (new, `/insights`) | Public page that shows the model card, what drives the predictions, the label audit and a live forecast, so judges and schools can see the data science. | Reads the model card, the audit CSV and the live database | `/api/insights`, `web/src/app/insights/` |
| **AI model chain** | Every AI call tries `GEMINI_MODEL`, then each of `GEMINI_BACKUP_MODELS`, then the newest Flash models your key can actually use (found with `models.list`), then Groq. A model that is retired, over quota, overloaded or too slow is skipped. If every model fails, the error names each model and why. | Unit test for the fallback; `scripts/check_ai.py` | `services/gemini.py` |
| **Ask PassItOn helper** | Answers questions by text or voice with the user's own context (children, classes, Swap Day, tickets, requests), and reads answers aloud. | Gemini hears voice notes directly; Groq Whisper backup. If no model answers, a built-in FAQ replies and the panel says it is offline, so a broken key is never hidden | `services/assistant.py`, `components/Helper.tsx` |
| **Fair second-hand price** | New price × condition × supply and demand at the school. | Transparent rule, clamped to ±15% | `relay.suggest_price` |
| **Matching** | Cheapest, best-condition copy at the same school; donations to public-school requests by class and subject. | | `relay.available`, `/api/admin/send-donations` |
| **Approved-list check** | Books matched against the FME 2026–2028 ranked and approved list (176 titles) with fuzzy title plus author and publisher logic. | | `services/matcher.py` |
| **Impact** | ₦ saved, items reused, paper and textiles kept in use, CO₂e avoided. | 2.71 kg CO₂e per textbook (Wells et al. 2012); 14.1 kg CO₂e per kg of garment (cotton T-shirt LCA, 2026) | `relay.impact`, `config.py` |

**How this changes work for schools.** The criteria ask about AI-driven workplace transformation. For a school office
or PTA, PassItOn replaces retyping book lists, running book sales from paper lists and WhatsApp threads, and guessing
which titles to keep. AI reads the list in seconds, the model flags titles that keep changing, and Swap Day check-in
replaces the spreadsheet.

## 5. Impact, business model and how it grows

These are built into the product, not only described in a deck:

- **Projection from real data (Impact page).** A slider from one school's JSS classes to a million pupils. Every
  number comes from the notebook's measurements (16 books per pupil, 60% still on the list, ₦4,100 median price).
  For example, **10,000 pupils → about 96,000 books reused, about ₦197m saved by families, 260 tonnes CO₂e avoided.**
  Demo activity is shown separately and labelled as demo.
- **Business model (shown at checkout and in the PTA office).** A ₦200 fee per item: **₦50 to the school's PTA fund**,
  **₦50 to deliver donated books to public schools**, ₦100 runs PassItOn (payments, SMS, hosting). The PTA share gives
  schools a reason to run Swap Day; the delivery share pays for getting donations out.
- **Cold start, solved in the open (launch meter).** A swap needs enough families at the *same* school. Any parent can
  add their school by uploading its list; the school shows "getting started" with a class register of 25 boxes that
  fill as families join, and a WhatsApp invite with a link that pre-selects the school.
- **Growth path.** One PTA runs one Swap Day → every family at that school joins in a weekend → PTA chairs talk to
  each other, and proprietors' associations spread it across schools. More schools publishing two lists in a row
  also improves the model.


### How PassItOn moves SDG 12

The SDG 12 page (`/sdg`) follows one textbook through its life on PassItOn and shows where each target appears, with
live numbers from the app.

| Target | In plain words | What PassItOn does | How we measure it |
|---|---|---|---|
| **12.2** Sustainable management and efficient use of natural resources | Get more use out of the paper, cotton and energy already spent | A textbook is used for 4 to 5 years instead of 1; uniforms are worn by a second child | Paper and fabric kept in use (kg) |
| **12.5** Substantially reduce waste through prevention, reduction, recycling and reuse | Throw away less, mostly by keeping things in use | Books and uniforms go to the class below instead of a cupboard; unsold books go to public schools | Items reused, CO₂e avoided |
| **12.8** Information and awareness for sustainable lifestyles | People know what they need to make a less wasteful choice | Each parent sees whether a book will still be on next year's list before deciding to keep, sell or donate; every school gets an impact report | Keep labels shown; model AUC 0.77 |

It also helps **SDG 4.1** (donated books reach public-school pupils who share textbooks) and sits alongside **12.7**
(sustainable public procurement): Nigeria's 2026 reusable-textbook policy asks for books that last four to six years,
and PassItOn is how families and public schools actually get those extra years.

**One book's life on PassItOn:**
1. September 2026 (JSS 1 starts): bought new for ₦4,600.
2. June 2027 (JSS 1 ends): the model says it's very likely to stay on the list; listed at ₦2,300 (12.8).
3. September 2027: collected on Swap Day by a family starting JSS 1 (12.5).
4. 2028 and 2029: passed down again (12.2).
5. When the list finally changes: matched to a public school that asked for it (12.5, 4.1).

### Onboarding a new school

The "For schools" page (`/for-schools`) shows this flow, in the order it happens through the school year:

1. **Any time.** A parent or the PTA adds the school by uploading its book list (photo, PDF or Word).
2. **Two minutes later.** AI reads the list; they remove anything wrong and publish. The school appears as "getting started".
3. **May to June.** Families are invited on WhatsApp; a register of 25 boxes fills as they join.
4. **June.** The PTA chair sets Swap Day (date and venue).
5. **End of term.** Parents pass on what their child finished and reserve what they need; payment is held.
6. **Swap Day.** PTA volunteers check in pickup codes; one tap hands over and pays the seller.
7. **After Swap Day.** Leftovers are matched to public-school requests and delivered from the delivery fund.

## 6. How it's built

```
web/   Next.js 16 (App Router), TypeScript, Tailwind v4. Installable PWA (manifest, service worker, install prompt on
       Android, instructions on iOS). Pages: landing, /for-schools, /sdg, /schools/[slug], /impact, sign-in, and the
       apps for parents (/home, /child/[id]/get|give, /tickets), schools (/school/*) and public schools (/receive).
       public/photos (images), public/videos (narrated films + captions). Proxies /api/*.
api/   FastAPI + SQLModel (SQLite locally, Postgres via DATABASE_URL). Phone + one-time code sign-in.
       app/services/  parser (AI list reader), matcher, relay (plans, prices, matching, impact),
                      gemini (model chain + Groq), assistant (Ask PassItOn)
       app/ml/        features shared with the notebook, model loader
       models/        keep_model.joblib, keep_model.json, impact_basis.json  (written by the notebook)
notebooks/            01_passiton_models.ipynb
scripts/              data pipeline, notebook builder, icon maker, sample list maker, AI reader checker,
                      capture_walkthroughs.py, narrate_films.py, make_films.py (the films), check_ai.py
data/                 raw school lists and FME list, processed catalogue and lists, label audit
samples/ai-reading/   test photos and PDF for the AI reader, with the right answers
```

**Design.** Warm, photographic and editorial: real-looking Nigerian families, pupils and school halls carry the
colour, and the interface stays white and quiet around them. One typeface, Archivo, at strong contrasts of weight;
deep school green (#1e4d3a) for actions and ochre (#b5761a) as the warm accent; pill buttons, large rounded photo
cards. The photos in `web/public/photos/` were generated with an AI image tool from prompts written for this project
(no real people are depicted). The films are step-by-step walkthroughs of each role's real flow (see §7, *Films*).

## 7. Run it locally

You need **Python 3.11+** and **Node.js 20+**. Two terminals.

**Terminal 1: API**
```bash
cd api
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy ..\.env.example ..\.env    # macOS/Linux: cp ../.env.example ../.env   then add GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```
The first start builds the database and seeds the demo (about 10 seconds). Check <http://localhost:8000/api/health>
(`"ai_enabled": true` means a key was found).

**Check your AI keys before the demo:**
```bash
python scripts/check_ai.py
```
It lists the models your Gemini key can use, tries each one in the chain with a real request, and tests the Groq key.
If a model says *not available to this key*, remove it from `GEMINI_MODEL`/`GEMINI_BACKUP_MODELS` (the app also finds
working ones on its own). A Groq *401* means the key is wrong or revoked: make a new one at console.groq.com.

**Terminal 2: web app**
```bash
cd web
npm install
npm run dev
```
Open <http://localhost:3000>.

### Try every role
On the sign-in page, tap a demo person; the 6-digit code appears on screen (SMS isn't connected in demo mode).

| Demo person | Role |
|---|---|
| Mrs Folake Adebayo, 0801 000 0001 | Parent of Tolu (JSS 1 → JSS 2) and Kemi (SS 1 → SS 2) at Goodness and Mercy Secondary School |
| Alhaji Ibrahim Bello, 0801 000 0002 | PTA chair at Goodness and Mercy Secondary School |
| Mrs Halima Musa, 0801 000 0003 | Head teacher in Kaduna South asking for books |

**A good path:** watch the film on the home page, then Mrs Adebayo → **See Tolu's list** → **Reserve** (open "Where the ₦200 goes") → pay (test mode) →
ticket. Sign in as Alhaji Bello → **Swap Day** → type the ticket code → **Items handed over**. **Donations** → **Match to
schools**; sign in as Mrs Musa to confirm delivery. Open **Impact** and move the slider, then the **SDG 12** page and the school page
(`/schools/goodness-and-mercy-secondary`). Try **Ask PassItOn** (bottom right) with a typed question and a voice note. Open **AI and data** (`/insights`) to see the model card, what drives predictions and the Swap Day forecast; on **Lists**, upload a sample and read the AI check before publishing.

**New school path:** sign in with any new number as a parent → **Add it with its book list** → name the school →
upload `samples/ai-reading/01_photo_printed_jss1.jpg` → check → **Publish** → add a child → the launch meter appears.

**Reset everything:** stop the API, delete `api/passiton.db`, start it again. Databases from older versions are
upgraded automatically, and a database that still holds the old demo school is rebuilt on start.

**On your phone (install prompt):** needs HTTPS. Run `npm run build && npm start` in `web/`, then
`npx cloudflared tunnel --url http://localhost:3000` and open the `https://…trycloudflare.com` link on your phone.

### Films (step by step, in four languages)
Each role has a walkthrough of its own flow from start to finish, filmed from the running app with the next tap
highlighted: parents (about 1½ min), schools and PTAs (1½ min), public schools (45 s), plus a one-minute overview.
The player lets viewers choose **English, Hausa, Yoruba or Igbo**; only languages whose files exist are offered.

```bash
# 1. Film the app (API and web running on :8000 and :3000)
python scripts/capture_walkthroughs.py
# 2. Natural Gemini voices: translate the scripts and record narration (needs GEMINI_API_KEY)
python scripts/narrate_films.py --lang all          # writes scripts/film/narration/<lang>.json and voice/<lang>/*.wav
python scripts/narrate_films.py --list-voices       # try another voice with --voice
# 3. Build the films with captions
python scripts/make_films.py --lang all             # web/public/videos/<film>.mp4 and <film>.<ha|yo|ig>.mp4
```
English without a Gemini key uses an offline Piper voice. Listen to every Hausa, Yoruba and Igbo film before the
demo: TTS quality in these languages varies, and the translations in `narration/<lang>.json` can be corrected by hand
and re-recorded (`--films parents`).

### Tests
```bash
cd api && python -m pytest -q          # 16 tests: every role, the full swap cycle, list upload, new school, impact,
                                       # DB upgrade, old-demo reset, AI model fallback, list check, school profile, helper chat
cd web && npx tsc --noEmit && npx eslint src
```

## 8. Test the AI list reader

`samples/ai-reading/` has three lists for a made-up school with real approved book titles, plus `expected.json` with
the right answers:

| File | What it tests |
|---|---|
| `01_photo_printed_jss1.jpg` | Phone photo of a printed table: tilted, uneven light, wooden table. 12 books with prices; 3 stationery lines to skip |
| `02_handwritten_ss1.jpg` | A list copied by hand onto ruled paper. 9 books; notes, lab coat and calculator to skip |
| `03_scanned_primary4.pdf` | A scanned PDF with no text layer (only AI can read it). 8 books with prices |

**From the command line** (scores each file against the right answers):
```bash
python scripts/check_ai_reading.py                  # the three samples
python scripts/check_ai_reading.py my_school.jpg    # any photo, PDF or Word file
```
**In the app:** sign in as Alhaji Bello → **Lists** → **Upload new list**, or use the new-school path above.
Make your own variations with `python scripts/make_test_lists.py`.

## 9. Deploy

**API on Render.** `render.yaml` is included: New → Blueprint → pick the repo. Or create a Web Service by hand:
- Root directory: *(repo root, because the API reads `data/`)*
- Build: `pip install -r api/requirements.txt`
- Start: `cd api && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment: `GEMINI_API_KEY`, `PYTHON_VERSION=3.12.7`, `CORS_ORIGINS=https://<your-vercel-app>`

The free plan sleeps after inactivity (the first request takes ~30 s) and its disk resets on redeploy, which is fine
for a demo because the database re-seeds itself. For real use, set `DATABASE_URL` to a Postgres database.

**Web on Vercel.** Import the repo, set **Root Directory** to `web`, add `API_URL=https://<your-render-api>`. Deploy.
Large phone photos are shrunk in the browser before upload, so they stay under Vercel's request size limit.

Then open the Vercel URL on your phone to see the install prompt.

## 10. Data pipeline and retraining
```bash
pip install -r requirements-data.txt
python scripts/parse_fme_list.py data/raw/official/fme_ranked_approved_2026_2028.pdf   # approved catalogue
python scripts/download_lists.py         # more school lists from data/raw/urls.txt
python scripts/ingest_school_lists.py    # -> data/processed/school_lists.json (uses Gemini if the key is set)
python scripts/build_notebook.py         # regenerate the notebook, then run it top to bottom
```
Running the notebook rewrites the model, its card and the impact basis in `api/models/`. Delete `api/passiton.db`
and restart the API to load new lists.

## 11. Configuration

`.env` at the project root (copy `.env.example`):

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | empty | AI list reading. Without it, Word and text PDFs use the rule-based reader; photos need the key |
| `GEMINI_MODEL` | `gemini-flash-lite-latest` | First model tried for reading lists and the helper |
| `GEMINI_BACKUP_MODELS` | `gemini-flash-latest,gemini-2.5-flash-lite` | Tried in order if the first model fails |
| `GEMINI_TIMEOUT_S` | `20` | Seconds before the helper moves to the next model |
| `GEMINI_LIST_TIMEOUT_S` | `60` | Seconds allowed to read a whole book list |
| `GROQ_API_KEY` | empty | Last-resort backup (text, photos and voice notes; not PDFs) |
| `GROQ_MODEL`, `GROQ_VISION_MODEL`, `GROQ_STT_MODEL` | Llama 3.3 70B, Llama 4 Scout, Whisper large v3 turbo | Groq models |
| `OTP_DEV_MODE` | `1` | Show sign-in codes on screen. Set `0` once an SMS provider is connected |
| `SEED_DEMO` | `1` | Seed demo families on first start |
| `LAUNCH_TARGET_FAMILIES` | `25` | Families a school needs before swaps work well (launch meter) |
| `DATABASE_URL` | SQLite in `api/` | Use Postgres in production |
| `CORS_ORIGINS` | `http://localhost:3000` | Only needed if the browser calls the API directly |

Prices, condition factors, uniform items, the fee split and the impact factors are in `api/app/config.py`, each with
its source or marked as an estimate.

## 12. Real vs simulated, limitations, roadmap

**The demo school.** Goodness and Mercy Secondary School, Kaduna (its bio, principal and PTA chair) is made up, so no
real school is shown with invented activity. Its book lists are the real lists of The International School,
University of Ibadan, 2025/26 and 2026/27, which is also the data the model and the impact basis were measured on.
DSC Technical High School's list is its real 2025/26 list.

**Real:** school book lists (ISI Ibadan 2025/26 and 2026/27, DSC Technical 2025/26, a Grade 9 list with prices), the
FME 2026–2028 approved list, list prices, the trained model, CO₂e factors, the news evidence above.
**Simulated (flagged `is_demo`):** families, listings, orders and public-school requests, so dashboards aren't empty.
**Test mode:** payments and SMS. **Generated:** the photos (AI image tool) and the film voice-over (offline
text-to-speech; drop natural-voice WAVs into `scripts/film/voice/` and re-run `make_films.py` to replace it).

**Limitations.** The model is trained on one school's year-to-year change (287 books), so it should be retrained as
more schools publish two lists in a row. Lists published online lean towards private schools. Book and garment weights
are estimates. User profiles come from press reports, not our own interviews.

**Roadmap.** Escrow payments through a Nigerian provider; SMS and WhatsApp codes and reminders; courier partners for
donations, paid from the delivery fund; primary-school lists; a resale-price model learnt from real swaps; retraining
on more schools.

## 13. Sources

- Nigerian Tribune, *Uncertainty over ban on disposable workbook…* (14 Sept 2026): resumption bills, ₦75,000 for books,
  ₦15,000 per uniform item. <https://tribuneonlineng.com/uncertainty-over-ban-on-disposable-workbook-with-textbooks-implementation/>
- Daily Trust, *Schools resume amid biting economy* (Sept 2025): ₦62,000 book list; parents refusing new uniforms.
  <https://dailytrust.com/schools-resume-amid-biting-economy>
- Nairametrics, *FG unveils policy to reduce education costs with reusable textbooks* (9 Jan 2026).
  <https://nairametrics.com/2026/01/09/fg-unveils-policy-to-reduce-education-costs-with-reusable-textbooks-uniform-calendar/>
- Federal Ministry of Information, *FG moves to cut education costs, promote sustainability with reusable textbook
  policy*. <https://fmino.gov.ng/fg-moves-to-cut-education-costs-promote-sustainability-with-reusable-textbook-policy/>
- BusinessDay, letter on annual textbook changes in Oyo; Edo four-year and Ogun six-year reuse rules.
  <https://businessday.ng/opinion/article/urgent-need-for-oyo-state-government-to-stop-annual-textbook-changes-in-schools/>
- AllAfrica / Daily Trust, *Parents, others support campaign against single-use textbooks* (Sept 2025).
  <https://allafrica.com/stories/202509110129.html>
- Leadership, *Quality, cost and access: the big test for Nigeria's textbook reform* (2026): textbook price ranges.
  <https://leadership.ng/quality-cost-and-access-the-big-test-for-nigerias-textbook-reform/>
- Leadership, on parents' WhatsApp groups and non-transferable textbooks. <https://leadership.ng/?p=456882>
- The Guardian Nigeria, *Back-to-school: parents struggle with steep tuition hike* (2025): fees up 25–100%; 35% of
  parents considering a switch to public school. <https://guardian.ng/?p=2676873>
- The Gazette, *Rising cost of school materials worries education stakeholders* (Oct 2026). <https://gazettengr.com/?p=500012>
- Statista / Federal Ministry of Education: junior secondary schools by ownership and enrolment, 2018/19.
  <https://statista.com/statistics/1268393/number-of-junior-secondary-schools-in-nigeria-by-ownership>,
  <https://statista.com/statistics/1268396/number-of-secondary-school-students-in-nigeria-by-gender>
- Wells, Boucher, Laurent & Villeneuve (2012). Carbon footprint assessment of a paperback book. *Journal of Industrial
  Ecology* 16(2), 212–222.
- Viscose, lyocell, cotton and polyester T-shirt LCA, *Sustainability* 18, 04070 (2026).
- Federal Ministry of Education, *List of Ranked and Approved Textbooks 2026–2028* (in `data/raw/official/`).
