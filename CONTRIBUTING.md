# Contributing

Thanks for helping. Small, focused pull requests are easiest to review.

## Setup
```bash
pip install requests          # publisher
pip install -r requirements-generator.txt   # only for the optional AI layer / card rendering
python -m unittest discover -s tests -q
DRY_RUN=true python publish.py              # no network, nothing is posted
```

## Guidelines
- Never commit secrets, real page ids, tokens or private content. `content.csv` and `content-plan.csv` ship empty.
- Keep the project generic: no brand-specific copy, language or data. Brand settings live in `config.json`.
- Add or update tests for behaviour changes (`tests/`), and update the README when setup or commands change.
- The optional AI workflows live in `optional-workflows/` and must stay inactive in this repo.
- Commands in workflows must read user-provided text only through environment variables, never interpolate it into shell.

## Reporting issues
Use the issue templates. Remove tokens and private text from logs first. Security problems: see [SECURITY.md](SECURITY.md).
