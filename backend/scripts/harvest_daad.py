"""
harvest_daad.py — collect a programme list from the DAAD / HRK Higher Education Compass.

WHAT THIS IS FOR
The matching engine needs a catalogue. Ours holds 94 programmes with no source
and no date on any field. This script fetches a *list* of German bachelor
programmes — university, programme name, location, deadlines, and the DAAD
detail URL — so the agent can then verify the facts that matter against each
university's own pages.

    python scripts/harvest_daad.py --limit 150
    python scripts/harvest_daad.py --limit 150 --details      # also fetch detail pages

Output: backend/app/data/daad_harvest.csv

LICENSING — READ BEFORE RAISING THE LIMIT
The data belong to the German Rectors' Conference (HRK) and are published by
the DAAD. The DAAD imprint asserts copyright over the site's contents, and in
Germany a database of this kind additionally attracts the sui generis database
right (UrhG §87a–87e), which restricts extraction of a *substantial part* even
where the individual facts are not themselves protected.

This script therefore defaults to a small sample and will not run unbounded.
A limited, attributed, unpublished sample for an educational project is a
different matter from building a commercial catalogue; the second needs either
permission from HRK/DAAD or independent collection from each university.
That decision is recorded in capstone/roi_risk_assessment.md as a regulatory
risk with a mitigation, and it is not settled by this script.

Every row carries its source and the date it was fetched. Any product surface
showing this data must display: "Kaynak: HRK Hochschulkompass / DAAD".
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Need requests and beautifulsoup4:  pip install requests beautifulsoup4")

BASE = "https://www.daad.de/en/studying-in-germany/universities/all-degree-programmes/"
PARAMS = {"hec-degreeType": "24", "hec-studyType": "v", "hec-limit": "100"}
#          Bachelor            full time             overwritten by --per-page

SOURCE_NAME = "HRK Hochschulkompass via DAAD"
OUT = Path(__file__).resolve().parent.parent / "app/data/daad_harvest.csv"
RAW = Path(__file__).resolve().parent.parent / "app/data/_daad_raw"

# The delay between requests. Do not lower it: this is someone else's server,
# and a harvester that hammers it is both rude and likely to be blocked.
#
# 3.0 s is DAAD's own stated crawl rate. Note what that does and does not mean:
# it governs how FAST the site may be read, not HOW MUCH of the database may be
# extracted. Those are separate questions, and the second one is the licensing
# note at the top of this file. Obeying the crawl delay is necessary, not
# sufficient.
MIN_DELAY_S = 3.0
DELAY_S = MIN_DELAY_S

HEADERS = {
    "User-Agent": "Unioptt-research/0.1 (student capstone project; contact via github.com/SelfUpdateWorks/unioptt)",
    "Accept-Language": "en",
}

DETAIL_RE = re.compile(r"/detail/(?P<slug>[^/]+?)-(?P<hec>g\d+)/?$")


def fetch(url: str, params: dict | None = None) -> str:
    r = requests.get(url, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.text


def parse_listing(html: str) -> list[dict]:
    """Pull one record per detail link.

    Parsing anchors rather than div classes: the markup around a card changes
    with any redesign, but the detail URL carries a stable `hec-id` and the
    link's accessible text reads "More about {University} - {Programme}".
    """
    soup = BeautifulSoup(html, "html.parser")
    seen: dict[str, dict] = {}

    for a in soup.find_all("a", href=True):
        href = a["href"].split("?")[0].split("#")[0]
        m = DETAIL_RE.search(href)
        if not m:
            continue

        text = " ".join(a.get_text(" ", strip=True).split())

        # Each card links to the same detail page twice: once from a "Please
        # enquire" link pointing at the deadlines section, once from the
        # "More about {University} - {Programme}" link. Only the second
        # carries the names, so the first is skipped rather than stored.
        if not re.match(r"^(More)+\b", text, flags=re.I):
            continue

        # The accessible text arrives as "MoreMore about X - Y": a visible
        # "More" label followed by the screen-reader label. Strip every
        # leading "More"/"about" rather than just the first.
        text = re.sub(r"^(?:More\s*)+(?:about\s*)?", "", text, flags=re.I).strip()

        # The university/programme split is deferred to split_names() below.
        # Neither the first nor the last " - " works: in "Pforzheim University
        # of Applied Sciences - Design, Technology, Economics and Law -
        # Accessories Design" the first hyphen belongs to the institution,
        # while in "Baden-Wuerttemberg Cooperative State University -
        # Accounting, Tax, Commercial Law - Auditing" it belongs to the
        # programme. The string alone cannot tell them apart.
        hec = m.group("hec")
        base = "https://www.daad.de" + href if href.startswith("/") else href
        seen[hec] = {
            "hec_id": hec,
            "combined": text,
            # The detail page 404s without hec-id: the slug alone is not enough
            # to identify the record. Stripping the query string is what made
            # all 150 detail fetches fail on the first run.
            "detail_url": f"{base}?hec-id={hec}",
        }
    return list(seen.values())


def split_names(records: list[dict]) -> None:
    """Separate university from programme using how often each prefix recurs.

    A real institution name appears across many records; a string that is
    actually the first half of a programme title appears once or twice. So
    every possible split point is scored by how many records share that left
    side, and the most common wins. Ties go to the longest prefix, which keeps
    institutions whose name genuinely contains " - " intact.

    This is why the harvest should not be run at --limit 20: with too few
    records there is no repetition to count, and the guess degrades.
    Modifies records in place.
    """
    from collections import Counter

    prefixes: Counter[str] = Counter()
    for rec in records:
        parts = rec["combined"].split(" - ")
        for i in range(1, len(parts)):
            prefixes[" - ".join(parts[:i])] += 1

    for rec in records:
        text = rec["combined"]
        parts = text.split(" - ")
        best, best_score = None, 0
        for i in range(1, len(parts)):
            cand = " - ".join(parts[:i])
            score = prefixes[cand]
            # Longer prefix wins a tie: prefer the fuller institution name.
            if score > best_score or (score == best_score and best and len(cand) > len(best)):
                best, best_score = cand, score

        if best and best_score >= 2:
            rec["university"] = best
            rec["programme"] = text[len(best) + 3:].strip()
        elif len(parts) > 1:
            # Seen only once — fall back to the first hyphen and flag it.
            rec["university"] = parts[0]
            rec["programme"] = " - ".join(parts[1:])
            rec["split_uncertain"] = "yes"
        else:
            rec["university"] = text
            rec["programme"] = ""
            rec["split_uncertain"] = "yes"


# "Study "3D Printing" (Bachelor) in Germany - Mittweida University of Applied Sciences - DAAD"
TITLE_RE = re.compile(r'^Study\s+"(?P<prog>.+?)"\s*\((?P<deg>[^)]+)\)\s+in\s+Germany\s*-\s*(?P<uni>.+?)\s*-\s*DAAD\s*$')

NON_EU_HEADING = "countries that are not members of the European Union"


def parse_detail(html: str) -> dict:
    """Read the fields that decide whether a Turkish student can use this
    programme at all: language of instruction, the Non-EU application window,
    the fee, and the subject area the RIASEC code is derived from.

    The university and programme names come from the page <title>, which
    states them separately:

        Study "3D Printing" (Bachelor) in Germany - Mittweida … - DAAD

    That removes the guesswork in split_names(). The listing page concatenates
    the two names with a hyphen that may belong to either, and no rule over
    that string is reliable; the title simply does not have the problem.
    """
    soup = BeautifulSoup(html, "html.parser")
    out: dict[str, str] = {}

    title = soup.title.get_text(strip=True) if soup.title else ""
    m = TITLE_RE.match(" ".join(title.split()))
    if m:
        out["programme"] = m.group("prog").strip()
        out["university"] = m.group("uni").strip()
        out["degree_full"] = m.group("deg").strip()
        out["split_uncertain"] = ""          # resolved from the title, not guessed

    # Each field sits under its own heading, so read the text that follows the
    # heading rather than pattern-matching the whole page as one string.
    def under(heading: str) -> str:
        for tag in soup.find_all(["h2", "h3", "h4"]):
            if tag.get_text(strip=True).lower() == heading.lower():
                parts = []
                for sib in tag.next_siblings:
                    name = getattr(sib, "name", None)
                    if name in ("h2", "h3", "h4"):
                        break
                    txt = sib.get_text(" ", strip=True) if name else str(sib).strip()
                    if txt:
                        parts.append(txt)
                return " ".join(" ".join(parts).split())[:300]
        return ""

    # Location drives the cost-of-living lookup and the whole of Stage 4.
    # Without it every German programme falls back to a default monthly cost
    # and the city match goes neutral — which is most of what distinguishes
    # Munich from Mittweida for a family on a budget.
    # The page is a Vue/Nuxt render, so the label and its value sit in a
    # <dt>/<dd> pair separated by framework comment markers:
    #
    #   <dt><strong>Location</strong></dt><!--[--><dd><span>Mittweida</span></dd>
    #
    # Two earlier attempts failed on that. find_next() descends into the <dt>
    # and returns the label itself, so every row came back as "Location"; and
    # BeautifulSoup's Comment subclasses str, so skipping tags but keeping
    # "strings" picked up the "[" inside <!--[-->. Reading the sibling <dd> of
    # the matching <dt> avoids both.
    loc = ""
    for dt in soup.find_all("dt"):
        if "location" not in dt.get_text(strip=True).lower():
            continue
        dd = dt.find_next_sibling("dd")
        if dd:
            loc = " ".join(dd.get_text(" ", strip=True).split())[:60]
            if loc:
                break
    # DAAD lists several campuses as "Idstein, Frankfurt am Main"; the first
    # is the primary site and the one the cost table should be matched on.
    out["location"] = loc.split(",")[0].strip()
    out["location_all"] = loc

    def dt_value(label: str) -> str:
        for dt in soup.find_all("dt"):
            if label.lower() in dt.get_text(strip=True).lower():
                dd = dt.find_next_sibling("dd")
                if dd:
                    return " ".join(dd.get_text(" ", strip=True).split())[:80]
        return ""

    def clean(s: str) -> str:
        # Each field is followed by a "More information regarding …" link whose
        # text runs into the value when the section is read as a block.
        return re.split(r"\s*More information", s)[0].strip()

    out["area_of_study"] = clean(under("Area of study"))
    out["admission_mode"] = clean(under("Admission modus"))
    out["admission_semester"] = clean(under("Admission semester"))
    out["standard_period"] = dt_value("Standard period of study") or clean(under("Standard period of study"))
    out["main_language"] = under("Main language")
    out["focus"] = under("Focus")

    fees = under("Tuition fees")
    m = re.search(r"([\d.,]+)\s*EUR\s*/\s*(\w+)", fees)
    out["tuition_stated"] = f"{m.group(1)} EUR/{m.group(2)}" if m else (fees[:80] if fees else "")

    # The Non-EU window is the only deadline that applies to a Turkish student.
    for tag in soup.find_all(["h3", "h4"]):
        if NON_EU_HEADING.lower() in tag.get_text(" ", strip=True).lower():
            nxt = tag.find_next(string=re.compile(r"\d{2}\.\d{2}\.\d{4}"))
            if nxt:
                out["deadline_non_eu"] = " ".join(str(nxt).split())[:80]
            break

    return out


def domain_of(detail_html: str) -> str:
    """The university's own domain — the agent needs it to know which host to
    trust when it goes looking for the real requirements.

    Taken from the programme's own "Website" link where present, since that
    points at the faculty page rather than at a contact address elsewhere on
    the page.
    """
    soup = BeautifulSoup(detail_html, "html.parser")
    candidates: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not href.startswith("http"):
            continue
        host = urlparse(href).netloc.lower().removeprefix("www.")
        if any(skip in host for skip in ("daad.de", "hrk.de", "facebook", "instagram",
                                         "youtube", "linkedin", "threads", "bsky")):
            continue
        if "website" in a.get_text(" ", strip=True).lower():
            return host
        candidates.append(host)
    return candidates[0] if candidates else ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=150,
                    help="maximum records to keep (default 150; see the licensing note)")
    ap.add_argument("--details", action="store_true",
                    help="also fetch each detail page for language, tuition and domain")
    ap.add_argument("--keep-raw", action="store_true", help="save fetched HTML for inspection")
    ap.add_argument("--stride", type=int, default=1,
                    help="take every Nth listing page instead of the first few. "
                         "DAAD sorts alphabetically by programme name, so pages 1-2 "
                         "are entirely 'A' subjects — Accordion, Aeronautical, "
                         "Archaeology. A catalogue built from those cannot answer "
                         "'Informatik' or 'Medizin'. Spreading the sample across the "
                         "103 pages is what gives the interest matching something to "
                         "work with. Try --stride 7.")
    ap.add_argument("--start-page", type=int, default=1)
    ap.add_argument("--per-page", type=int, default=100,
                    help="records to request per listing page (default 100). Lower it "
                         "to spread the sample across more pages: DAAD groups a "
                         "university's entries together, so 100 from one page can mean "
                         "half the sample comes from one institution. --per-page 20 "
                         "--stride 4 --limit 120 reads six different pages instead of "
                         "one and a fragment.")
    ap.add_argument("--delay", type=float, default=MIN_DELAY_S,
                    help=f"seconds between requests (minimum and default "
                         f"{MIN_DELAY_S}; lower values are refused)")
    ap.add_argument("--url", default="",
                    help="a full DAAD search URL copied from the browser, with its "
                         "filters and sorting already set. Build the search by "
                         "clicking in the UI, paste the address here, and the script "
                         "walks its pages. Beats hard-coding filter ids that only "
                         "DAAD knows the meaning of. hec-p and hec-limit are "
                         "overwritten; everything else is kept.")
    args = ap.parse_args()

    global DELAY_S
    if args.delay < MIN_DELAY_S:
        sys.exit(f"Refusing: --delay below {MIN_DELAY_S}s. That is the rate DAAD asks for.")
    DELAY_S = args.delay

    base, params = BASE, dict(PARAMS)
    if args.url:
        parsed = urlparse(args.url)
        base = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        params = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        print(f"using your search: {len(params)} filter(s) from the pasted URL")

    if args.limit > 500:
        sys.exit("Refusing: a sample above 500 is not what the licensing note allows.\n"
                 "Read the note at the top of this file and settle permission first.")

    params["hec-limit"] = str(args.per_page)

    RAW.mkdir(exist_ok=True)
    records: list[dict] = []
    page = args.start_page
    pages_used = 0
    MAX_PAGE = 514                      # as reported by DAAD's own pagination

    while len(records) < args.limit and page <= MAX_PAGE:
        page_params = dict(params, **{"hec-p": str(page)})
        print(f"  listing page {page} …", flush=True)
        html = fetch(base, page_params)
        if args.keep_raw:
            (RAW / f"list_{page}.html").write_text(html, encoding="utf-8")

        batch = parse_listing(html)
        if not batch:
            print("  no records parsed — the page layout may have changed. Stopping.")
            break
        records.extend(batch)
        pages_used += 1
        page += args.stride
        time.sleep(DELAY_S)

    records = records[:args.limit]
    split_names(records)                # fallback only; the title overrides it per record
    print(f"\n{len(records)} records from {pages_used} listing page(s), stride {args.stride}")

    if args.details:
        print("fetching detail pages …")
        for i, rec in enumerate(records, 1):
            try:
                html = fetch(rec["detail_url"])
                if args.keep_raw:
                    (RAW / f"detail_{rec['hec_id']}.html").write_text(html, encoding="utf-8")
                rec.update(parse_detail(html))
                rec["domain"] = domain_of(html)
            except Exception as exc:                 # one bad page must not lose the run
                rec["fetch_error"] = str(exc)[:120]
            if i % 10 == 0:
                print(f"  {i}/{len(records)}", flush=True)
            time.sleep(DELAY_S)

    today = date.today().isoformat()
    for rec in records:
        rec["source"] = SOURCE_NAME
        rec["fetched_on"] = today
        rec["verification_status"] = "Inferred"   # listed by DAAD, not verified at the university
        rec["country"] = "DE"
        rec["degree"] = "bachelor"

    fields = ["hec_id", "university", "programme", "country", "degree", "degree_full",
              "location", "location_all",
              "domain", "main_language", "area_of_study", "focus", "tuition_stated",
              "admission_mode", "admission_semester", "standard_period",
              "deadline_non_eu", "detail_url", "source", "fetched_on",
              "verification_status", "split_uncertain", "fetch_error"]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(records)

    print(f"\nwrote {OUT}")
    print(f"status: every row is marked Inferred — DAAD lists it, nobody has yet")
    print(f"        checked it against the university's own page. That is the")
    print(f"        agent's job, and until it runs the status stays Inferred.")


if __name__ == "__main__":
    main()
