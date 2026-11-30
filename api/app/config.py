"""Central configuration. Values come from environment variables (see .env.example)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]          # repo root
API_DIR = ROOT_DIR / "api"
DATA_DIR = ROOT_DIR / "data"

load_dotenv(ROOT_DIR / ".env")
load_dotenv(API_DIR / ".env")


class Settings:
    # --- AI -----------------------------------------------------------------
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
    # Tried in order when the main model fails (retired, over quota, overloaded or too slow).
    gemini_backup_models: list[str] = [m.strip() for m in os.getenv(
        "GEMINI_BACKUP_MODELS", "gemini-flash-latest,gemini-2.5-flash-lite").split(",") if m.strip()]
    gemini_timeout_s: int = int(os.getenv("GEMINI_TIMEOUT_S", "20"))            # chat
    gemini_list_timeout_s: int = int(os.getenv("GEMINI_LIST_TIMEOUT_S", "60"))  # reading a whole book list
    gemini_embed_model: str = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
    # Groq: last-resort backup (text, photos and voice notes; not PDFs).
    groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    groq_vision_model: str = os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")
    groq_stt_model: str = os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo")

    # --- Storage --------------------------------------------------------------
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{API_DIR / 'passiton.db'}")

    # --- Web ------------------------------------------------------------------
    cors_origins: list[str] = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()
    ]

    # --- Matching thresholds (0-100) -----------------------------------------
    match_accept: float = float(os.getenv("MATCH_ACCEPT", "85"))
    match_review: float = float(os.getenv("MATCH_REVIEW", "70"))

    # --- Policy scope ----------------------------------------------------------
    # Phase 1 of the FME 2026-2028 Ranked & Approved Textbooks covers these classes only.
    ranked_classes: tuple[str, ...] = tuple(
        c.strip() for c in os.getenv("RANKED_CLASSES", "P1,P4,JSS1,SS1").split(",") if c.strip()
    )

    # --- PassItOn ---------------------------------------------------------------
    # Show login codes on screen instead of sending SMS (demo / local testing). Set to 0 in production
    # once an SMS provider (e.g. Termii) is wired in.
    otp_dev_mode: bool = os.getenv("OTP_DEV_MODE", "1") == "1"
    service_fee_per_item: int = int(os.getenv("SERVICE_FEE_PER_ITEM", "200"))
    seed_demo: bool = os.getenv("SEED_DEMO", "1") == "1"

    @property
    def ai_enabled(self) -> bool:
        return bool(self.gemini_api_key or self.groq_api_key)


settings = Settings()


# ---------------------------------------------------------------------------
# Impact & price assumptions.
# Every number here is an ASSUMPTION with a source note. Replace with better data
# as it becomes available; the whole app reads from this one place.
# ---------------------------------------------------------------------------
PRICE_ASSUMPTIONS_NGN = {
    # Used only when a list doesn't print a price (list prices always win).
    # primary: mid-point of Leadership's 2026 market checks (NGN 1,500-5,000).
    "primary": 3_250,
    # junior secondary: median of 18 Nigerian-published JSS textbooks priced on a real 2025/26 school list
    # (NGN 900-5,500, median 4,100). Conservative: Leadership's 2026 market range is NGN 4,000-6,500.
    "junior_secondary": 4_100,
    # senior secondary: mid-point of Leadership's NGN 4,000-6,500 (no observed SS prices yet).
    "senior_secondary": 5_250,
    "default": 4_500,
}

# Condition -> share of the new price a fair second-hand price starts from (before demand adjustment).
CONDITION_FACTOR = {"like_new": 0.6, "good": 0.5, "fair": 0.35}

# Uniform items most Nigerian secondary schools ask for. Prices are ASSUMPTIONS (Lagos/Kaduna 2026 school-shop
# prices) to verify with schools; each school can override its own list.
UNIFORM_TEMPLATE = [
    # slug, title, typical new price (NGN), kg of textile/material
    ("shirt", "School shirt", 6_000, 0.25),
    ("trousers-skirt", "Trousers or skirt", 7_500, 0.45),
    ("sportswear", "Sportswear set (house colour)", 8_000, 0.40),
    ("cardigan", "Cardigan / sweater", 9_000, 0.45),
    ("sandals", "School sandals", 7_000, 0.60),
    ("bag", "School bag", 12_000, 0.80),
]
UNIFORM_SIZES = ["Age 9-10", "Age 11-12", "Age 13-14", "Age 15-16", "Adult S", "Adult M", "Adult L"]

IMPACT_ASSUMPTIONS = {
    # Average mass of one school textbook (paperback). ESTIMATE: weigh a sample of real books to refine.
    "kg_paper_per_book": {"primary": 0.25, "junior_secondary": 0.45, "senior_secondary": 0.55, "default": 0.40},
    # kg CO2e to make one new paperback book, cradle-to-gate: 2.71 kg (Wells et al., 2012, Journal of Industrial
    # Ecology 16(2):212-222). Conservative: US industry-wide estimates are ~3 kg/book and a US textbook study ~5.8 kg.
    "kg_co2e_per_book": 2.71,
    # kg CO2e per kg of new garment: cotton T-shirt 14.1 kg CO2e/kg (Sustainability 18:04070, 2026), the lowest
    # of the fibres compared, so conservative for polyester-cotton uniforms. Also applied to sandals and bags
    # as an approximation.
    "kg_co2e_per_kg_textile": 14.1,
}
IMPACT_SOURCES = [
    "Wells, Boucher, Laurent & Villeneuve (2012). Carbon Footprint Assessment of a Paperback Book. Journal of Industrial Ecology 16(2), 212-222.",
    "Viscose, Lyocell, cotton and polyester T-shirt LCA, Sustainability 18, 04070 (2026): cotton 14.1 kg CO2e/kg.",
]

# ---------------------------------------------------------------------------
# Where the service fee goes (per item). The PTA share is what makes a school want to run Swap Day; the delivery
# share pays for carrying donated books to public schools (a bike courier or the PTA's own driver).
# ---------------------------------------------------------------------------
FEE_SPLIT_NGN = {"passiton": 100, "pta_fund": 50, "delivery_fund": 50}

# A swap needs enough families from the SAME school. Below this many, a school is "getting started".
LAUNCH_TARGET_FAMILIES = int(os.getenv("LAUNCH_TARGET_FAMILIES", "25"))

# Basis for "what this would mean at scale", measured from real school lists in notebooks/01_passiton_models.ipynb.
# The notebook writes api/models/impact_basis.json; these are the values it produced, used if that file is missing.
PROJECTION_BASIS = {
    "books_per_pupil": 16.0,          # core textbooks a JSS pupil needs (demo school 2026/27 list)
    "share_still_on_list": 0.603,     # share of last year's textbooks still on the same class list (173 of 287)
    "median_new_price": 4_100,        # median new price of JSS textbooks on a real 2025/26 list
    "resale_share": 0.5,              # a hand-me-down sells for about half the new price
    "kg_paper_per_book": 0.45,
    "kg_co2e_per_book": 2.71,
    "source": "Measured from two years of real book lists of a Nigerian secondary school (2025/26 and 2026/27), the lists the demo school uses.",
}
_basis_file = API_DIR / "models" / "impact_basis.json"
if _basis_file.exists():
    import json as _json
    PROJECTION_BASIS.update(_json.loads(_basis_file.read_text()))
