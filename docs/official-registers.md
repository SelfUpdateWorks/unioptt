# Official programme registers — API and bulk-download options

**Researched:** 15 December 2026
**Purpose:** replace scraping with licensed or open sources, country by country.

Ordered by value to us: how much of our catalogue the country represents, and
how easy the data is to get. Catalogue today: Germany 321 · UK 14 · USA 12 ·
Canada 11 · Netherlands 9 · Italy 8 · France 4 · Australia 4 · Ireland 4 ·
Hong Kong 2 · Singapore 2 · Denmark 1 · Japan 1 · Türkiye 1.

---

## Verified — confirmed this week

### 🇬🇧 United Kingdom — fully open, no agreement needed. **Start here.**

**Discover Uni dataset** (formerly Unistats), published by HESA, jointly owned
by the Office for Students, Medr (Wales), the Scottish Funding Council and the
Department for the Economy NI.

| | |
|---|---|
| Access | Direct download from HESA, no application |
| Licence | **Free to copy, use, share and adapt for any purpose** |
| Updates | Weekly, Wednesday mornings |
| Documentation | Coding manual, XSD schema, file-structure description per year |
| Contents | Course-level data drawn from the HESA Student record, Graduate Outcomes Survey, NSS, OfS and UCAS |
| Caveat | Suppression thresholds — an item needs ≥10 students to be published; NSS and Graduate Outcomes need ≥50% response |

**Why this is the best single opportunity:** it is the only source found with
no agreement, no key and an explicit "adapt for any purpose" licence — and it
carries **outcome** data (graduate earnings via LEO, satisfaction via NSS)
that nobody else publishes. That is a real quality signal, sourced, which is
exactly the `quality_score` gap in our German records.

→ https://www.hesa.ac.uk/data-and-analysis/discover-uni-dataset

### 🇳🇱 Netherlands — APPROVED 17 December 2026 ✅

**Studiekeuzedatabase**, run by Studiekeuze123 (an initiative of the Ministry
of OCW). Programme list comes from DUO's RIO register — every NVAO-accredited
programme in Dutch higher education.

| | |
|---|---|
| Access | REST API (OData) at `api.studiekeuzedatabase.nl`, **or full database download** |
| Licence | **Free of charge after signing an agreement** |
| Updates | Database nine times a year; some fields daily |
| Documentation | REST-API handbook (PDF), tables: Instellingen, Vestiging, Opleiding, Opleidingsvorm |

We have **9 Dutch records** and the Netherlands is half the pilot.

**Application record**

| | |
|---|---|
| Submitted | **15 December 2026**, via the LCSK contact form |
| Subject | Studiekeuzedatabase → Aanvraag toegang Studiekeuzedatabase |
| Applied as | Studie(keuze) Adviseur, not employed by an education institution |
| Requested | Accredited **bachelor** programmes (hbo + wo), voltijd, NL. Entry requirements, language of instruction, non-EEA tuition, accreditation, numerus fixus, deadlines, and student/labour-market figures where published |
| Method asked for | REST API, synced after each of the seven annual releases; full download acceptable for the initial load |
| Expected reply | within 5 working days |
| **Approved** | **17 December 2026** — "Uw aanvraag voor toegang tot de Studiekeuzedatabase is goedgekeurd" |
| Next | a personal registration link by e-mail within **5 working days** (so by ~24 December), used to set a password; then the portal at portal.skdb.nl |
| Account validity | **one year** → renew by **December 2027** |
| Conditions | leveringsvoorwaarden v. 25.1 plus the *richtlijnen voor publicatie* (attribution guidelines), both accepted in the application |
| Contact | info@lcsk.nl · 030-303 9100 |

**The question asked in the application was NOT answered.** The approval is the
standard template; it does not mention derived fields. We asked whether
computing `primary_riasec` and `discipline_broad` from programme descriptions
— source values stored and displayed unchanged, derived fields labelled as
ours — requires anything further from LCSK. Approval of *access* is not an
answer about *derivation*.

Ask again, in a short reply to info@lcsk.nl, before any derived field is
computed from LCSK data. The HRK experience is exactly why: their partner terms
require data be taken over unchanged, with alterations needing prior consent,
and that only came to light after the fact. One unanswered e-mail now is
cheaper than discovering the condition after 2,000 Dutch records are in the
catalogue with a RIASEC code attached.

Importing and displaying their fields as-is is not blocked by this — that is
plainly within the terms. Only the derived columns wait.

**Note:** the page moved. Studiekeuze123 now redirects to **LCSK.nl**
(Landelijk Centrum Studiekeuze), which runs both the database and
Studiekeuze123. Around 100 organisations already take this data, and the list
of them is public.

→ https://lcsk.nl/studiekeuzedatabase/zelf-aan-de-slag/ · portal: https://portal.skdb.nl/

### 🇫🇷 France — open licence, no agreement, imported 18 December 2026 ✅

**Cartographie des formations Parcoursup**, published by the Ministère de
l'Enseignement supérieur, de la Recherche et de l'Espace on data.gouv.fr.

| | |
|---|---|
| Access | Direct CSV download (89 MB), also JSON, GeoJSON, Shapefile and a 5 MB parquet |
| Licence | **Licence Ouverte v2.0 (Etalab)** — commercial reuse permitted, attribution required. No agreement, no key |
| Updates | **Daily**; sessions 2020–2026, the current session completed through 15 January |
| Rows | 25,793 for session 2026; **6,732** degree-level after excluding BTS and CPGE |
| Carries | institution + UAI code, formation name, mention/spécialité, région/département/commune, GPS, Parcoursup course page link, institution website |
| Does NOT carry | tuition · language of instruction · entry requirements · outcomes |

→ https://www.data.gouv.fr/datasets/cartographie-des-formations-parcoursup

**Who it serves.** Four entries in `high_schools_turkey.json` award a French
baccalauréat: Lycée Français Pierre Loti, Lycée Français Charles de Gaulle,
Lycée Galatasaray, and the Notre Dame de Sion / Saint Benoît / Saint Joseph
group. A French bac holder applies through Parcoursup wherever they live, so
the whole French catalogue is directly open to them, and they hold the
language. For everyone else the language gate closes these records, which is
correct — they are taught in French.

**The fee cannot be stated, and that is a finding rather than a gap.** The
*droits différenciés* apply to non-EU students, and holding a French bac does
not by itself exempt anyone — the ministry's own FAQ says so. Exemption is a
case-by-case dérogation and **décret n° 2026-385 of 19 May 2026** capped what
universities may grant. In practice most non-EU students receive one (100,400
of 111,400 at the 2024 intake), but "most" is not a number to put against a
programme. Every record carries `tuition_unknown`, a note naming the décret,
and the Parcoursup page to check.

Sources: [Campus France](https://www.campusfrance.org/fr/droits-differencies) ·
[MESR FAQ](https://www.enseignementsup-recherche.gouv.fr/fr/faq-droits-d-inscription-differencies-pour-les-etudiants-extra-communautaires-103043) ·
[Université de Caen on décret 2026-385](https://www.unicaen.fr/formation/candidater-sinscrire/informations-pratiques/droits-dinscription-differencies-et-exonerations/)

### 🇺🇸 United States — open API and bulk download, free key

**College Scorecard**, US Department of Education.

| | |
|---|---|
| Access | GET API at `api.data.gov/v1/schools` (free key), **plus bulk zips** |
| Downloads | All data ~470 MB · institution-level 23 MB · **by field of study 17 MB** |
| Programme granularity | Keyed on institution + **4-digit CIP code** + credential level |
| Extras | Graduate earnings per field of study |
| Last updated | 10 June 2026 |

The field-of-study file is the interesting one: it gives a standard subject
taxonomy (CIP) **and** earnings by programme. CIP is also a candidate backbone
for our `discipline_broad` problem — an international standard beats a list I
invented.

→ https://collegescorecard.ed.gov/data/

### 🇩🇪 Germany — partner agreement, free to publish

**Hochschulkompass**, run by the HRK. This is where our 300 scraped records
come from.

| | |
|---|---|
| Access | **Cooperation-partner data interface** — regularly updated data |
| Licence | Free to publish on the partner's own site |
| Conditions | Use **only for the purpose named in the agreement**; data must be taken over **unchanged**, alterations need HRK's prior consent |
| Maintained by | The universities themselves, authorised by them |

Becoming a *Kooperationspartner* is the "permission reply" our own 300-record
cap rule requires. The unchanged-data condition needs declaring up front: we
derive `primary_riasec` from subject text, which is a new field computed from
their data rather than an alteration of it — say so in the application.

→ https://www.hochschulkompass.de/ueber-uns/kooperationspartner.html

### 🇫🇮 Finland — public API, licence unconfirmed

**Opintopolku / Studyinfo**, Finnish National Agency for Education;
institutions maintain their own entries.

A public `konfo-backend` API exists and is used by third-party projects — one
documents ~75 requests per run with a **3-second pause**, the same courtesy
rate DAAD asks for. **I could not find an explicit licence or official API
documentation.** Treat as promising, not cleared: check with OPH before use.

→ https://opintopolku.fi

---

## Not yet checked

Plausible but **unverified** — do not plan around these until confirmed:

**Sweden** (UHR / antagning.se) · **Norway** (DBH / Samordna opptak) ·
**Denmark** (UddannelsesGuiden) · **Ireland** (CAO / HEA) ·
**Italy** (Universitaly, MIUR) · **France** (Parcoursup open data on
data.gouv.fr) · **Austria** (studienwahl.at) · **Poland** (POL-on) ·
**Flanders** (Hogeronderwijsregister) · **Australia** (CourseSeeker) ·
**Canada** (provincial, no national register found) · **Spain**, **Portugal**

A single search covering several at once returned nothing useful — each needs
its own targeted search by service name. Ask me per country when one becomes
relevant.

**Note on Canada:** education is provincial, so there is likely no single
national register. Our 11 Canadian records are also the ones affected by the
unsourced Meslek Lisesi gate (F24) — worth resolving together.

---

## What to do with this

**1. UK first.** No agreement, no waiting, open licence, and it brings an
outcome-based quality signal. One afternoon of work could multiply our 14 UK
records and give us the first properly sourced `quality_score` in the
catalogue.

**2. ~~Netherlands application.~~ APPROVED 17 December 2026.**
Registration link due by ~24 December. Two things to do when it arrives: set
the password (Elif, not Claude), and reply to info@lcsk.nl repeating the
unanswered question about derived fields.

**3. Germany partner application.** Converts our weakest compliance position
into a signed agreement, and settles the 300-record cap honestly.

**4. Consider CIP as the subject taxonomy.** Before we hand-tag 394 records
with my invented `discipline_broad` list, look at whether CIP (US) or ISCED-F
(international) can do the job. A standard taxonomy means other datasets join
to ours without a mapping table, and it is defensible to an examiner in a way
that "twelve categories Claude suggested" is not.

**5. The pattern worth noticing.** Every source here is maintained by the
institutions themselves and published by a public body. That is the same
provenance logic as our verification agent — go to the party who actually
knows, and record where it came from. Registers give breadth with authority;
the agent gives depth with evidence. Neither replaces the other.
