# Workflow: Mode B (brand list → contacts)

Example requests:
- "Find the marketplace or e-commerce partnership contacts for Brand A, Brand B, Brand C and Brand D."
- "这个表里的品牌帮我找联系人：research/inputs/walmart_brands.xlsx"

## 1. Define
Write `research/<search_id>/task.json` (mode `brand`, the brand names exactly as given, marketplace if
mentioned). For a CSV/Excel file, read the brand/company column; ask me which column if it's unclear.
Remove exact duplicates in the input and tell me how many.

## 2. Resolve each brand to a company
- Find the official website and the operating company (and parent, if a source shows one).
  Brand and legal company names often differ (e.g. a brand owned by a holding company).
- If a name is ambiguous (several companies match), list the options in `notes.md` and ask me.
  Don't pick one silently.
- **Stop. Show the resolved list (brand → company → domain) and the estimated credits. Wait for OK.**

## 3. Find people (Clay)
- People search at each company's domain for the title tiers in `config.yaml`, highest tier first.
- Up to `max_contacts_per_brand` people per brand. Founder/CEO only if no tier-1/2 person is found.
- Enrich the chosen people for work email (+ provider verification status), LinkedIn URL and public
  business phone. Save every response in `raw/`.

## 4. Company channels (when no individual is found)
Check the brand's own website (contact, wholesale, partners, "become a retailer" pages) for a
partnership / wholesale / distribution / BD / marketplace email, or a business inquiry form.
Record the page URL as the source.

## 5. Map, process, summarise
Write `run.json`, run `python scripts/process_run.py research/<search_id>/run.json`, summarise as in
`CLAUDE.md`.
