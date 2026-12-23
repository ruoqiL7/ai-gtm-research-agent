# Workflow: outreach drafts (optional)

Only after `process_run.py` has run. Draft emails for contacts where `relevant` is true and
`email_verification_status` is one of:

| Status | Draft? | `status` column in the outreach file |
|---|---|---|
| Provider Verified | Yes | `Draft` |
| Published on Official Website | Yes | `Draft` |
| Unverified | Yes | `Draft - verify email before sending` |
| Needs Manual Review / Conflicting Information | No | list as "not drafted" with the reason from `issues` |
| Not Found | No | list as "not drafted" |

Also draft for company channels that have an email address. Put the contact's
`email_verification_status` in the outreach file so I can sort by it. Never change an email address
or present an Unverified email as verified.

Read every file in `context/`. For each email:
- Under 120 words (English) / about 200 characters (Chinese), plain text, one ask (a 15-minute call).
- Mention the brand's actual category and a product taken from the brand record, the marketplace
  (if the search had one), and how our platform helps (from `website-copy.md` / `proof-and-offer.md`).
- Use case studies only as written in `case-studies.md`.
- Never claim the marketplace approved or invited the brand; say the marketplace "is expanding
  the category" only if the request said so.
- Signature from `business-profile.md` with company address and an opt-out line
  ("If this isn't relevant, just reply and I won't follow up.").
- If a `[placeholder]` from `context/` would end up in an email, stop and ask me to fill it in.

## Language rule

Decide the language from where the **brand's operating company is headquartered**, using a source
(company website "About" page, imprint/legal page, privacy policy, trademark owner, or Clay company
data). Record it as `company_hq_country` and `hq_source` in the outreach file.

| Company HQ | Email language |
|---|---|
| United States | English only |
| Mainland China, Hong Kong, Taiwan | Bilingual: Chinese first, then the same message in English below it |
| Any other country | English only |
| Unknown / no source | English only, and note "HQ country not confirmed" |

For bilingual emails:
- Chinese version: Simplified Chinese for mainland China; Traditional Chinese for Hong Kong / Taiwan.
- Write the Chinese natively (business-appropriate, 您 form), not a word-for-word translation.
  Both versions must say the same thing: same facts, same ask, nothing added in one language.
- Subject line: Chinese and English together, e.g. `Target 平台合作机会 | Target marketplace opportunity`.
- Separate the two versions with a line `———— English ————`.
- Keep the opt-out line in both languages.
- A Chinese brand's US subsidiary (e.g. "XX Technology Inc." owned by a Shenzhen company) counts as
  a Chinese company, if a source shows the ownership. If ownership isn't shown, use English only
  and note it.

## Output

Save to `output/<search_id>_outreach.csv` with columns:
brand, contact_name, contact_title, email, email_verification_status, company_hq_country,
hq_source, language (`en` or `zh+en`), subject, body, status, notes.

Then build the Excel workbook (email drafts plus contacts, brands, channels and summary, one sheet
each):
```bash
python scripts/export_excel.py <search_id>
```
and tell me the path to `output/<search_id>_leads.xlsx`.

**Never send email or create a campaign.** I review and send from my own inbox.
