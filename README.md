# AI GTM Research Agent

**Claude Code decides. Clay executes. Python validates.**

An AI agent that turns one plain-English request, such as *"find five consumer electronics brands in phone accessories and gaming"*, into a reviewed list of brands, the right business contacts and personalized email drafts, delivered in one Excel workbook.

It's built for marketplace go-to-market work: when a retail marketplace partner wants to grow a category, the agent finds brand owners that fit, finds the e-commerce and partnership people at each one, checks every record, and drafts the first outreach. A person approves anything that costs money or reaches a customer.

> Personal project built with publicly available business information. All test data is synthetic.

---

## What it does

| Mode | Input | Output |
|---|---|---|
| **Category** | A category and a count, e.g. *"10 outdoor furniture brands"* | Brands → contacts → email drafts |
| **Brand list** | A list of brand names, e.g. *"Brand A, Brand B, Brand C"* | Contacts → email drafts |

For every run it:

1. **Reads business context first:** who we are, which marketplaces we work with, what a good-fit brand looks like (`context/`).
2. **Finds companies and people** through Clay, then checks each brand on its own website and marketplace pages: a brand owner, not a reseller.
3. **Prices the paid step and waits for approval** before any credit-consuming lookup.
4. **Validates every record** with fixed Python rules and assigns an honest email status.
5. **Drafts one personalized email per company:** English for US brands; Chinese first, then English, for brands headquartered in mainland China, Hong Kong or Taiwan.
6. **Exports one Excel workbook:** Email Drafts, Contacts, Brands, Company Channels and Summary sheets, with sources for every record.

Emails are **never sent automatically** by this tool. Reviewed contacts can then be loaded into an email sequencer, such as Clay Sequencer.

## How it works

```mermaid
flowchart LR
    A[Plain-English request] --> B[Claude Code<br/>plans the task, judges fit]
    B --> C[Clay CLI<br/>companies, people, work emails]
    C --> D[research/&lt;id&gt;/raw<br/>untouched responses]
    D --> E[Python<br/>validate · dedupe · status]
    E --> F[Claude Code<br/>email drafts]
    F --> G[output/&lt;id&gt;_leads.xlsx]
    B -. cost estimate .-> H{Person approves?}
    H -- yes --> C
```

| Component | Role |
|---|---|
| **Claude Code** | Turns the request into a structured task, follows the written workflows, judges brand fit and writes drafts |
| **Clay** (plugin + CLI) | Supplies real company, people and work-email data |
| **Python** (`scripts/lead_agent/`) | Deterministic checks: the same data always gets the same verdict |
| **Excel** | One reviewable workbook per run |

## Validation

Every email gets exactly one status, checked in this order:

| Status | Rule | Drafted? |
|---|---|---|
| Not Found | No email found; a company channel is used instead if one exists | No |
| Conflicting Information | Sources give different emails for the same person | No |
| Needs Manual Review | Bad syntax, provider says undeliverable, or the domain isn't the company's | No |
| Provider Verified | The data provider confirmed the address and the domain matches | Yes |
| Published on Official Website | The address appears on the company's own site | Yes |
| Unverified | Found, but nothing proves it receives mail | Yes, marked "verify before sending" |

A correct format plus a matching domain is **never** treated as verified. The pipeline also merges duplicate brands and people, removes personal emails (Gmail etc.), flags shared mailboxes like `sales@` attached to a person, ranks titles by relevance, and falls back to a founder or CEO only when no reachable priority contact exists.

**45 automated tests** on synthetic data (fictional brands on `.example` domains) cover these rules.

## Guardrails

- **Approval before spending.** The agent shows a cost estimate and waits before any paid lookup.
- **No invented contacts.** Every email has a source; anything not found stays blank. Emails are never guessed.
- **Business data only.** Personal emails, home addresses and personal phone numbers are never collected.
- **No automatic sending.** The tool drafts; a person reviews.
- **No hardcoded credentials.** The Clay CLI signs in through the browser; `.env` is git-ignored.

## Project layout

```
.claude/commands/   /check-clay  /find-brands  /find-contacts  /process  /write-outreach
context/            business profile, case studies, FAQ, offer, website copy (templates: fill in)
workflows/          step-by-step playbooks Claude follows for each mode and for outreach
scripts/
  lead_agent/       schema · normalize · titles · validate · pipeline
  process_run.py    validates a run and writes CSVs + summary
  export_excel.py   builds the multi-sheet Excel workbook
tests/              45 tests + synthetic fixture
research/           raw Clay responses per run (git-ignored)
output/             CSVs and Excel per run (git-ignored)
CLAUDE.md           the agent's rules
config.yaml         limits, title tiers, email rules
docs/SETUP_CLAY.md  connecting Clay
```

## Setup

Requirements: Python 3.9+, [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) and a Clay account.

```bash
git clone https://github.com/<your-username>/ai-gtm-research-agent.git
cd ai-gtm-research-agent
pip install -r requirements.txt
python -m pytest -q            # expect: 45 passed
```

Connect Clay inside Claude Code (details in `docs/SETUP_CLAY.md`):

```text
/plugin marketplace add clay-run/agent-plugins
/plugin install clay@clay-plugins
/clay:cli                      # installs the Clay CLI and signs in through the browser
```

Then fill in the five files in `context/` with your own business information.

## Usage

```text
claude                                         # start Claude Code in this folder
/check-clay                                    # confirm Clay works
/find-brands 5 consumer electronics brands in phone accessories and gaming
/find-contacts Brand A, Brand B, Brand C
/write-outreach <search_id>                    # drafts + Excel workbook
```

Or process and export a run yourself:

```bash
python scripts/process_run.py <search_id>
python scripts/export_excel.py <search_id>
```

## Example results

From live test runs on public brands (December 2026):

| Run | Result | Clay credits |
|---|---|---|
| Brand list: 1 brand | 3 relevant contacts, 2 company channels | 1.2 (quoted 3.3) |
| Category: 5 brands | 13 contact records, 7 with a work email; missing emails left blank | 27.9 |

## Limitations

- Clay's work-email lookup returns no delivery check, so most emails come back **Unverified**.
- Brand-fit judgments come from Claude and should be reviewed; uncertain brands are marked "Needs review".
- Built and tested on a small number of runs; not a benchmarked production system.

## Roadmap

- Add an email validation step so more contacts reach "Provider Verified"
- Track outreach status across runs so no brand is contacted twice
- Benchmark against manual research on a larger set of brands

## Credits

Project structure adapted from a public Claude Code + Clay lead-generation tutorial, rebuilt for marketplace brand discovery with a validation layer, approval gates and bilingual outreach.
