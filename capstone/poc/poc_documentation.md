# Proof of Concept — Programme Research Agent

**Round 2 · Capstone, Ironhack AI Consulting**
**Author:** Elif Yurdakul · **Date:** 3 December 2026

---

## 1. What this POC demonstrates

The product's claim is that every statement it makes carries a source. For the
94 programmes it started with, that claim was false: the catalogue held
tuition fees, language requirements and admission rules with **no source and
no date on any field**.

This POC answers the question that gap raises: *can the facts about a
university programme be collected automatically, at source, with the evidence
attached — and without the model inventing anything?*

It is a working agent, not a mock-up. It reads the university's own pages and
returns a report in which every fact carries the sentence it came from and a
status of Verified, Inferred, Needs Review or Unknown.

The architectural principle it establishes governs the rest of the system:

> **The model proposes. The code decides.**
> The LLM extracts and quotes. Python decides whether a fact is complete and
> whether its evidence holds. The model is never asked to judge its own work.

---

## 2. Tools

| Layer | Tool | Role |
|---|---|---|
| Orchestration | **LangGraph** | Ten-node state graph with a retry loop |
| Search | **Tavily** | Finds the official page for a programme on the university's own domain |
| Page reading | **Jina Reader** | Turns a university page into clean text |
| Extraction | **OpenAI gpt-4o-mini**, structured output | Pulls facts from one page into a fixed schema, each with a verbatim quote |
| Reference retrieval | **Pinecone** | Retrieval over 15 reference pages on recognition and visa rules |
| Automation | **n8n** | Form trigger → agent → Telegram → Airtable, with a failure branch |
| Interface | **FastAPI** | `/health`, `/programmes`, `/research` — so n8n or anything else can start a run |

---

## 3. How it works

```
START
  └─ load_input              the programme and the student profile
  └─ find_official_page      Tavily, restricted to the university's own domain
  └─ read_pages              Jina Reader; menus stripped before the model sees the text
  └─ extract_facts           gpt-4o-mini → fixed schema, every fact quoted
  └─ check_facts             PYTHON decides: is each fact present and evidenced?
        │
        ├─ missing, attempts < MAX ──► back to find_official_page      ← the loop
        └─ otherwise
  └─ mark_unknown            what was not found is recorded as Unknown, not guessed
  └─ country_rules           recognition and visa rules for this country
  └─ cost_in_try             total cost converted to Turkish lira
  └─ readiness               what this student still has to do
  └─ write_report            Markdown and JSON
END
```

**The loop is the part worth looking at.** When `check_facts` finds a required
fact missing, the agent goes back and searches again, up to a limit. When it
still cannot find it, `mark_unknown` records the gap rather than letting the
model fill it. Most of the engineering is in that branch.

### Two things that keep the model honest

**One page at a time.** The extractor sees a single page and is told, in the
system prompt:

> *Use ONLY the text of this page. Never use your own knowledge. Never guess.
> If the page says nothing about a fact, set found=false… Every quote must be
> copied word for word from the page: no paraphrasing, no fixing typos.*

**Requirements come as sets, not single answers.** The schema asks for *every*
accepted test, alternative route, exemption and condition, as separate items —
because a student rejected on a technicality was usually looking at a list
where only the first option was shown. The agent does not choose for the
student.

### Menu stripping — a fix that came from a failure

TUM's pages begin with roughly 80,000 characters of navigation. The real
content fell outside the model's reading window and the first runs returned
almost nothing. `strip_menus()` removes lines that are only links before the
page reaches the model. The agent was not made cleverer; the input was made
readable.

---

## 4. The AI capability being shown

Not "an LLM answers a question." Three capabilities, each demonstrable in the
output:

1. **Grounded extraction.** Every fact carries the sentence it came from. A reader can check the quote against the live page.
2. **Verified ignorance.** The agent distinguishes *not true* from *not found*. Unknown is a first-class result, and a Needs Review state exists for evidence that is present but weak.
3. **Programmatic verification of model output.** `check_facts` runs in Python. The model does not grade itself.

### Evidence from the two sample runs

| Report | Result |
|---|---|
| **Groningen, BSc Artificial Intelligence** | A Lise Diploması alone is not enough: **four AP courses** are required — found by following an official link to the Turkey-specific page. Budget gap ≈ €23,000/year. IELTS 6.5 needed **in every section**, not overall |
| **TUM, BSc Informatics** | German-taught, needs about C1; the test student has B1. TUM charges non-EU tuition, so "German universities are free" does not hold here. **The diploma rule for Türkiye was not found on TUM's pages and is recorded as Needs Review** |

**TUM is the more informative run.** No code was written for either
university. TUM's site is built differently, and the checks caught two things
the model got wrong: an invented quote, and a fee *payment* deadline offered
as an application deadline. Both were flagged as weak evidence rather than
passed through. **An agent that reports what it could not establish is worth
more than one that always answers.**

For each report, two Verified facts were checked by hand against the official
page.

---

## 5. The n8n workflow

Six nodes: **Request a report** (form) → **Run research agent** (HTTP to the
FastAPI endpoint) → **Report OK?** (branch) → **Send report summary**
(Telegram) + **Log run** (Airtable) → **Alert: agent failed** (Telegram).

The failure branch is deliberate. When the agent is unreachable, n8n sends a
Telegram alert instead of silently producing nothing — which is how the
operator learns that the tunnel is down, and which is exactly the behaviour
two competitor platforms lacked when tested on 2 December 2026.

**Artefacts:** [`unioptt_flow.json`](unioptt_flow.json) ·
[`screenshots/`](screenshots/) — the workflow, a successful run, the Telegram
summary and the Airtable log.

---

## 6. Limits against production

Stated plainly, because the gap between this and production is the real
content of a POC.

| Limit | Why it matters | Production answer |
|---|---|---|
| **1–3 minutes per programme** | Too slow to run while a student waits | Runs in the background building the catalogue, never in the request path |
| **€0.10–0.30 per programme** | Fine per programme, ruinous per student | The cost is incurred once per programme, not once per enquiry |
| **It cannot discover programmes** | It researches a programme it is given; it does not find out which exist | Discovery comes from a national register — DAAD/HRK for Germany, Studiekeuze123 for the Netherlands |
| **Needs a tunnel to run** | The agent runs on a laptop behind ngrok, so the n8n flow fails when the laptop sleeps | Deploy the agent as a service beside the API |
| **Non-deterministic** | The same page can yield slightly different extractions | Why it builds the catalogue rather than ranking results. The matching engine is deterministic and must stay so |
| **Verified still means "the model quoted it"** | A quote proves the page said it, not that the page is right or current | Human verification for recognition rules; `last_verified` on every record |

### What the POC changed in the product

The catalogue now carries `data_source`, `source_url`, `last_verified` and
`verification_status` on every field — the schema the agent will write into.
Three hundred programmes harvested from DAAD on 3 December are marked
**Inferred**: listed by a national register, not yet checked at the
university. Promoting them to Verified is precisely this agent's job, and the
field is already waiting for it.

---

## 7. How to reproduce

```bash
cd Project-3---Unioptt
pip install -r requirements.txt
cp .env.example .env            # add your own OpenAI, Tavily, Jina, Pinecone keys
python -m src.build_corpus      # fetch the 15 reference pages (once)
python -m src.rag build         # chunk, embed, upload to Pinecone (once)

python run.py groningen         # writes reports/university-of-groningen_*.md and .json
python run.py tum --print       # TUM, printed to the terminal
```

Self-tests, no API calls: `python -m src.verify` · `python -m src.readiness`

**With n8n:**

```bash
uvicorn api:app --port 8000                     # terminal 1
ngrok http --url=<your-domain> 8000             # terminal 2
```

Import [`unioptt_flow.json`](unioptt_flow.json), point the HTTP node at
`<tunnel>/research`, connect Telegram and Airtable credentials, and execute.
The summary arrives on Telegram after about two minutes; a row is logged in
Airtable. If the agent is unreachable, the alert branch fires instead.

Keys live only in `.env`, which is git-ignored. `.env.example` is committed
with empty values.

---

> **Before submitting:** rewrite in your own words. The failure modes in §6 are
> the most valuable part of this document — a POC that reports only what worked
> teaches the reader nothing.

> **On reproducing this.** Of the four services the agent uses, three —
> Tavily, Jina Reader and Pinecone — run on my own accounts and are
> unaffected. The **OpenAI** key was provided by the bootcamp and expired on
> 6 December 2026, and it is the one every model call depends on: extraction,
> the two RAG answers, and the embeddings that query the reference library. So
> search, page fetching, the four verification checks and report writing all
> still run; the extraction step does not. Supplying any OpenAI key in `.env`
> restores the agent — at the €0.10–0.30 per programme measured in §6.
>
> The evidence here does not depend on re-running it. Both reports, their JSON
> and the n8n screenshots are committed, and every fact carries the page and
> the sentence it came from — so each claim can be checked against the live
> university page without running anything at all.
