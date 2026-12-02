# Competitor Analysis — Study-Abroad Matching Platforms

**Reviewed:** 1 December 2026
**Sites:** [unioku.com/arama](https://unioku.com/arama) (Türkiye) · [unipilotai.com/match](https://unipilotai.com/match) (global) · [craydel.com/trymatchmaker](https://craydel.com/trymatchmaker) (Africa)
**Why:** suggested by teaching staff after Round 1. Feeds `use_case_definition.md`,
`strategic_plan.md` and `roi_risk_assessment.md`.

---

## 1. The three in one table

| | **Unioku** | **UniPilot AI** | **Craydel** |
|---|---|---|---|
| Market | Türkiye → Europe | Global | Africa → UK/US/CA/AU |
| Catalogue | 833 universities (505 Germany) | not stated | 600+ universities, 45,000+ courses, 50 destinations |
| Core mechanism | **Filter-based search** | **9-question Smart Match**, top 20 | **3-input matcher**, 5 of 20 shown |
| Inputs required | none — filters only | 9 questions | field of study, budget, grade |
| Signup to see results | no | **no** | no |
| Time to first result | instant | ~2 minutes | ~1 minute |
| Personalisation | none | moderate | moderate |
| Revenue model | consultancy fees, paid course site, sales calls | **affiliate** (disclosed in footer) | agency (**ICEF accredited**) + Craydel Premium |
| Physical presence | 4 offices (İstanbul, İzmir, Samsun, Berlin) | none | 9 offices across 5 African countries |
| Trust signals | phone numbers, WhatsApp, forum, KVKK | "All systems normal", LinkedIn/IG | 25K matched · 1K enrolled · 4.9★ · press logos · named testimonials |

---

## 2. Unioku — the direct Turkish competitor

A traditional education consultancy with a good search engine bolted on. Its
funnel is: browse → *Ücretsiz Ön Değerlendirme* form → sales call (Calendly) →
paid consultancy.

**What it does better than Unioptt, and we should be honest about this:**

- **833 universities against our 94.** Nine times the catalogue.
- **The whole ladder of options, not just a bachelor's degree:** Studienkolleg,
  Ausbildung, language schools, summer schools, internships, certificates, high
  school. A Turkish family exploring Germany often needs the *Ausbildung* or
  *Studienkolleg* route, and we cannot show either.
- **Şartlı Kabul (conditional admission) filtering, with the German level
  attached** — Sıfır Almanca, A1.2, A2.2, B1.2, B2.2, C1.2. For a Turkish student
  without German this is the single most practical filter on the site, and we do
  not have it.
- **Local trust:** three Turkish phone numbers in the header, four offices,
  WhatsApp support, an active forum.

**Where it is weak:**

- **No matching at all.** Sorting is by department count or alphabetical. A
  student cannot sort by cost, quality, employment outcome or fit. The 833
  records are a catalogue, not a recommendation.
- **No personalisation.** The same 833 results for everyone.
- **An unexplained "Ortalama: 7.89" score** on each university with no stated
  basis — precisely the opacity Chleo objects to.
- **The search exists to generate a consultancy lead.** Every path ends at the
  form and the sales call.

---

## 3. UniPilot AI — the product benchmark

**Smart Match: nine questions, no signup, top 20 results.** The page says it
plainly: *"A few quick questions — no signup needed."* Account creation is
offered only once the student wants to **save** matches — value first, identity
second.

Around it sits a wide tool surface, each piece a separate entry point: Grade
Calculator, University Finder, Savings Calculator, SOP Builder, Application
Checklist, Language Prep, Scholarship matcher, Online programmes, Consultants
directory, Glossary, Visa guides, plus fourteen destination landing pages
(Türkiye among them) that are clearly built for search traffic.

**Revenue is affiliate**, disclosed in the footer. The same conflict of interest
Unioptt was founded to avoid, simply stated in small print rather than hidden.

**What to take from it:** the nine-question gate. They judged that nine
questions is what a stranger will answer before seeing anything.

---

## 4. Craydel — the uncomfortable one

Craydel is the closest strategic analogue to Unioptt, and it already occupies
the positioning:

> **"We don't push universities. We match you to the ones where students like
> you succeed — based on outcomes data, not commission rates."**

That is, almost word for word, Unioptt's pitch. Their four-step journey —
Find Your Best Fit → See What You Qualify For → Apply With Expert Backup →
Track Every Step — is also the journey Unioptt is building.

**But look at the footer: they are ICEF accredited**, which is an agency
accreditation, with nine physical offices and counsellors who review each
application before it goes out. So the anti-commission language sits on top of
an agency business. The claim is marketing; the model is the one it criticises.

**This is the most important finding in this review**, and it cuts two ways:

1. **The claim alone is worthless.** "We don't take commission" is already said
   by a competitor who does. Saying it louder achieves nothing.
2. **Therefore the differentiator has to be demonstrable, not stated.** Unioptt
   has something Craydel does not: every statement in a result carries its
   provenance — Verified, Inferred, Needs Review or Unknown — with the source
   behind it. A student can click and see *why*. That is a property of the
   software, checkable in thirty seconds, not a sentence on a landing page.

It maps exactly onto the Round 1 scenario: Chleo distrusts AI because it is not
transparent. The answer is not to promise transparency. It is to show the
evidence layer.

**Also worth noting:** 25,000 matched against 1,000 enrolled — a 4% conversion
from match to enrolment. A useful external benchmark for the ROI model, and a
reminder that matching volume and revenue are very different numbers.

---

## 5. What this means for Unioptt

### 5.1 The gap that matters most: time to first value

| Product | What a stranger must do before seeing a single result |
|---|---|
| Unioku | nothing |
| Craydel | 3 inputs |
| UniPilot | 9 questions |
| **Unioptt** | **register · parental consent by email OTP · profile · 76 assessment items — 20–25 minutes** |

Every competitor shows results before asking who you are. Unioptt asks for
everything first. Measured completion time in testing was 20–25 minutes, and
that is *before* the parental-consent email round trip for a minor.

For a pilot of fifty 17-year-olds this is the single largest risk to getting any
data at all. It is also fixable with machinery that already exists: the engine
treats a missing battery as neutral by design (`*_completed = False` → 50), and
that path is tested. Matching can run on the profile alone, with the assessment
offered afterwards as a refinement.

### 5.2 Where Unioptt is genuinely ahead

- **Recognition of Turkish diplomas as a determination, not a filter.** Unioku
  filters by German language level for conditional admission; nobody answers
  *"will my Anadolu Lisesi diploma be accepted for this programme, and on what
  authority?"* Our `country_rules.json` carries anabin/KMK and Nuffic sources
  with a verification status per row. This is the question Turkish families
  actually ask first and the one none of the three answers.
- **Evidence-gated explanation.** Per-claim provenance, confidence scoring, and
  graceful degradation that refuses to assert what it cannot support.
- **No commission anywhere in the model** — and, unlike Craydel, nothing in the
  footer contradicting it.
- **Published method limitations.** `docs/psychometric-findings-log.md` records
  what we tested, what failed and what we removed. No competitor publishes
  anything comparable, and for a transparency-led product the willingness to
  publish failures *is* the proof.

### 5.3 Where Unioptt is behind

| Gap | Competitor benchmark | Severity |
|---|---|---|
| Time to first result | 0–9 questions vs our 20–25 min | **Critical** — blocks the pilot |
| Catalogue size | 94 vs 833 (Unioku) / 600+ (Craydel) | High — but quality-per-row is our claim |
| Non-degree routes (Studienkolleg, Ausbildung, language schools) | Unioku covers all | High for the German market specifically |
| Conditional admission by language level | Unioku filters it | Medium |
| Trust signals | offices, phone numbers, testimonials, press | Medium — we have none yet |
| Tool surface as entry points | UniPilot has nine | Low for now — focus beats breadth |

### 5.4 Three decisions this review suggests

1. **Make the assessment optional, not a gate.** Profile → results → *"answer 30
   more questions to refine these"*. Uses the graceful-degradation path already
   built and tested. This is the one product change worth making before the
   pilot.
2. **Lead with recognition, not with matching.** "Will my diploma be accepted?"
   is the question competitors leave unanswered and the one we can answer with a
   citable source. It is a sharper wedge than "we match you better".
3. **Stop claiming no-commission as the differentiator.** Craydel proves the
   claim is cheap. Demonstrate the evidence layer instead — it is the thing that
   cannot be copied by rewriting a landing page.

---

> **Before submitting:** rewrite in your own words. The observations and figures
> are from the live sites on 1 December 2026 and are reproducible; the sentences
> should be yours. Note also that all three sites change frequently — record the
> date of review, as above, and say so in the presentation.
