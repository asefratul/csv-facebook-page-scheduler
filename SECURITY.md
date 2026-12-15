# Security policy

## Reporting a vulnerability

Please do **not** open a public issue. Use GitHub's private reporting:
[Report a vulnerability](https://github.com/asefratul/csv-facebook-page-scheduler/security/advisories/new).
You should get a reply within about a week.

## What to protect when you use this project

- Facebook Page tokens, `ANTHROPIC_API_KEY` and Telegram tokens belong only in GitHub **secrets**, never in `content.csv`, `config.json`, issues or commits.
- If a token leaks, revoke it at once (reset the Meta App Secret and generate a new Page token; rotate the Anthropic and Telegram keys).
- The optional AI workflows act only on commands from the repository owner and treat comment text as data; keep those checks if you modify the workflows.

Only the latest version on the default branch is supported.
