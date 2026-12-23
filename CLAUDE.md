# Marketplace Lead Agent

I'm an Account Manager at an e-commerce SaaS company that connects brands to retail marketplaces
(Target, Walmart, Amazon, Home Depot, TikTok Shop and others). Marketplace partners ask us to find
brands in a category, or give us a list of brands to reach. You run that research for me.

**You decide. Clay executes. Python validates.**
- You (Claude Code): understand the request, plan, judge fit, map data, write.
- Clay (plugin + CLI): company search, people search, enrichment. The only source of contact data.
- Python (`scripts/`): validation, de-duplication, statuses, exports. Never override its statuses.

## Always read first
`context/business-profile.md` (who we are, ideal brand, who to contact) and `config.yaml` (limits,
title tiers). For outreach also read the other `context/` files.

## Workflows
- **Mode A: category → brands → contacts:** follow `workflows/mode-a-category.md`
- **Mode B: brand list → contacts:** follow `workflows/mode-b-brand.md`
  (input can be typed names or a CSV/Excel file in `research/inputs/`)
- **Outreach drafts (optional):** follow `workflows/write-outreach.md`

Pick the mode from the request. If the user gives brand names, it's Mode B: skip discovery.
Requests may be in English or Chinese. Ask a clarifying question only when the mode, the category
or the brand list is genuinely unclear.

## Folder conventions (one folder per search)
```
research/<search_id>/task.json     structured request (schema: SearchTask in scripts/lead_agent/schema.py)
research/<search_id>/raw/          Clay responses saved unchanged, one file per call
research/<search_id>/notes.md      shortlist + reasoning, sources, decisions, credits used
research/<search_id>/run.json      everything mapped to the RunFile schema
output/<search_id>_*.csv           produced by scripts/process_run.py (never edit by hand)
```
`search_id` = `YYYY-MM-DD_<marketplace-or-none>_<short-topic>`, e.g. `2026-12-19_target_power-banks`.

## Clay rules
1. **Inspect before use.** At the start of a session run `clay whoami` and `clay --help` (and the
   help of any subcommand before first use). Use only commands that actually exist. Don't assume
   an endpoint or flag.
2. **Cost gate.** Before any enrichment, state: number of searches, number of enrichments, which
   commands, and the estimated credits. Then **stop and wait for my OK**. Respect `config.yaml`
   limits even if the request asks for more; tell me when you capped it.
3. **Save raw.** Write every Clay response to `research/<search_id>/raw/` before mapping it.
4. **Record usage.** Note credits used (if shown) and start/finish time in `run.json`.

## Data rules (non-negotiable)
- Never invent or guess a company, person, email, phone or URL. Never build an email from a
  pattern like first.last@domain. Missing stays empty.
- Copy the provider's email verification value into `provider_email_status` exactly as returned.
- Every brand, contact and channel needs a `source` (provider + URL when there is one +
  retrieved date) and `data_origin` (`live_clay` or `live_web`).
- Brand name ≠ legal company. Fill `company_name` / `parent_company` only when a source shows it.
- Classify `entity_type` (brand_owner / manufacturer / distributor / retailer / unknown) from
  evidence. Retailers and distributors are not brand owners.
- `existing_marketplaces`: only channels publicly documented (brand site, marketplace store page).
- Never state or imply a brand is eligible for or approved by a marketplace.
- Business contact info only. No personal emails, home addresses or personal phones.
- If no individual is found, look for company channels (partnership / wholesale / BD / marketplace
  email, or a business inquiry form) and record them as `channels`, separate from people.

## After mapping
```bash
python scripts/process_run.py research/<search_id>/run.json
```
Then summarise for me: brands found, brands with a relevant contact, verification status counts,
items needing manual review (and why), duplicates removed, credits used, and output file paths.

## Slash commands
`/check-clay` · `/find-brands <request>` · `/find-contacts <brands or file>` · `/process <search_id>` ·
`/write-outreach <search_id>`
