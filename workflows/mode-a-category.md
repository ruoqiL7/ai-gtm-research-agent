# Workflow: Mode A (category → brands → contacts)

Example requests:
- "Find 30 consumer electronics brands that could sell on Target Marketplace, with their
  e-commerce or marketplace partnership contacts."
- "帮我找适合 Home Depot 的户外家具品牌，并找到他们的 BD 联系人。"

## 1. Define
Write `research/<search_id>/task.json` with: mode `category`, marketplace (free text or null),
categories, product keywords, target titles (default: the tiers in `config.yaml`), result_count
(capped by `config.yaml`), extra requirements. Validate it:
```bash
python -c "import json,sys; sys.path.insert(0,'scripts'); from lead_agent.schema import SearchTask; SearchTask.model_validate(json.load(open('research/<search_id>/task.json'))); print('task ok')"
```

## 2. Source: find candidate brands
- Use Clay company search with filters that fit the category (industry, keywords, headcount).
  Pull roughly 1.5× the requested count, so weak fits can be dropped.
- For each candidate, check against "Our ideal brand" / "Not a fit" in `context/business-profile.md`.
  Confirm from its own website: official site, main products, brand owner vs retailer/distributor,
  publicly documented sales channels.
- Write the shortlist to `notes.md`: brand | website | category | entity type | why it fits | source.
- **Stop. Show me the shortlist and the estimated enrichment cost. Wait for OK.**

## 3. Enrich: contacts for approved brands
Follow steps 2–4 of `workflows/mode-b-brand.md` for the approved brands.

## 4. Map, process, summarise
Write `run.json`, run `python scripts/process_run.py research/<search_id>/run.json`, then summarise as
described in `CLAUDE.md`.
