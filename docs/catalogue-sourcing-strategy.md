# How other platforms get their programme data — and what that means for us

**Researched:** 15 December 2026
**Why this exists:** we are hand-harvesting a German register at 3 seconds per
request and arguing about a 300-record cap. Everyone else solved this
differently. It is worth knowing how, because their solution is the thing we
refuse on purpose.

---

## 1. The four models

### A. Agency / partner model — Craydel, ApplyBoard, IDP, Adventus

The university **sends** the platform its programme data, and pays commission
on each enrolment. The platform never scrapes anything.

Craydel is the clearest example. Their own footer carries an **ICEF
Accreditation** badge linking to their ICEF agency record, and the public
coverage is consistent: students pay nothing, partner universities pay
commission on successful enrolments. They advertise **"600+ universities
across 50 destinations"** — note *universities*, not programmes. A partner
list, not a catalogue.

**Why the data problem disappears:** keeping the listing correct is the
university's job, because the university wants the applicants. Zero
acquisition cost, zero scraping, always current.

**What it costs:** the catalogue can only contain institutions that signed.
A student cannot be shown a university that didn't pay, and will not be told
that it was excluded. This is precisely the conflict of interest the product
exists to answer — and worth noting, Craydel markets itself on "outcomes data,
not commission rates" while holding ICEF agency accreditation.

### B. Aggregator — Studyportals

Builds a very large database (200,000+ courses) from universities' own
websites and from data universities report, then monetises through advertising
and enrolment-based partnerships.

Their own FAQ is unusually honest about the limitation: information may lag
when universities have not informed their data team of changes, and the data
should be treated as **indicative** and verified against additional sources.

**That sentence is our whole product thesis, written by a competitor.** At that
scale, nobody can verify each fact — so they publish breadth and disclaim
accuracy. We are choosing the opposite trade.

### C. Official national registers — the one we should be using

Several countries publish an authoritative register, maintained by the
institutions themselves, available under a licence agreement.

| Country | Register | Access |
|---|---|---|
| **Netherlands** | Studiekeuzedatabase (Studiekeuze123, an initiative of the Ministry of OCW; programme list from DUO's RIO register of all NVAO-accredited programmes) | **REST API (OData)** at `api.studiekeuzedatabase.nl`, or a full download. **Free after signing an agreement.** Updated nine times a year; some fields daily |
| **Germany** | Hochschulkompass (HRK) — the register our 300 records come from | **Cooperation-partner data interface.** Partners receive regularly updated data and may publish it on their own site **free of charge** |

The HRK partner conditions matter, and two of them bite:

1. Data may be used **only for the purpose set in the cooperation agreement**.
2. Data must be taken over **unchanged**; alterations need HRK's prior consent.

Point 2 is a real constraint for us: we derive `primary_riasec` from the
subject text. That is a *new field computed from* their data, not an
alteration of it — but it is exactly the kind of thing to put in writing in
the application rather than discover later.

### D. Manual curation — our own 94 records, and most small players

Accurate at the moment of entry, expensive, and it decays silently. Ours have
no provenance fields at all, which is how we ended up with the two-standards
problem in the ranking.

---

## 2. The structural point

**Everybody else has solved data acquisition by accepting the thing we refuse.**

The commission model doesn't just fund the platform — it *is* the data
pipeline. Universities maintain your catalogue, for free, because they are
paying you to send them students. Refuse commission and you lose your data
supply chain at the same moment.

So a commission-free platform has exactly three ways to pay for data:

1. **Licensed registers** — slow to set up, free to run, authoritative, and
   limited to countries that publish one.
2. **Automated verification** — our research agent: read the university's own
   page, quote it, check it. €0.10–0.30 per programme.
3. **Human labour** — doesn't scale, which is what the €10 review line in the
   business case already admits.

We are using (2) and (3), and have not yet applied for (1). That is the gap.

---

## 3. What we should actually do

### Immediate — the Netherlands, and it is the obvious win

We have **9 Dutch records**. The Netherlands is half our pilot scope.
Studiekeuze123 offers a licensed REST API covering **every accredited Dutch
programme**, free after an agreement.

This is better than anything we can scrape: authoritative, complete,
maintained, with a legitimate licence and a documented update cadence. Apply
for access. Even if the agreement takes weeks, it costs nothing to start.

### Near-term — Germany, and it settles the cap argument

Our own rule says the 300-record cap does not rise **"without a permission
reply"**. Becoming an HRK **Kooperationspartner** *is* that permission reply,
and the route already exists.

That converts our weakest compliance position — extraction of a substantial
part of a protected database — into a signed agreement with named terms. It is
also a far better answer in a viva than "we capped it at 300 and hoped".

### Keep — the agent, as the differentiator

Neither register tells you whether the fact on the page is still true today.
Registers give **breadth with authority**; the agent gives **depth with
evidence**. Register for coverage, agent for verification, and the labels
(`Inferred` → `Verified`) make the difference visible to the student.

That combination is not what Craydel or Studyportals offer, and it is the
honest version of "we show you everything".

---

## 4. What this changes in how we talk about the product

**Do not say** our catalogue is bigger or better than theirs. Craydel lists
600+ universities; Studyportals has 200,000+ courses. We have 394 programmes.
On breadth we lose, permanently.

**Do say** that the difference is what a listing *means*. Theirs is an
inventory of who pays or an index of what exists. Ours carries, per field, a
value, a status, the sentence it came from and the date it was checked — and
where that doesn't exist yet, it says `Inferred` rather than pretending.

Studyportals tells its own users the data is indicative and should be
independently verified. **We are building the independent verification.**

---

## Sources

- Craydel: [ICEF agency record](https://www.icef.com/agency/0016M00002Z5t1zQAB) · [company listing](https://startuplistafrica.elidayjuma.com/listing/craydel/) · [market coverage](https://techlabari.com/craydel-bets-on-ghana-as-africas-study-abroad-market-heats-up/)
- Studyportals: [FAQ for institutions](https://studyportals.com/for-institutions/data-and-insights/frequently-asked-questions/) · [OECD.AI profile](https://oecd.ai/en/studyportals)
- Netherlands: [Studiekeuzedatabase](https://www.studiekeuze123.nl/studiekeuzedatabase) · [REST API handbook (PDF)](https://studiekeuze123nl.cdn.prismic.io/studiekeuze123nl/4e1dcafd-abf1-4f9a-9096-d8ec84a0db0f_Handleiding+Studiekeuzedatabase+REST-API.pdf) · [sources page](https://www.studiekeuze123.nl/bronnen)
- Germany: [Hochschulkompass — about](https://www.hochschulkompass.de/en/ueber-uns.html) · [cooperation partners](https://www.hochschulkompass.de/ueber-uns/kooperationspartner.html) · [partner search interface terms](https://www.hochschulkompass.de/ueber-uns/kooperationspartner/bundesweit/eigene-suchmaske.html)
