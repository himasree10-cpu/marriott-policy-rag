# M2 take-home results - Himasree Puram

Index: `kb-2026.11.3`. Loyalty terms profile kept at **child 40 / overlap 10 / contextual header on**.

## Step 8 Retrieval comparison (python -m eval.run ...)
| Configuration | hit@1 | recall@6 | nDCG@6 | grounded | wrong | abstain_prec |
|---|---|---|---|---|---|---|
| dense only, no rerank | 0.79 | 1.00 | 0.91 | 0.89 | 0.04 | 0.67 |
| bm25 only, no rerank | 0.63 | 0.95 | 0.82 | 0.83 | 0.08 | 0.67 |
| hybrid, no rerank | 0.84 | 1.00 | 0.93 | 0.89 | 0.04 | 0.67 |
| hybrid + rerank | 0.89 | 1.00 | 0.94 | 0.89 | 0.04 | 0.67 |

Hybrid + rerank is the best ranking (hit@1 0.89, nDCG@6 0.94). BM25 alone misses lexical variants and raises the wrong-answer rate to 0.08.

## Step 7 Chunking choice for loyalty_terms (python -m eval.sweep ...)
Chosen child / overlap / header: **40 / 10 / header on**.

Active `loyalty_terms` sections are short: 22–66 words (only 3.1 late checkout = 62 and 3.2 breakfast = 66 are longer than 40). Sweep with header on:

| child | overlap | hit@1 | recall@6 | nDCG@6 | grounded | wrong | status_acc |
|---|---|---|---|---|---|---|---|
| 15 | 0 | 0.89 | 1.00 | 0.93 | 0.83 | 0.04 | 0.83 |
| 15 | 10 | 0.84 | 1.00 | 0.90 | 0.83 | 0.04 | 0.83 |
| 40 | 0 | 0.89 | 1.00 | 0.94 | 0.89 | 0.04 | 0.88 |
| 40 | 10 | 0.89 | 1.00 | 0.94 | 0.89 | 0.04 | 0.88 |
| 80 | 0 | 0.84 | 1.00 | 0.92 | 0.89 | 0.04 | 0.88 |
| 80 | 10 | 0.84 | 1.00 | 0.92 | 0.89 | 0.04 | 0.88 |

**Why 15 is too small.** A 15-word window splits every clause. Gold 2:00 pm vs Platinum 4:00 pm, and the breakfast-on-extension sentence, land in different children, so the scored window often lacks the operative number even when the parent is retrieved. Grounded falls from 0.89 to 0.83; with overlap 10, hit@1 also drops (0.89 → 0.84) because near-duplicate 15-word windows compete in the ranking.

**Why 80 dilutes the clause.** child=80 never splits these sections, so one dense vector mixes several rules (in 3.1: Gold 2:00 pm, Platinum 4:00 pm, availability, and the resort exemption). Similarity to a specific ask is pulled toward the other sentences. hit@1 falls 0.89 → 0.84 and nDCG@6 0.94 → 0.92 versus child 40, which keeps the short sections whole and only splits the two long ones.

**Why overlap makes no difference for sections of this length.** `windows()` returns the whole section when `len(words) <= child`. At child 80 every section fits; at child 40 only 3.1 and 3.2 overflow. Eval ranks **parent** section ids, so extra overlapping children of the same parent do not change recall@6 / grounded / wrong. Rows 40/0 and 40/10 are identical, as are 80/0 and 80/10. Overlap 10 is kept only to match the existing profile.

**What removing the header does to the wrong-answer rate.** Same sweep with `--no-header`:

| child | overlap | hit@1 | recall@6 | nDCG@6 | grounded | wrong | status_acc |
|---|---|---|---|---|---|---|---|
| 15 | 0 | 0.79 | 0.95 | 0.87 | 0.72 | 0.12 | 0.75 |
| 40 | 0 | 0.84 | 0.95 | 0.89 | 0.78 | 0.12 | 0.79 |
| 80 | 0 | 0.74 | 0.95 | 0.85 | 0.78 | 0.12 | 0.79 |

Wrong triples from **0.04 to 0.12**. The header prepends title, brand, region and section path; without it, dense retrieval confuses GLOBAL 3.1 with EMEA 3.4 and FAQ/OpenAPI neighbours. Grounded falls 0.89 → 0.78 and status_acc 0.88 → 0.79. Keep the contextual header on.

## Step 9 Abstain threshold
Chosen threshold: **0.42** is the config default. `python -m eval.threshold` rows:

| T | grounded | wrong | abstain_prec | status_acc |
|---|---|---|---|---|
| 0.30 | 1.00 | 0.08 | 1.00 | 0.92 |
| 0.34 | 0.94 | 0.04 | 0.80 | 0.92 |
| 0.38 | 0.94 | 0.04 | 0.80 | 0.92 |
| 0.42 | 0.89 | 0.04 | 0.67 | 0.88 |
| 0.46 | 0.89 | 0.04 | 0.67 | 0.88 |
| 0.50 | 0.89 | 0.04 | 0.67 | 0.88 |
| 0.54 | 0.72 | 0.08 | 0.50 | 0.75 |

0.34–0.38 is the better operating band: same wrong (0.04) as 0.42, higher abstain_prec (0.80 vs 0.67) and status_acc (0.92 vs 0.88), trading a little grounded coverage (0.94 vs 0.89). Raising T above 0.50 starts abstaining on real policy questions (grounded 0.72, wrong 0.08). 0.30 answers everything that should be grounded but doubles the wrong rate to 0.08. Left at 0.42 for this report; the evidence favours 0.38 if the threshold is retuned.

## Step 10 Example outputs (paste JSON from python -m rag.ask)
### grounded
`python -m rag.ask "Until what time can a Gold Elite member request late checkout?" --region AMER`
{
  "schema_version": "policy_result/v1",
  "status": "grounded",
  "passages": [
    {
      "chunk_id": "kb:loyalty-terms#3.1.0",
      "text": "Gold Elite members may request late checkout until 2:00 pm. Platinum Elite, Titanium Elite and Ambassador Elit...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:guest-faq#1.0",
      "text": "Standard checkout is 12:00 noon. Elite members can request late checkout at check-in; times depend on your tie...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:loyalty-api-openapi#2.0",
      "text": "Returns the list of elite benefits that apply to a given reservation id: late checkout time, welcome gift, upg...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:ritz-carlton-brand-standards#8.1.0",
      "text": "Standard checkout time at Ritz-Carlton hotels is 12:00 noon. Late checkout until 1:00 pm may be offered to any...",
      "scope": "Ritz-Carlton · GLOBAL"
    }
  ],
  "citations": [
    {
      "chunk_id": "kb:loyalty-terms#3.1.0",
      "doc_title": "Marriott Bonvoy Programme Terms (synthetic training copy)",
      "section_path": "3 Elite benefits > 3.1 Late checkout",
      "effective_from": "2026-01-01",
      "relevance": 0.979
    },
    {
      "chunk_id": "kb:guest-faq#1.0",
      "doc_title": "Guest FAQ - Stays and Benefits (synthetic training copy)",
      "section_path": "1 Can I check out later than noon?",
      "effective_from": "2026-01-20",
      "relevance": 0.896
    },
    {
      "chunk_id": "kb:loyalty-api-openapi#2.0",
      "doc_title": "Loyalty API - Operations Reference (synthetic training copy)",
      "section_path": "2 GET /members/{member_id}/benefits",
      "effective_from": "2026-01-05",
      "relevance": 0.584
    },
    {
      "chunk_id": "kb:ritz-carlton-brand-standards#8.1.0",
      "doc_title": "Ritz-Carlton Brand Standards - Guest Services (synthetic training copy)",
      "section_path": "8 Departure > 8.1 Checkout time",
      "effective_from": "2026-01-15",
      "relevance": 0.584
    }
  ],
  "reason": null,
  "conflicts": [],
  "overrides_applied": [],
  "index_version": "kb-2026.11.3",
  "trace_id": "d787eef14c38"
}

### abstain
`python -m rag.ask "What is the cancellation fee for rate code XYZ9?"`

{
  "schema_version": "policy_result/v1",
  "status": "abstain",
  "passages": [],
  "citations": [],
  "reason": "low_relevance",
  "conflicts": [],
  "overrides_applied": [],
  "index_version": "kb-2026.11.3",
  "trace_id": "7839fc904d5a"
}


### conflict
`python -m rag.ask "Do I earn points on a stay booked through Expedia?" --region EMEA`

{
  "schema_version": "policy_result/v1",
  "status": "conflict",
  "passages": [
    {
      "chunk_id": "kb:loyalty-terms#5.2.0",
      "text": "Stays booked through third-party travel sites (online travel agencies such as Expedia or Booking.com) are not ...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:guest-faq#2.0",
      "text": "Points and elite benefits generally require booking directly with Marriott. Some regions have different rules ...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:loyalty-terms-emea-addendum#5.2.0",
      "text": "At participating EMEA properties, stays booked through approved online travel agency partners earn base points...",
      "scope": "ALL · EMEA"
    },
    {
      "chunk_id": "kb:loyalty-faq-partners#2.0",
      "text": "No. Flights booked through partner travel sites do not earn hotel points; only hotel stays on qualifying rates...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:loyalty-terms#5.1.0",
      "text": "Members earn base points on qualifying rates booked directly through Marriott channels, including the Marriott...",
      "scope": "ALL · GLOBAL"
    },
    {
      "chunk_id": "kb:group-rate-policy#5.1.0",
      "text": "Meeting planners earn 2 points per US dollar on eligible meeting spend, up to 60,000 points per event. Attende...",
      "scope": "ALL · GLOBAL"
    }
  ],
  "citations": [
    {
      "chunk_id": "kb:loyalty-terms#5.2.0",
      "doc_title": "Marriott Bonvoy Programme Terms (synthetic training copy)",
      "section_path": "5 Earning points > 5.2 Third-party bookings",
      "effective_from": "2026-01-01",
      "relevance": 0.98
    },
    {
      "chunk_id": "kb:guest-faq#2.0",
      "doc_title": "Guest FAQ - Stays and Benefits (synthetic training copy)",
      "section_path": "2 Will I earn points if I booked through a travel website?",
      "effective_from": "2026-01-20",
      "relevance": 0.911
    },
    {
      "chunk_id": "kb:loyalty-terms-emea-addendum#5.2.0",
      "doc_title": "Bonvoy EMEA Regional Addendum (synthetic training copy)",
      "section_path": "5 Earning points > 5.2 Third-party bookings",
      "effective_from": "2026-03-01",
      "relevance": 0.972
    },
    {
      "chunk_id": "kb:loyalty-faq-partners#2.0",
      "doc_title": "Bonvoy Partner Earning FAQ (synthetic training copy)",
      "section_path": "2 Do I earn points on airline tickets booked through Marriott?",
      "effective_from": "2026-01-25",
      "relevance": 0.911
    },
    {
      "chunk_id": "kb:loyalty-terms#5.1.0",
      "doc_title": "Marriott Bonvoy Programme Terms (synthetic training copy)",
      "section_path": "5 Earning points > 5.1 Eligible rates",
      "effective_from": "2026-01-01",
      "relevance": 0.574
    },
    {
      "chunk_id": "kb:group-rate-policy#5.1.0",
      "doc_title": "Group and Meetings Rate Policy (synthetic training copy)",
      "section_path": "5 Points for meetings > 5.1 Planner points",
      "effective_from": "2026-02-01",
      "relevance": 0.407
    }
  ],
  "reason": null,
  "conflicts": [
    [
      "kb:loyalty-terms#5.2",
      "kb:loyalty-terms-emea-addendum#5.2"
    ]
  ],
  "overrides_applied": [],
  "index_version": "kb-2026.11.3",
  "trace_id": "bf85e2865f36"
}
