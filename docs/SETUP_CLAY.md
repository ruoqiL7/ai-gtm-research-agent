# Stage 0: Connect Claude Code to Clay

Goal: get one real Clay response on your machine so the pipeline can be built against Clay's
actual output format instead of a guess.

Source: Clay University, "Clay API & CLI" (https://university.clay.com/docs/clay-api-cli).

## Requirements

- A paid Claude plan (Pro, Max, Team or Enterprise) for Claude Code.
- Editor or Admin access in your Clay workspace. The developer platform works on all Clay plans,
  including free and trial.
- **Windows:** the Clay CLI needs WSL. In an admin PowerShell run `wsl --install`, restart, open
  "Ubuntu", and do every step below inside Ubuntu. **Mac:** use the normal Terminal.
- Python 3.10+.

## 1. Install Claude Code (skip if installed)

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

## 2. Install the Clay plugin inside Claude Code

Open a terminal in this project folder and start Claude Code:

```bash
cd marketplace-lead-agent
claude
```

Then type these inside Claude Code, one at a time. If you paste them, check that `--` didn't
turn into a long dash; retype the hyphens if it did.

```
/plugin marketplace add clay-run/agent-plugins
/plugin install clay@clay-plugins
/clay:setup
```

`/clay:setup` opens a browser window: sign in to Clay and authorize your workspace. Sign-in links
expire after about 5 minutes, so finish it right away.

## 3. Check the connection

In a normal terminal (not inside Claude Code):

```bash
clay whoami
mkdir -p research/stage0 && clay --help > research/stage0/clay_help.txt
```

## 4. One tiny live test (uses very few credits)

Inside Claude Code, paste:

```
Using the Clay CLI, do a company search for the brand "<brand name>" (domain <brand-domain.com>) and a people
search at that company for one person whose title contains "e-commerce" or "marketplace".
Limit each search to 1 result. Before running, tell me what commands you will run and what
they cost, and wait for my OK. Save the raw JSON responses unchanged to
research/stage0/raw_company.json and research/stage0/raw_people.json.
```

## 5. Send me these files

- `research/stage0/clay_help.txt`
- `research/stage0/raw_company.json`
- `research/stage0/raw_people.json`

The raw files hold a real person's public work details. You can replace the name and email with
"REDACTED" before sending. I only need the field names and structure.

## Troubleshooting

- `clay: command not found` → restart the terminal; on Windows make sure you're inside Ubuntu (WSL).
- Search returns HTTP 402 → you hit your plan's search limit (Free: 100 searches per 30 days).
- Plugin commands not recognized → update Claude Code, then retry `/plugin marketplace add ...`.
