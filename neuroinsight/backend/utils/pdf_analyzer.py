"""
NeuroInsight - PDF Patient Record Analyzer
Extracts text from uploaded patient records / treatment histories (PDF) and
runs a curated keyword analysis against an ASD-relevant clinical lexicon.

Returns structured findings the front-end can use to:
  • surface detected risk indicators in the report
  • auto-suggest values for the Initial Screening binary flags
  • supply additional context to the ML pipeline (counts feed an
    "ml_pdf_evidence_score" that lifts the existing risk signal)
"""
import io
import re
from typing import Dict, Any, List, Tuple

try:
    from pypdf import PdfReader
except ImportError:                                 # pragma: no cover
    PdfReader = None


# ---------------------------------------------------------------------------
# Clinical lexicon — phrase → (feature_flag_to_set, category, severity_weight)
#
# severity_weight is a 0.0–1.0 contribution toward the aggregate evidence
# score that boosts the ML feature `ml_pdf_evidence_score` (clamped 0–1).
# ---------------------------------------------------------------------------
_LEXICON: List[Tuple[str, str, str, float]] = [
    # --- Family / genetic background -> family_history_asd ---
    (r"\bfamily history of (autism|asd)\b",            'family_history_asd',          'family',         0.20),
    (r"\b(sibling|brother|sister|cousin) (with|has) (autism|asd)\b", 'family_history_asd', 'family',     0.20),
    (r"\b(autism|asd) runs in (the )?family\b",        'family_history_asd',          'family',         0.20),

    # --- Birth history -> premature_birth ---
    (r"\bpremature(ly)? born\b",                       'premature_birth',             'birth',          0.10),
    (r"\bpre-?term( birth| delivery)?\b",              'premature_birth',             'birth',          0.10),
    (r"\bborn at \d{2} weeks?\b",                      'premature_birth',             'birth',          0.10),
    (r"\bgestational age:? *3[0-6] weeks?\b",          'premature_birth',             'birth',          0.10),

    # --- Birth complications ---
    (r"\bbirth complication[s]?\b",                    'birth_complications',         'birth',          0.10),
    (r"\bperinatal (hypoxia|asphyxia|distress)\b",     'birth_complications',         'birth',          0.15),
    (r"\bneonatal (icu|jaundice|seizure[s]?)\b",       'birth_complications',         'birth',          0.10),
    (r"\bemergency (c[- ]section|caesarean)\b",        'birth_complications',         'birth',          0.05),
    (r"\blow birth weight\b",                          'birth_complications',         'birth',          0.05),

    # --- Developmental delay history ---
    (r"\bdevelopmental delay\b",                       'developmental_delay_history', 'development',    0.20),
    (r"\bspeech (and )?language delay\b",              'developmental_delay_history', 'development',    0.15),
    (r"\bdelayed milestones?\b",                       'developmental_delay_history', 'development',    0.15),
    (r"\bglobal developmental delay\b",                'developmental_delay_history', 'development',    0.20),
    (r"\blate (talker|walker)\b",                      'developmental_delay_history', 'development',    0.10),
    (r"\bregression in (speech|skills)\b",             'developmental_delay_history', 'development',    0.20),

    # --- Existing diagnoses (no flag, but strong evidence) ---
    (r"\bautism (spectrum disorder|spectrum|disorder)?\b", None,                      'diagnosis',      0.30),
    (r"\basd\b",                                       None,                          'diagnosis',      0.30),
    (r"\bpdd[-\s]?nos\b",                              None,                          'diagnosis',      0.20),
    (r"\basperger['’]?s?\b",                           None,                          'diagnosis',      0.20),
    (r"\bsensory processing disorder\b",               None,                          'sensory',        0.10),

    # --- Co-occurring concerns ---
    (r"\badhd\b",                                      None,                          'co-occurring',   0.05),
    (r"\bepilep(sy|tic)\b",                            None,                          'co-occurring',   0.10),
    (r"\bseizure disorder\b",                          None,                          'co-occurring',   0.10),
    (r"\bhearing (impair(ed|ment)|loss)\b",            None,                          'co-occurring',   0.05),
    (r"\bvision impair(ed|ment)\b",                    None,                          'co-occurring',   0.05),
    (r"\bintellectual disability\b",                   None,                          'co-occurring',   0.10),
    (r"\bdown syndrome\b",                             None,                          'co-occurring',   0.10),
    (r"\bfragile x\b",                                 None,                          'co-occurring',   0.15),

    # --- Behavior / treatment cues ---
    (r"\b(stimming|self[- ]stimulat\w+)\b",            None,                          'behavior',       0.10),
    (r"\bhand[- ]flapping\b",                          None,                          'behavior',       0.10),
    (r"\brepetitive behaviou?rs?\b",                   None,                          'behavior',       0.10),
    (r"\bechola(lia|lic)\b",                           None,                          'behavior',       0.15),
    (r"\bpoor eye contact\b",                          None,                          'behavior',       0.10),
    (r"\b(applied behavio[u]?r analysis|aba therapy)\b", None,                        'treatment',      0.10),
    (r"\bspeech therapy\b",                            None,                          'treatment',      0.05),
    (r"\boccupational therapy\b",                      None,                          'treatment',      0.05),
    (r"\bearly intervention (program|services)?\b",    None,                          'treatment',      0.05),
    (r"\bindividualized education (plan|program)\b",   None,                          'treatment',      0.05),
    (r"\biep\b",                                       None,                          'treatment',      0.05),
]


def _extract_text(file_bytes: bytes) -> str:
    """Extract text from a PDF byte stream. Empty string on failure."""
    if PdfReader is None:
        raise RuntimeError("pypdf is not installed. Run: pip install pypdf")
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except Exception as e:
        raise ValueError(f"Could not read PDF: {e}")

    parts: List[str] = []
    for page in reader.pages:
        try:
            parts.append(page.extract_text() or '')
        except Exception:
            # A single bad page should not abort the whole document.
            continue
    return '\n'.join(parts)


def _scan_lexicon(text_lower: str) -> Tuple[List[Dict[str, Any]], Dict[str, int], Dict[str, int], float]:
    """
    Scan text against the lexicon.

    Returns
    -------
    matches            : list of {phrase, snippet, category, suggested_flag}
    flag_counts        : {feature_flag: hit_count}
    category_counts    : {category: hit_count}
    evidence_score     : float in [0, 1] — aggregated severity, clamped
    """
    matches: List[Dict[str, Any]] = []
    flag_counts: Dict[str, int] = {}
    category_counts: Dict[str, int] = {}
    evidence_raw = 0.0

    for pattern, flag, category, weight in _LEXICON:
        for m in re.finditer(pattern, text_lower, flags=re.IGNORECASE):
            start = max(0, m.start() - 40)
            end   = min(len(text_lower), m.end() + 40)
            snippet = text_lower[start:end].strip().replace('\n', ' ')
            matches.append({
                'phrase':           m.group(0),
                'snippet':          f"…{snippet}…",
                'category':         category,
                'suggested_flag':   flag,
            })
            if flag:
                flag_counts[flag] = flag_counts.get(flag, 0) + 1
            category_counts[category] = category_counts.get(category, 0) + 1
            evidence_raw += weight

    # Clamp aggregate evidence to [0, 1]; a couple of strong hits saturates it.
    evidence_score = round(min(evidence_raw, 1.0), 4)
    return matches, flag_counts, category_counts, evidence_score


def analyze_pdf(file_bytes: bytes, *, max_pages_text: int = 8000) -> Dict[str, Any]:
    """
    Main entry point — extract + analyse a single PDF file.

    Parameters
    ----------
    file_bytes      : raw PDF content
    max_pages_text  : characters of extracted text to keep in the response

    Returns
    -------
    dict with:
        success           : bool
        text_length       : int
        text_preview      : first N chars of extracted text (for transparency)
        matches           : per-phrase matches with snippet context
        flag_counts       : {feature_flag: count}
        category_counts   : {category: count}
        suggested_flags   : {feature_flag: '0'|'1'} — for one-click form fill
        evidence_score    : float 0-1  (becomes ml_pdf_evidence_score feature)
        ml_features       : dict of features to merge into the predict() payload
        summary           : short human-readable summary line
    """
    text = _extract_text(file_bytes)
    if not text.strip():
        return {
            'success':         False,
            'error':           'No extractable text found. The PDF may be a scanned image.',
            'text_length':     0,
            'matches':         [],
            'flag_counts':     {},
            'category_counts': {},
            'suggested_flags': {},
            'evidence_score':  0.0,
            'ml_features':     {},
            'summary':         'PDF contained no extractable text.',
        }

    text_lower = text.lower()
    matches, flag_counts, category_counts, evidence_score = _scan_lexicon(text_lower)

    # Any flag with at least one hit is suggested as "1" (Yes)
    suggested_flags = {flag: '1' for flag, count in flag_counts.items() if count > 0}

    # Features merged into the ML predict() payload.
    # `ml_pdf_evidence_score` is added as additional context in the report; the
    # trained model's own feature_cols list will silently drop it if absent
    # there, but the binary flag overrides it suggests do feed straight in.
    ml_features = {
        'ml_pdf_evidence_score': evidence_score,
    }

    # Human-readable summary
    if not matches:
        summary = "No ASD-relevant phrases detected in the document."
    else:
        cat_summary = ', '.join(f"{c} ({n})" for c, n in
                                sorted(category_counts.items(), key=lambda x: -x[1]))
        summary = (
            f"{len(matches)} relevant phrases detected across: {cat_summary}. "
            f"Aggregate evidence score: {evidence_score:.2f}."
        )

    return {
        'success':         True,
        'text_length':     len(text),
        'text_preview':    text[:max_pages_text],
        'matches':         matches,
        'flag_counts':     flag_counts,
        'category_counts': category_counts,
        'suggested_flags': suggested_flags,
        'evidence_score':  evidence_score,
        'ml_features':     ml_features,
        'summary':         summary,
    }
