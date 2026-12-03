# GDPR Documentation — Unioptt

**Round 2 · Capstone, Ironhack AI Consulting**
**Author / Controller:** Elif Yurdakul · **Date:** 3 December 2026

> **Verification note.** Article references were written from working
> knowledge and secondary sources, not checked against the Official Journal
> text. Items marked ⚠️ are unverified facts about the deployment that the
> operator must confirm. This is a student compliance exercise, not legal
> advice.

---

## 1. Who the controller is, and why it matters here

**Controller:** Elif Yurdakul, a natural person resident in Berlin, Germany.
There is no company. Unioptt is operated personally.

Three consequences follow, and the third is the uncomfortable one.

**GDPR applies through Art. 3(1), establishment.** The controller is
established in Germany, so the Regulation covers this processing irrespective
of where the data subjects are. It is not necessary to argue about Art. 3(2)
and the targeting test.

**KVKK applies in parallel.** The data subjects are in Türkiye, which brings
Law No. 6698 into play alongside the GDPR. The two regimes are close but not
identical — most relevantly on cross-border transfer, where KVKK's regime is
stricter and more formal than the GDPR's adequacy mechanism. Compliance with
one does not establish compliance with the other.

**Liability is personal.** With no legal entity there is no corporate veil. A
complaint to a supervisory authority, or a breach involving minors'
psychometric data, is answered by the operator personally. The privacy notice
must also name a natural person and give contact details, which for a private
individual means publishing a contact address — a correspondence or virtual
office address is the ordinary way to avoid publishing a home address.

**Recommendation, recorded here because it is a compliance matter and not only
a business one: form a legal entity before the pilot opens.** Fifty students,
most of them minors, is the point at which personal liability stops being
theoretical.

| | |
|---|---|
| Controller | Elif Yurdakul, Berlin, Germany |
| Contact | ⚠️ to be published in the privacy notice |
| DPO | Not required. Not a public authority; processing is not large-scale systematic monitoring as a core activity, and the psychometric data processed is not an Art. 9 special category |
| Representative (Art. 27) | Not required — the controller is established in the Union |
| Supervisory authority | Berlin Commissioner for Data Protection and Freedom of Information |
| Parallel regime | KVKK (Türkiye), Law No. 6698 |

---

## 2. Data flow map

```
  STUDENT (Türkiye, usually 16–18)                 PARENT (Türkiye)
        │                                                │
        │ registration, profile, assessment              │ consent e-mail
        ▼                                                ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  FRONTEND — Netlify CDN                                       │
  │  localStorage: session id, step reached, event buffer          │
  └───────────────────────────────┬───────────────────────────────┘
                                  │  HTTPS
                                  ▼
  ┌───────────────────────────────────────────────────────────────┐
  │  API — FastAPI on Render        ⚠️ region to confirm           │
  │  matching · scoring · consent OTP · report generation          │
  └───────────┬──────────────────────────────┬────────────────────┘
              │                              │
              ▼                              ▼
  ┌───────────────────────┐      ┌──────────────────────────────┐
  │  DATABASE — Supabase   │      │  E-MAIL — SMTP  ⚠️ provider   │
  │  Postgres, London (UK) │      │  parent consent + report     │
  │                        │      └──────────────────────────────┘
  │  users · profiles      │
  │  psychometric results  │
  │  consent OTP (bcrypt)  │
  │  match logs            │
  │  analytics events      │
  └───────────────────────┘

  No data is sent to any university, agency or advertising network.
  No commission relationship exists with any institution.
```

---

## 3. Register of processing activities (Art. 30)

| # | Activity | Categories of data | Subjects | Purpose | Legal basis | Retention | Recipients |
|---|---|---|---|---|---|---|---|
| 1 | Account and parental consent | Student e-mail, parent e-mail, hashed OTP, consent timestamp | Student (minor), parent | Establish an account and obtain the consent of the holder of parental responsibility | Art. 6(1)(a) consent, with Art. 8 parental authorisation | **⚠️ undefined** | Supabase, SMTP provider |
| 2 | Academic and financial profile | City, birth year, citizenship, school, curriculum, GPA, exam scores, languages, budget, scholarship need | Student | Determine eligibility and affordability | Art. 6(1)(a) | **⚠️ undefined** | Supabase |
| 3 | Psychometric assessment | Item-level Likert responses and derived scale scores (RIASEC interests, IPIP personality) | Student | Refine the programme shortlist by subject interest | Art. 6(1)(a) | **⚠️ undefined** | Supabase |
| 4 | Match logging | Input snapshot, ranked results, engine version | Student | Reproducibility, debugging, and the evidence base for evaluating the method | Art. 6(1)(f) legitimate interest, balanced in §5 | **⚠️ undefined** | Supabase |
| 5 | Product analytics | Session id, step reached, feature events, timings | Student | Measure completion and abandonment | Art. 6(1)(a) consent — **⚠️ no consent mechanism exists today** | **⚠️ undefined** | Supabase |
| 6 | Parent report by e-mail | Student name, shortlist, cost summary | Student, parent | Inform the family | Art. 6(1)(a) | Held by the e-mail provider | SMTP provider |

**Two gaps this table makes visible, neither of which is softened:**

- **No retention period is defined for anything.** Art. 5(1)(e) requires
  storage limitation. This is the clearest shortfall in the current state.
- **Analytics has no consent mechanism.** Events are buffered in localStorage
  and posted to `/analytics/ingest`. Writing to and reading from terminal
  equipment engages the ePrivacy Directive and needs consent, and the
  subsequent processing needs a lawful basis. Neither is in place.

### Proposed retention, for the operator to adopt

| Data | Proposed | Reasoning |
|---|---|---|
| Account and consent record | 3 years from last login | Consent records must be demonstrable for as long as the processing is relied upon |
| Profile | 24 months from last login, then deletion | An application cycle plus one repeat year |
| Psychometric responses | 24 months, or on request | No reason to hold interests measured years earlier |
| Match logs | 24 months, pseudonymised after 6 months | Long enough to evaluate the method, short enough not to retain a profile indefinitely |
| Analytics | 14 months, aggregated thereafter | Enough for a seasonal comparison |

---

## 4. Transfers outside the EEA

| Processor | Role | Location | Mechanism | Art. 28 contract |
|---|---|---|---|---|
| Supabase | Database | **London, United Kingdom** | Third country since Brexit; covered by the Commission's **UK adequacy decision** ⚠️ confirm the current review date | ⚠️ **DPA not yet executed** |
| Render | API hosting | **Oregon, United States** — confirmed 3 Dec 2026. Every API request carries personal data, including minors' assessment responses, to the US | Standard contractual clauses, incorporated in Render's DPA | ⚠️ **DPA not yet signed** — it is published and ready on Render's Compliance page |
| Netlify | Frontend CDN | Global edge, US company | SCCs via the provider's terms | ⚠️ to be confirmed |
| SMTP provider | Consent and report e-mail | ⚠️ to be confirmed; if Gmail, United States | SCCs | ⚠️ to be confirmed |

### The current architecture sends minors' data across the Atlantic twice

The API is in Oregon and the database is in London. Every request therefore
crosses the Atlantic westward to be processed and eastward to be stored, and
back again with the response. The personal data concerned includes the
assessment responses of people who are mostly under eighteen.

This is lawful with the SCCs in Render's DPA, once that DPA is signed. It is
not, however, a good arrangement, and the alternative is better on two counts
at once:

**Moving the API to Frankfurt removes the transfer entirely** — data would
stay within the EEA and the US leg disappears from the register, the notice
and the risk assessment. It also puts the API next to its database, which
removes a transatlantic round trip from every query. The compliance fix and
the latency fix are the same change.

Render does not allow an existing service to change region: a new service is
created in the target region and `NEXT_PUBLIC_API_URL` is repointed in
Netlify. That is a deployment, not a migration, but it is not a change to make
the day before a submission. **Scheduled before the pilot, not before the
demo.**

**Action, before the pilot:**

1. **Execute the DPAs** with Render and Supabase. Art. 28 requires a written processor contract; Render publishes one ready to sign.
2. **Move the API to Frankfurt**, then remove the US transfer from this register and the privacy notice.
3. **Until then, disclose the US transfer** in the privacy notice in plain words.
4. **Check the KVKK position separately.** Türkiye's cross-border transfer rules do not recognise the EU adequacy framework. Transfers out of Türkiye have their own requirements, and the data subjects are Turkish.

---

## 5. DPIA — psychometric profiling of minors

Art. 35 requires an assessment where processing is likely to result in a high
risk, and explicitly where it involves systematic and extensive profiling or
large-scale processing concerning vulnerable subjects. Children are named in
the guidance as vulnerable. **A DPIA is required for this activity.**

### Description

Students aged roughly 16–18 answer 76 Likert items across two batteries. The
responses produce interest and personality scale scores, which feed a
recommendation about where to spend the next three to five years of their
life and a substantial amount of their family's money.

### Necessity and proportionality

| Question | Assessment |
|---|---|
| Is the processing necessary for the purpose? | **Partly.** Matching works without it: the engine scores a missing battery as neutral by design. Since 1 December the assessment is optional and offered after the first results |
| Is the data minimised? | **Improved, not solved.** The cross-cultural battery — 40 items — was withdrawn in November on finding it could not affect any ranking. Of the remaining 76 items, roughly 22 feed scales the engine never reads |
| Is the retention limited? | **No.** Undefined. See §3 |
| Is there a less intrusive alternative? | Declared interests alone would be less intrusive and less informative. The honest position is that the instrument's added value is **modest and measured**: interest congruence correlates with academic satisfaction at roughly r = .10–.21 in the meta-analytic literature |

### Risks to the data subject

| Risk | Likelihood | Severity | Mitigation |
|---|---|---|---|
| A minor receives a labelled judgement about their personality and believes it | Was **high**; now reduced | High | A rating classifying students as an adaptation risk, shown with raw scores to the student and their parent, was found in production and **removed**. Interpretation is moving to within-person ranking |
| Scores are interpreted as valid when no norms exist | High | Medium | The absence of norms is published in `docs/psychometric-findings-log.md`; absolute scores are being removed from user-facing text |
| A recommendation narrows a young person's options | Medium | Medium | Advisory only; the full catalogue remains browsable; obstacles are shown alongside every recommendation rather than only the score |
| Parent sees results the student considers private | Low | Medium | The parent summary contains the shortlist and costs, never item-level responses, and **the student can open and read it themselves** from their own report page before it is sent. Nothing reaches the parent that the student has not been able to see first |
| Breach exposing minors' psychometric data | Low | **Very high** | Encryption in transit and at rest via the provider; OTP bcrypt-hashed; no special-category data. No formal breach procedure exists ⚠️ |

### Conclusion

The processing is **permissible with the mitigations in place**, with one
condition outstanding rather than satisfied: **retention must be defined.**

Transparency toward the student is already better than the usual arrangement.
The parent summary is not a document produced behind the student's back: it
is reachable from the student's own report page, so a seventeen-year-old can
read exactly what their parent will read before it is sent. For a product
whose users cannot fully consent for themselves, that ordering matters more
than any clause in a notice.

The withdrawal of the risk rating removed the single highest-severity risk,
and it was removed because the method was examined, not because anyone
complained.

---

## 6. Data subject rights

| Right | Art. | Supported today | Gap |
|---|---|---|---|
| Information | 13–14 | Partly — the product explains its reasoning in detail; a formal privacy notice is **not published** ⚠️ | Privacy notice required before the pilot |
| Access | 15 | Technically possible; the profile page shows stored data | No export function |
| Rectification | 16 | **Yes** — the profile is editable at any time | — |
| Erasure | 17 | On request, manually | No self-service deletion |
| Restriction | 18 | On request, manually | — |
| Portability | 20 | Not supported | A JSON export of profile and results would satisfy this |
| Objection | 21 | Applies to activity 4 (legitimate interest) | Not surfaced to users |
| Automated decision-making | 22 | **Not engaged** — see below | — |

### Art. 22 reasoning

Art. 22 covers decisions based solely on automated processing that produce
legal effects or similarly significantly affect the data subject. Unioptt
produces a ranked list. It grants nothing, refuses nothing, and is binding on
nobody; the family decides and applies independently. No legal or similarly
significant effect arises from the system itself.

The safeguard that makes this more than a formality is that every
recommendation carries its reasoning and its sources, so a family can see why
a programme appears and check it against the university's own page. That is
closer to Art. 22(3)'s spirit than most systems that do engage it.

---

## 7. What must be done before the pilot

Ordered by what blocks what.

1. **Publish a privacy notice.** Nothing else here is lawful without it. It must name the controller, state that data is processed in the United States while the API remains in Oregon, and list the processors.
2. **Define and implement retention periods.** §3 proposes a set.
3. **Execute DPAs** with Render and Supabase. Render's is published and ready to sign.
4. **Add an analytics consent mechanism**, or stop collecting analytics until one exists.
5. **Tell the student what the parent will see**, before the report is sent.
6. **Move the API to Frankfurt** and remove the US transfer.
7. **Write a breach procedure.** One page: who is told, within what time, by whom.
8. **Form a legal entity** — see §1.

Items 1 to 3 are prerequisites for processing any real user's data. Items 4
and 5 concern people who cannot fully consent for themselves and should not
wait for a second release.

---

> **Before submitting:** rewrite in your own words, verify every ⚠️, and check
> the article references against the Regulation. The gaps recorded here are
> real; listing them is the point. A compliance document that reports full
> compliance from a pre-pilot project would not be credible.
