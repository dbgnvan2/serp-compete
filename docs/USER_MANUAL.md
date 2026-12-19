# Serp-Compete: Competitive SEO Intelligence User Manual

## Table of Contents
1. [Quick Start](#quick-start)
2. [Overview](#overview)
3. [Core Purpose](#core-purpose)
4. [How the System Works](#how-the-system-works)
5. [Workflow & Steps](#workflow--steps)
6. [Key Concepts](#key-concepts)
7. [Configuration](#configuration)
8. [Understanding Your Results](#understanding-your-results)
9. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Prerequisites
- Python 3.12+
- Competitor data from **Serp-Discover** (Tool 1) — a `competitor_handoff_*.json` file
- Environment variables (in `.env`):
  - `DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD` — competitor ranking/page data
  - `MOZ_TOKEN` — domain/page authority metrics
  - `OPENAI_API_KEY` — required for AI-generated Bowen reframes (uses the OpenAI `gpt-4o` model)
- **Google Search Console access** — the CLI audit verifies GSC connectivity in its
  pre-flight check and aborts if it fails (see Step 4). Provide a valid
  `auth.gsc_client_secrets` path in `shared_config.json` and authorize once via OAuth.

### Option 1: GUI (Recommended)
```bash
cd /Users/davemini2/ProjectsLocal/serp-compete
./run_gui.sh
```
The GUI launches a Streamlit app (`Serp-compete/src/orchestrator.py`). Open your
browser to `http://localhost:8501`, then in the **sidebar**:
1. Open the "🔍 New Audit" tab
2. Enter path to Serp-Discover output directory
3. Select a `competitor_handoff_*.json` file
4. Click "🔥 RUN AUDIT"
5. View report and download results

**Features:**
- Browse previous reports in sidebar
- Reports stay open (don't auto-close on download)
- Configurable reports directory
- Download both Markdown and Excel

### Option 2: Command Line
```bash
cd /Users/davemini2/ProjectsLocal/serp-compete
./run_audit.sh
```
Auto-finds latest handoff from Serp-Discover and runs audit.

---

## Overview

**Serp-Compete** (Tool 2) is a competitive intelligence platform designed to analyze how your competitors rank in search results and identify opportunities to reframe your content using Bowen Family Systems Theory.

**Client Focus:** Living Systems Counselling — a therapy practice providing Bowen-based family systems counseling.

**Core Goal:** Find keywords where competitors dominate with "Medical Model" language (symptom-focused, diagnostic) and create counter-positioning content using "Systems Approach" language (relationship-focused, process-oriented).

---

## Core Purpose

### The Problem
Many therapy websites (competitors) attract clients through medical terminology:
- "How to diagnose anxiety disorder"
- "Treatment for depression symptoms"
- "Is your child ADHD?"

These searches attract anxiety-driven, label-seeking clients who want quick diagnosis and medication lists.

### The Opportunity
The same clients are also searching for systemic/relational approaches:
- "Why am I anxious in relationships?"
- "How do I stop pursuer-distancer patterns?"
- "Understanding family emotional systems"

**Serp-Compete finds these gaps** and helps you reframe competitor content to serve clients seeking systemic understanding, not diagnostic labels.

---

## How the System Works

### Three Core Engines

#### 1. **Semantic Analysis Engine**
**What it does:** Reads competitor pages and measures their reliance on medical vs. systems language.

**How it works:**
- Scrapes the top 3 ranking pages for each competitor domain
- Extracts page structure (headers, links, metadata)
- Counts occurrences of:
  - **Tier 1 (Medical):** symptom, diagnosis, disorder, treatment, medication
  - **Tier 2 (Systems):** differentiation, triangles, emotional system, family process
  - **Tier 3 (Bowen):** emotional fusion, pursuit-distance, differentiation of self

**Why:** This scoring reveals whether competitors are medical-focused or systems-focused, helping you find gaps where medical competitors haven't addressed systemic language.

---

#### 2. **EEAT Scoring Engine**
**What it does:** Evaluates the credibility signals on competitor pages using a heuristic system.

**How it works:**
Scores four dimensions:

| Dimension | What We Measure | Why It Matters |
|-----------|-----------------|----------------|
| **Experience** | Author byline, publish date, original images, case studies | Shows real expertise and recent updates |
| **Expertise** | Author credentials (MD, LCSW, etc.), schema markup, Bowen terminology | Validates professional authority |
| **Authoritativeness** | Domain authority, external links, organizational schema | Shows how established the site is |
| **Trustworthiness** | HTTPS (0.4), contact page (0.3), privacy policy (0.3) | Indicates basic security and transparency. Weighted booleans, so the score can only be 0, 0.3, 0.4, 0.6, 0.7 or 1.0 — reported to 1 dp for that reason |

**Why:** High EEAT scores don't make competitors unbeatable—they just mean you need stronger credentials/signals in your counter-content.

**Important:** These scores are heuristics (educated guesses), not Google's proprietary EEAT model. Use them for competitive comparison, not as absolute truth.

---

#### 3. **Internal Linking Analyzer**
**What it does:** Maps how competitors link their own pages together to create authority clusters.

**How it works:**
- Identifies "hub" pages (pages that many other pages link to)
- Flags whether competitors have strong internal linking patterns
- Classifies sites as: **isolated** (no internal network), **linked** (some connections), **clustered** (strong hub pages), or **insufficient_data** (fewer than `cluster_thresholds.min_pages_for_signal` pages — default 3 — could be scraped, so no reliable signal). The `insufficient_data` result is common because only up to 3 pages per competitor are scraped.

**Why:** Well-linked internal structures help Google understand page relationships. Competitors with strong clusters make it harder to displace them. Isolated competitors are easier targets.

**Limitation:** Analysis only sees 3 scraped pages per competitor. Full site structure requires external APIs (Ahrefs/Moz).

---

## Workflow & Steps

The system executes in 5 optional steps (configurable via `shared_config.json`):

### **Step 1: Competitor Keyword Mining** (Optional)
**What:** Discover keyword gaps from competitors you've already analyzed.

**Input:** Existing competitor data from Tool 1 (Serp-Discover)

**Output:** New keywords not yet analyzed, sorted by opportunity

**When to use:** If you want to expand your target list automatically

---

### **Step 2: SERP Audit & Enrichment** (Required)
**What:** Scrape and analyze the top competitors for your target keywords.

**Detailed process:**

0. **The audit universe** (what gets looked at at all): the handoff's target URLs, each
   on its `primary_keyword_for_url`, at the rank Serp-Discover measured. DataForSEO's
   per-domain `ranked_keywords` list is fetched only as an **additional enrichment**,
   and a keyword from it is kept only when it is already in the handoff keyword set or
   carries a clinical term from `clinical.*`, and dropped outright when it contains the
   competitor's own brand token. The console prints the per-run counts ("handoff targets
   N … enrichment keywords kept N, dropped N brand-token + N off-topic"), and every
   keyword in the briefing is labelled `handoff` or `ranked_keywords`.
   Handoff rows come first, so they get the `max_audit_pages_per_domain` scrape slots.

1. **Fetching**: Downloads the top N competitor pages for each keyword
   - Uses realistic browser headers to avoid blocking
   - Handles rate-limiting (429 errors trigger circuit breaker)
   - Retries on network errors, fails hard on 400+ errors
   - **High-authority filter:** domains whose average Moz Page Authority exceeds
     **50** are skipped automatically — they're treated as too entrenched to be
     realistic reframing targets (`src/main.py`, "Expert Filter").
   - **7-day audit cache:** a URL audited within the last 7 days is reused from the
     database instead of being re-scraped (`db.was_audited_recently`), so frequent
     re-runs are cheap and gentle on competitor servers.

2. **Page Structure Extraction**:
   - Extracts all headers (H1, H2, H3) in order
   - Extracts metadata: title, meta description, author byline, publish/update dates
   - Extracts images and checks if they're stock images (Shutterstock, Getty, etc.)
   - Extracts all internal and external links
   - Detects JSON-LD schema (Article, FAQPage, LocalBusiness)
   - Extracts the first 500 words for vocabulary analysis

3. **Semantic Scoring**:
   - Analyzes the page BODY for Tier 1/2/3 term mentions — lemmatised, so "treatments"
     matches the entry "treatment"; phrase-matched, so `self-regulation` and
     `pursuer-distancer reciprocity` are reachable at all; longest-match-first, so
     "differentiation of self" counts once as Tier 3 rather than also as Tier 2; and
     with `<header>` and menu/nav elements stripped, so a template menu listing seven
     treatment services no longer scores the page (all 2026-11-15, finding C-M-19).
   - **Tier 1 is diagnostic and pathology vocabulary only.** "therapy", "patient",
     "patients", "condition" and "trauma" were removed on 2026-11-15 (owner decision
     3) and are recorded under `neutral_clinical` in `clinical_dictionary.json`. They
     were doing most of the work: 68 of 374 real competitor keywords read as Tier 1
     before and 2 after.
   - Calculates weighted score (Tier 3 weighted 2x, Tier 2 weighted 0.5x)
   - Assigns a "Systemic Label" of either **Standard** or **Surface-Level**. A page
     is labelled **Surface-Level** when it uses a lot of medical language **for its
     length** — a Tier-1 density above `penalty_thresholds.tier_1_max_density_per_1000`
     (12 per 1000 scored words), with at least `tier_1_min_hits` (3) hits under it —
     and no deep Bowen (Tier 3) terms at all; in that case its Tier 2 score is also
     penalised by 50%. Every other page is labelled **Standard**. The old rule was an
     absolute count above 10, so the same five medical words meant one thing in a
     60-word page and another in an 800-word one. `penalty_thresholds.tier_1_max`
     remains only as the fallback when the window is unknown.
     (See `src/scoring_logic.py:calculate_weighted_score`.)
   - Every score records `scoring_window_words`, the number of body words it was
     counted over, and the briefing shows `medical_per_1000` beside the raw count.

**Output:**
- Database records for each audited URL
- Scores showing medical vs. systems focus
- Metadata for EEAT and internal linking analysis

---

### **Step 3: Systematic Scoring** (Required)
**What:** Score all competitors and identify "Traffic Magnets" (high-value targets).

**Metrics calculated:**
- **Medical Score**: Raw count of medical terminology
- **Systems Score**: Weighted count of systems + Bowen terminology
- **Systemic Label**: Classification of content approach
- **Market Position**: Rank trend, authority, traffic estimate
- **Feasibility**: Can we realistically compete for this keyword?

**Output:**
- Competitor summary table (domain, top pages, avg position, systemic depth) plus a
  **Keyword provenance** line counting handoff vs. enrichment keywords
- Traffic magnets — the audited pages meeting the magnet definition, by traffic potential
- Strategic targets identified (well-ranking competitor pages on your keywords that use
  medical-model language and no systemic framing)

---

### **Step 4: GSC Analysis** (Required by the CLI audit)
**What:** Analyze your own site's Google Search Console data to find internal opportunities.

The data pull was fixed on 2026-11-15: it is **paginated** (it read a single 5000-row
page, and GSC returns rows by clicks descending, so the zero-click long tail was
missing — and `serp_overlap` read every missing query as "you are absent"), it is
**filtered to `gsc_settings.country`** so your positions come from the same market as
the DataForSEO SERP snapshot, and the window comes from `gsc_settings.date_range_days`
instead of being hard-coded at 90 (C-C-17, C-M-11, C-C-14).

Review chunk X added the matching **device filter** (`gsc_settings.device`, default
`desktop`): the DataForSEO snapshot requests `device: desktop`, so a CTR averaged over
desktop and mobile is not comparable with the ranks printed beside it. Every GSC report —
the briefing's GSC section, `gsc_strike_list.md` and `gsc_strategic_gap.md` — now prints
the window, country and device the pull actually used, says whether each one matches the
`dataforseo_snapshot` block the SERP calls read, and states the case plainly when it does
not (an unrecognised device value, for instance, pulls every device and is named as a
misconfiguration rather than printed as a choice). No report states serp-discover's
filters: that tool states its own.

> ⚠️ **Important — GSC credentials are mandatory for the command-line audit.**
> The `step_dag` block that used to mark this step `optional` was removed on
> 2026-11-15 (nothing read it). The CLI audit (`src/main.py`)
> runs a `pre_flight_check()` that **hard-fails and aborts the entire run** if
> Google Search Console connectivity cannot be verified (valid
> `auth.gsc_client_secrets` path plus a working OAuth token). Set up GSC before
> running `./run_audit.sh`. See `src/main.py:pre_flight_check`.

**What it finds:**
- **High Impression / Low CTR**: Pages people see but don't click on
- **Page 2 Targets**: Keywords ranking positions 11-20 (one good page could push to #1)
- **Clinical Mismatches**: Cases where systems-heavy content ranks for medical queries (or vice versa)

**Output:**
- Internal gap analysis
- Publishing priorities for your own content

---

### **Step 5: Strike Mapping** (Optional)
**What:** Map the gap between your current content and what you need to publish.

**Identifies:**
- Keywords where you have no content (major gaps)
- Keywords where you rank but can improve (striking distance)
- Publication priorities based on traffic + feasibility

**Output:**
- Strike list for content team
- Publishing roadmap

---

## Key Concepts

### The Medical Model vs. Systems Approach

#### Medical Model (Competitor Language)
**Focus:** Individual pathology
- "You have anxiety disorder"
- "Symptoms of ADHD"
- "Treatment options"
- Assumes individual diagnosis and treatment

#### Systems Approach (Your Reframe)
**Focus:** Relationship patterns
- "How anxiety shows up in relationships"
- "Pursuit-distance dance in couples"
- "De-triangulation strategies for families"
- Assumes change happens through relational awareness

### Traffic Magnets
Competitor pages that meet **all three** parts of the definition — the filter is applied
in the briefing, and the section states how many of the audited pages qualified:
- **Rank well** — the handoff rank Serp-Discover measured is ≤ `technical.magnet_max_position` (10). ⚠️ **This criterion is currently inoperative.** Serp-Discover stores SerpAPI's per-page `position` without a pagination offset (review finding H1), so in its 3-page mode the ranks run 1..9, 1..10, 1..10 — a result at true position 25 carries a rank of 5 and passes. On the reference run's distribution the filter admits 29 of 29 results. Until Serp-Discover's chunk D1 lands, read the Traffic Magnet list as "pages clearing the medical floor and the relevance test", not as "pages that rank well", and note that changing this number has no effect. The briefing says so in the section itself
- **Use medical model language** — `medical_score` ≥ `technical.vacuum_min_medical` (6)
- **On a keyword that matters** — the keyword is in the handoff set or carries a clinical
  term, and is not the competitor's own brand token
- Represent unmet systems-approach demand

`est_traffic` is DataForSEO's estimate for that keyword×position; **0 means it was not
measured** (the handoff carries no traffic figure), not that the page has no traffic.

**Strategy:** Create systems-focused content for the same keyword, potentially converting a portion of that traffic.

### Systemic Vacuum
A Traffic Magnet — so all three conditions above already hold — that additionally shows
no systemic language (systems score 0, or the Surface-Level label):
- Competitors rank on **your** keyword but use only medical model language
- No strong systems approach content exists
- Users asking the question would benefit from relational framing

This is one database query, so the Systemic Vacuum list and the Automated Bowen
Reframes cannot disagree about what the targets are.

**Example:**
- Competitor ranks for "How to fix anxiety in relationships" with only medication advice
- Opportunity: Rank for same keyword with differentiation + emotional process education

### Bowen Reframes
Automated content outlines that reframe competitor content using Bowen Family Systems concepts:

| Concept | Meaning |
|---------|---------|
| **Differentiation of Self** | Defining your own values/reactions without blaming or merging with others |
| **Emotional Fusion** | Over-involvement; losing sense of self in relationships |
| **Pursuit-Distance** | One partner pursuing (more engaged), other distancing (withdrawing) |
| **Triangulation** | Three-person pattern; when two struggle, they pull in a third |
| **Anxiety Loop** | Chronic anxiety that perpetuates relationship reactivity |

---

## Configuration

### Rewording the briefing

Every sentence the briefing prints — the caveats, the comparability warnings,
the "why there is no number here" lines, the section headings — is in
`briefing_messages.json` at the repo root. Change the words there and run
again; nothing in Python needs touching. Each section carries a `_comment`
saying what it covers. Text in `{braces}` is filled in by the code, so leave
those names alone and reword around them.

If a key is missing the report prints `[message missing: <key>]` where the
sentence would have been and ends with how many it could not find, so a
half-finished edit shows up in the output rather than removing a caveat
silently. If the whole file is missing or will not parse, the run stops: a
briefing rendered without its caveats would state every figure in it as fact.

The same file holds the words of the three standalone markdown reports written
beside the briefing — `gsc_strike_list.md`, `gsc_strategic_gap.md` and
`competitor_keyword_gaps.md` — under `gsc_reports` and `mining_report`. The
filter list on the gap report is that report's own account of what it did and
did not apply, so those sentences matter in the same way the briefing's
caveats do.

Excel sheet names and column headers are deliberately not in that file. Other
tools and tests read them by name, so they are a contract rather than wording.
Numbers are not in it either: the "showing the first N of M" note on each
action queue interpolates `serp_overlap.action_queue_row_cap` from
`shared_config.json`, so changing the cap changes the sentence with it. Set it
to something that is not a row count and the run prints the built-in 15 and
says so in the log, rather than printing an empty queue that reads as "no
keywords qualify".

Two claims are deliberately worded twice. The EEAT heuristic caveat has a long
rendered form and a short one stored on every score row, and three sections
carry a `framework_caption` that restates their own `intro` at greater length
and is currently rendered by nothing. Both wordings of each were moved into the
file as they were, because choosing between them is an editorial decision for
you rather than a migration's to make.

All behavior is controlled via `shared_config.json`. Two things worth knowing
before you edit it (both changed in review chunk Y16):

- **An edit takes effect on the next step, not the next restart.** The values
  are read when the step that uses them starts — for the scoring vocabulary
  and weights, once per run. They used to be read once when the code loaded,
  so changing a weight and running again in the same GUI session changed
  nothing. Editing the file *while* a run is in progress does not change that
  run; it changes the next one.
- **A file that will not parse stops the run.** One reader opens this file and
  it raises on a syntax error. On the scoring path it raises before the first
  page is fetched, so you get a stopped run rather than a set of rows saying
  the competitors' pages could not be read. It used to be read by five different pieces of
  code with three different behaviours, and the one on the scoring path
  swallowed the failure: a stray comma meant every competitor was scored with
  the built-in defaults and an **empty** clinical vocabulary — every page
  scoring 0, the run finishing, and the briefing presenting it as a
  measurement. The one exception is the database lock wait, which is not an
  editorial threshold and is logged when it falls back to its default.

### Settings

### **technical** (magnet / vacuum definition)
```json
"technical": {
  "vacuum_min_medical": 6,
  "magnet_max_position": 10,
  "max_audit_pages_per_domain": 3
}
```
`vacuum_min_medical` is the **minimum** medical score a page must reach before it can be
a Traffic Magnet, a Systemic Vacuum or a gpt-4o reframe target; `magnet_max_position` is
the "ranks well" ceiling, read against the handoff rank. Both are **editorial and
uncalibrated**: 10 for the position encodes the "top 10" wording in this manual.
Raising either shortens the magnet, vacuum and reframe lists together — they are one
query.

`vacuum_min_medical` was **re-set from 10 to 6 on 2026-11-15** because owner decision 3
shrank the Tier-1 vocabulary and C-M-19 changed the counting: the old number no longer
meant the same thing, and leaving it would have silently stopped the detectors firing.
6 is the value that admits the same 15 of the 56 audited competitor pages in the
shipped briefings that 10 used to, under the measured 0.39 shrink. Those counts are the
**basis** for the number and are recorded in its `_source` note; they are **not a
calibration**.

Note that `vacuum_min_medical` is deliberately a separate key from
`penalty_thresholds.tier_1_max`, which means "the highest Tier-1 count still counted as
Tier 1". Reading that ceiling as a floor would invert its sense.

### **clinical** / clinical_dictionary.json (the vocabulary)
The live vocabulary is `shared_config.json → clinical`; `clinical_dictionary.json` is
the fallback the scorer uses when that block is absent. "Absent" means the block
is not there — a `shared_config.json` that will not parse is an error, not an
absence, and stops the run rather than falling through to the dictionary file or
to an empty vocabulary (review chunk Y16). **Both files are kept in step**
— changing only the dictionary file has no effect on a normal run, which is worth
knowing before editing it.

Entries are **lemmas** (singular, uninflected): the page text is lemmatised before
matching, so "symptom" matches "symptoms" and the plural entries were removed on
2026-11-15. Multi-word and hyphenated entries are matched as phrases, longest first.
`neutral_clinical` records the words deliberately excluded from Tier 1 by owner
decision 3, with a comment saying why — do not move them back without re-reading it,
and note that the magnet / vacuum thresholds were re-set to match the shorter list.

### **reporting** (display caps and depth bands)
```json
"reporting": {
  "markdown_row_cap": 30,
  "magnet_markdown_row_cap": 20,
  "systems_depth_min_t2": 3
}
```
The first two cap how many rows the **markdown briefing** prints for its long
sections; each capped section says "Showing the first N of M". **The Excel sheets
always carry every row** — before 2026-11-15 the cap was a `LIMIT` in the SQL, so the
sheet that is meant to be the full export was truncated identically and said nothing.
`systems_depth_min_t2` is the Tier-2 term count at which `systemic_depth` reads
"Systems (Tier 2 only)" rather than "Trace"; editorial, uncalibrated 2026-11-15, and a
count rather than a density (densities need the per-page word counts that chunk C4
adds).

### **orchestrator.reports_dir**
The GUI's **Settings → Reports Directory** is now honoured by the report writer: the
briefing and workbook are written there (the directory is created if missing, and the
run falls back to the working directory with a warning if it cannot be used). Until
2026-11-15 the value was saved to `shared_config.json` and never read, so new reports
kept landing in `Serp-compete/` while "Previous Reports" browsed the configured
directory and found nothing.

### **risk_signals** (alert thresholds)
```json
"risk_signals": {
  "pa_drop_min": 3,
  "cliff_min_sample": 10,
  "cliff_drop_pct": 0.3
}
```
`pa_drop_min` is the smallest Moz Page-Authority drop between two consecutive runs
reported as a **Fragile Magnet**; before 2026-11-15 any drop at all qualified, so a
38 → 37 move produced "Strike this page now". `cliff_min_sample` is the smallest number
of measured ranked keywords a per-run visibility snapshot must carry before a
`visibility_cliff` may be computed on it at all — below it the signal is withheld and
the briefing says so. Both are editorial and uncalibrated as of 2026-11-15.

An alert never fires from an unmeasured figure: if Moz did not answer for a page in
either of the two runs being compared, that page is absent from the Fragile-Magnet list
(unknown, not unchanged), and the *Run coverage* block names the domains whose authority
was unmeasured.

### **branded_demand.ambiguous_brand_ratio**
```json
"branded_demand": { "ambiguous_brand_ratio": 10 }
```
Branded demand is measured for the display brand ("Lavender Counselling"). When the bare
stem ("lavender") pulls at least this many times the display brand's volume, the demand
cannot be attributed to the practice: the row is labelled `ambiguous_brand`, its share
and growth are withheld, and it leaves the share denominator. Editorial, uncalibrated,
2026-11-14.

### **clinical_pivots**
```json
"clinical_pivots": {
  "anxiety": "Anxiety: Intercepting the Relationship Loop",
  "avoidant attachment": "Emotional Distance / Pursuer-Distancer",
  "boundaries": "Differentiation of Self"
}
```
Non-engineers can edit these to change reframe triggers without touching code.

### Keys that were removed on 2026-11-15 (C-C-14)
`technical.score_normaliser`, `technical.moderate_feasibility_max_gap`,
`technical.penalty_thresholds.pseudo_systems_threshold`, `step_dag.*`,
`orchestrator.step_timeout_seconds`, `orchestrator.log_level`,
`handoff.minimum_version` and `handoff.legacy_fallback_enabled` are **gone**. Nothing
read any of them, so editing them changed nothing while their presence implied you
could tune something — `step_dag.*` configured `src/step_dag.py`, which is imported
only by its own test and is not on the audit path. The removal is recorded in
`shared_config.json → _removed_2026_11_15`.

The thresholds that *looked* like those keys are real and now have readers:
`technical.feasibility_threshold` (the DA head-start, previously a literal `+5` in
`analysis.py`), `technical.high_authority_max_pa` (the PA > 50 skip, previously a
literal in `main.py`) and `risk_signals.volatility_min_shift` (the Volatility Alert
trigger, previously a literal `3` in the query).

### **handoff**
```json
"handoff": {
  "supported_versions": ["1.0", "1.1", "2.0", "2.1"],
  "absolute_rank_versions": ["2.0", "2.1"]
}
```
Controls compatibility with Tool 1 (Serp-Discover) data formats, and **is enforced**
since 2026-11-15: a handoff whose `schema_version` is not in the list is a hard fail
with a message naming both, rather than a silent audit of a file this tool may not
understand. An empty list means "accept any version".

Two corrections came with the enforcement (C-C-14): the values were `2.0` / `2.1` while
every real handoff and `handoff_schema.json` carry `1.0` or `1.1` — enforcing the old
list would have rejected every file — and `minimum_version` /
`legacy_fallback_enabled` were removed, because nothing read them and the ordered
fallback (handoff → `market_analysis` → `manual_targets`) is unconditional.

### **eeat_client_messaging** — removed in review chunk Y17

This block held the client-facing language for explaining EEAT scores, and no
module read it: the sentence the report actually printed was a Python literal,
in a third wording. The words now live in `briefing_messages.json` under
`eeat` — `caveat` is the one rendered under the report section, `row_caveat`
the one stored on every score row, and `positioning` and `confidence_levels`
moved across verbatim and are still rendered by nothing. Whether the report
should print those last two is an editorial decision; they are kept rather
than deleted so the decision stays open.

---

## Understanding Your Results

### The Strategic Briefing Report

#### Section A: Executive Summary
Overview of what was analyzed and key findings.

#### Section B: EEAT Competitive Analysis
For each competitor URL audited:
- Experience score (author, dates, images)
- Expertise score (credentials, schema, Bowen terminology)
- Authoritativeness score (domain authority, links)
- Trustworthiness score (HTTPS, contact page, privacy policy)
- `score_confidence` — **signal coverage** (the share of the weighted signals that
  could be read), capped below `high` when any of the four composites was withheld.
  It used to read `high` for every page that loaded (C-M-12, fixed 2026-11-15).
- Authoritativeness uses the domain's Moz **Domain** Authority; it was being handed
  the individual URL's **Page** Authority (C-M-09/C-M-12).

**How to use:** Low EEAT scores on competitor pages = opportunity for you to build stronger signals.

#### Section C: Internal Linking Cluster Analysis
For each competitor domain:
- Pages analyzed (usually 3)
- Cluster signal: isolated | linked | clustered | insufficient_data
- Average link degree, max link degree

**How to use:** "Isolated" competitors are easier to overtake. "Clustered" competitors have strong internal networks you'll need to match.

#### Section D: Competitor Ranking Summary
Table showing:
- Domain name
- Number of top pages
- `sampled_keywords` — the **distinct keywords this run audited** for the domain (its
  handoff targets plus any enrichment keywords that passed the relevance filter). This
  is a sample size, not the number of keywords the competitor ranks for. Until
  2026-11-15 the column was called `total_keywords` and was inflated by a cross join
  (keywords × audited pages), so a domain with 10 keywords and 3 audited pages read as
  30 and the column mis-ranked competitors by breadth.
- `pages_audited` — how many of its pages were scored this run (capped by
  `technical.max_audit_pages_per_domain`)
- Average position — over whatever each keyword's source measured: the handoff rank
  for a handoff keyword, DataForSEO's `rank_group` (its ORGANIC position) for an
  enrichment one. It read `rank_absolute` until 2026-11-15; that counts every SERP
  element, so a competitor sitting organically at #8 below three SERP features
  reported as 11 (C-C-17)
- `systemic_depth` — from the **Tier-2 / Tier-3 term counts**:
  `Bowen (Tier 3 present)` → `Systems (Tier 2 only)` → `Surface-Level` →
  `Trace (1-2 Tier 2 terms)` → `None detected`, and **`Not recorded`** when a
  cache-served page predates the stored counts. It previously read "High" whenever the
  weighted systems score was above 0 — one occurrence of "relationship" — and
  "Medical" by comparing a raw Tier-1 count with a weighted systems score.
- Recommended strategy — withheld as `Not classified (incomplete tier counts)` when
  some of the domain's pages came from the cache without stored counts

**How to use:** Focus on competitors whose pages are mostly **Surface-Level** (heavy medical language, no deep systems framing)—they're your reframing opportunities.

#### Section E: Traffic Magnets
Competitor pages meeting the magnet definition, ranked by traffic potential, showing:
- Domain & URL
- Keyword, and its **source** (`handoff` = Serp-Discover measured this URL ranking for it;
  `ranked_keywords` = a DataForSEO enrichment keyword that passed the relevance filter)
- The handoff **rank**
- Estimated traffic (0 = not measured)
- Medical vs. systems score
- Systemic label

The header reads "Showing N of M audited page(s)" and prints the filter beneath it. If
none qualified, the section says so rather than disappearing.

**How to use:** These are your target keywords. Create systems-focused content for each.

#### Section F: Strategic Targets (Systemic Vacuums)
The magnets with no systemic language — competitors ranking on your keyword using ONLY
medical language. Each bullet names the keyword's source and handoff rank.

**Action:** Create systems-focused alternative content for these exact keywords.

#### Section G: Automated Bowen Reframes
AI-generated content outlines for reframing competitor content.

**Format:**
1. **Identify the Anxiety Loop**: How does the medical model reinforce chronic anxiety?
2. **The Systemic Reframe**: Shift from individual pathology to relationship system
3. **Bowen Concepts**: Apply differentiation, triangles, multigenerational process
4. **Differentiation Strategy**: Why Bowen is more effective than tools/tips

**How to use:** Use these as starting points for your content writers. Not production-ready, but provides structure.

**What the model was given:** the keyword, the competitor's URL and its medical score —
**not the competitor's page text**, which is never fetched for the prompt. Each draft
ends with the line *"Generated by gpt-4o from the keyword, URL and score above — no page
content was supplied."* A page with a medical score of 0 gets *"No medical vocabulary
detected … reframe not applicable"* and spends no tokens, instead of a confident draft
about a "Medical Model" page nobody observed. "People Also Ask" context appears only on
the deprecated `market_analysis_*.json` path; the Tool 1 handoff has no PAA field.

#### Fragile Magnets (authority drift)
Each audit records a market snapshot per audited page (run id, rank, authority, and the
medical/systems scores) in a `market_history` table. A page is reported as a **Fragile
Magnet** when its Moz Page Authority has fallen by at least `risk_signals.pa_drop_min`
between this run and the previous run that saw the same page. The rank move is shown
beside it as evidence and does not trigger the alert by itself. Generated by the
`VelocityTracker` module (`src/velocity_module.py`), which runs on every audit.

Three rules keep this honest, all of them fixes dated 2026-11-15:
- the alert is **scoped to the run being reported** — a competitor skipped this run no
  longer carries its last recorded drop into every future briefing;
- an **unmeasured** authority on either side means no alert (unknown, not unchanged) —
  a Moz outage used to arrive as Page Authority 0 and so report a ~-35 collapse;
- there is **one** detector. A second one (`drift < -2`, under its own heading) used to
  report the same event with a different threshold.

**How to use:** Watch for competitors losing authority over successive runs — a
weakening page is the moment to publish your competing page. A page absent from the list
either held its authority or was not measured in both runs; *Run coverage* in the
Executive Summary tells you which.

### Output Files

After each audit run, Serp-Compete generates:

| File | What It Is |
|------|-----------|
| `strategic_briefing_run_N.md` | Complete competitive analysis + Bowen reframes (Markdown) |
| `audit_results_run_N.xlsx` | Same data in Excel spreadsheet format |

**Where they're saved:**
- By default: Same directory as the audit script (`Serp-compete/`)
- Configurable via GUI: Settings tab → "Reports Directory"

**How to access:**
- **GUI:** Reports appear in browser after audit completes. Use sidebar to browse previous reports.
- **CLI:** Files saved to disk in reports directory
- **Download:** Click download buttons in GUI (reports stay open after download)
- **Reload previous:** Use "📚 Previous Reports" dropdown in sidebar to open any past briefing

---

## Troubleshooting

### "HTTP 429 — Rate Limited"
**Cause:** Domain is blocking requests after multiple accesses.

**Solution:** 
- The system stops analyzing that domain and moves on
- Try again in 24-48 hours
- Consider rotating IP addresses if analyzing same domain repeatedly

### "No data found for competitor"
**Cause:** Domain doesn't appear in top 10 for that keyword, or your keyword list is incomplete.

**Solution:**
- Verify the keyword actually has competitors
- Check if your keyword data came from Tool 1 (Serp-Discover)
- Expand keyword research in Tool 1

### "EEAT scores are all low"
**Cause:** Competitor pages lack structured metadata (author, dates, schema).

**Solution:**
- This is actually good for you—it's an opportunity to build stronger signals
- Create pages with clear author bylines, publish dates, original images, and FAQ schema

### "Cluster signal says 'isolated' but competitor still ranks well"
**Cause:** The competitor may have other pages not in our 3-page sample, or they rank through other signals (domain authority, backlinks).

**Solution:**
- Isolated pages are easier to outrank, but look at their overall domain authority first
- Consider using Ahrefs/Moz for full site crawl (planned for v4)

### Database grows very large
**Cause:** Running audits repeatedly adds new records for each run.

**Solution:**
- Keep only the most recent audit runs; old runs can be archived
- Database has 9+ years of capacity before cleanup is needed
- See docs/DATA_PERSISTENCE_MAP_v3.md for retention policy

---

## Quick Start Guide

### Option 1: GUI (Recommended - 5 minutes)

```bash
cd /Users/davemini2/ProjectsLocal/serp-compete
./run_gui.sh
```

Then in your browser at `http://localhost:8501`:
1. Click **"🔍 New Audit"** tab
2. Enter path to Serp-Discover output folder (saves as default)
3. Select a `competitor_handoff_*.json` file
4. Click **"🔥 RUN AUDIT"**
5. Review report in browser
6. Download both Markdown and Excel files
7. Click **"❌ Close Report"** when done

**Benefits:**
- No command line needed
- Browse previous reports in sidebar
- Report stays open (download without closing)
- Configure reports directory in Settings tab

### Option 2: Command Line (5 minutes)

```bash
cd /Users/davemini2/ProjectsLocal/serp-compete
./run_audit.sh
```

Script automatically:
- Finds latest `competitor_handoff_*.json` from Serp-Discover
- Copies to project directory
- Runs audit
- Shows output file locations

### Option 3: Manual (Advanced)

```bash
cd /Users/davemini2/ProjectsLocal/serp-compete
cp "../serp-discover/SERP Reports/"competitor_handoff_*.json ./
cd Serp-compete
PYTHONPATH=. python3 src/main.py
```

---

### After Running Audit

1. **View Results**
   - `strategic_briefing_run_N.md` — Competitive analysis + Bowen reframes
   - `audit_results_run_N.xlsx` — Data in Excel format

2. **Share with Content Team**
   - Traffic magnets = high-value keywords to target
   - Systemic vacuums = reframing opportunities (competitor weaknesses)
   - Bowen reframes = content structure templates (AI-generated)

### Advanced Features (30-60 minutes)

1. **Enable GSC analysis** (Step 4)
   - Provides internal gap analysis
   - Helps you find page 2 keywords to target

2. **Enable competitor mining** (Step 1)
   - Auto-discovers related keywords from competitors
   - Useful for expanding strategy

3. **Customize reframes**
   - Edit `shared_config.json` clinical_pivots
   - Changes how AI generates content outlines

4. **View full site structure**
   - Set up Ahrefs/Moz API tokens (v4 feature)
   - Get complete internal linking analysis

---

## Architecture Overview (For Technical Users)

### Data Flow
```
Tool 1 (Serp-Discover)
    ↓
    [Handoff JSON]
    ↓
Tool 2 (Serp-Compete)
├─ Step 1: Competitor Mining (optional)
├─ Step 2: Semantic Audit
│  ├─ Scrape & Extract (semantic.py)
│  └─ EEAT Scoring (eeat_scorer.py)
├─ Step 3: Scoring & Gaps
│  └─ Cluster Detection (cluster_detector.py)
├─ Step 4: GSC Analysis (optional)
│  └─ Internal gaps (gsc_performance.py)
├─ Step 5: Strike Mapping (optional)
│  └─ Content roadmap (strike_mapper.py)
└─ Reporting
   └─ Strategic Briefing (reporting.py)
        ↓
    [Markdown + Excel Output]
```

### Database Schema
- **runs**: Audit execution history
- **competitors**: Summary by domain
- **traffic_magnets**: High-value URLs
- **market_gaps**: Keyword opportunities
- **eeat_scores**: EEAT signals (new in v3)
- **cluster_results**: Internal linking analysis (new in v3)
- **semantic_audit_results**: Tier scoring (new in v3)

### Backwards Compatibility
- Maintains `first_500_words` field for legacy vocabulary scoring
- Supports handoff v2.0 and v2.1 formats
- All config access uses safe defaults (won't crash if sections missing)

---

## Support & Documentation

- **Specification**: `docs/serp_tools_upgrade_spec_v3.md`
- **Data Schema**: `docs/DATA_PERSISTENCE_MAP_v3.md`
- **Implementation Details**: `docs/SPEC_COVERAGE_REPORT_v3.md`
- **Configuration**: `shared_config.json` (fully commented)
- **Project Context**: `GEMINI.md`

---

## Key Takeaway

**Serp-Compete finds keyword opportunities where medical-model competitors dominate, then helps you reframe content to serve clients seeking systemic/relational understanding.**

By understanding competitor content (what they say, how credible they are, how they link internally) and analyzing your own site's performance, you can build a strategic roadmap to attract clients who want Bowen-based family systems work—not just symptom management.

---

**Version:** 3.0  
**Last Updated:** 2026-05-02  
**For questions, see:** docs/GEMINI.md & docs/SPEC_COVERAGE_REPORT_v3.md


## Anchor-text spam in the reputation-risk radar (SC-8.4)

The risk radar now reads the **anchor text** pointing at each competitor — the words other
sites use when they link to them — from the handoff Tool 1 produces.

**Why it is worth looking at.** Anchor text is hard to fake and easy to read. A domain whose
inbound anchors are mostly its own brand name looks healthy. A domain with anchors like
*"high quality dofollow backlinks da 50 pa 40 premium pbn network service ... buy backlinks
online cheap"* is sitting in a paid-link network. On the live data, bowencenter.org shows
exactly that: 2 matched anchors carried by 87 of 589 sampled linking domains — 15%.

**What it does not say.** Anchors are written by *other* people. This flags links **received**,
never links bought. A competitor can be the target of a negative-SEO or scraper campaign it
had no part in, and the evidence text says so. Like everything in this radar it is a pattern
detection, not a confirmed Google penalty — treat it as a question to look into, not a verdict.

**It watches your own site too.** Your own domain is checked alongside the
competitors, and a hit on it is tagged separately as an own-site warning rather than
buried in competitor intel. This is the case that matters most: it is how you would find
out that **someone else is pointing spam links at you**, which is something you would
otherwise have no way to see. Your domain is deliberately excluded from the competitor
list, so Tool 1 sends your anchors in their own part of the handoff; it costs one extra
anchor page per run, controlled by `moz.competitor.client_anchor_texts` in Tool 1.

**How severity is decided.** Two things have to be true before a competitor is flagged
above `low`: the widest single spam anchor must reach at least
`anchor_spam_min_anchor_reach` root domains (default 5), and the sample must not have
been truncated. This is deliberately strict. One spam page usually carries several
anchor variants at once, and an earlier version counted those variants separately —
enough to flag a competitor `high` off a single scraper. Naming a third party in a
client report is not something to get wrong in that direction.

**When anchors could not be read.** If Moz errored or Tool 1 ran out of row budget for
some domains, the report says so explicitly and states that the absence of a signal is
not evidence of a clean link profile for those domains. A quiet report and a clean
report should never look the same.

**How fresh is it?** Tool 1 caches anchor data for up to 30 days, so what you are
reading may have been collected before this run. Each signal now carries a
`collected_at` date saying when, and anchors for a domain that has dropped out of
your SERP since are ignored rather than reported against it.

**Coverage is recorded with the run**, so going back to an older report still tells
you how many domains were readable that day. If a report has no coverage line at
all, it predates this — which is not the same as everything having been fine.

**Tuning.** The phrase list is editorial and lives in `shared_config.json` under
`risk_signals.anchor_spam_terms`, with `anchor_spam_min_domains` (ignore anchors carried by
fewer than N domains), `anchor_spam_min_anchor_reach` (the reach floor above) and
`anchor_spam_high_share` (the share of linking domains at which the signal becomes high
severity). Add or remove phrases there — no code change needed.

**If you see nothing:** the signal needs Tool 1 to have run with `moz.competitor.enabled`, and
a handoff at schema_version 1.1. A 1.0 handoff carries no anchor data and produces no signal.
