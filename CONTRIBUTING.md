# Contributing to CryptoMind

Thank you for your interest in contributing. CryptoMind is a community project and all contributions are welcome — whether you're fixing a bug, improving documentation, or suggesting a new feature.

---

## Ways to Contribute

- **Bug reports** — Found something broken? Open an issue.
- **Bug fixes** — Submit a pull request with a fix.
- **Documentation** — Improve setup guides, add examples, fix typos.
- **New features** — Discuss in an issue first before building.
- **Testing** — Test on different setups and report your findings.
- **Knowledge base sources** — Suggest high-quality trading resources to add to the scraper.

---

## Before You Start

1. Check [existing issues](https://github.com/Jigyasu01/cryptomind/issues) to avoid duplicating work
2. For significant changes, open an issue first to discuss the approach
3. For small fixes (typos, minor bugs), go ahead and submit a PR directly

---

## Development Setup

```bash
git clone https://github.com/Jigyasu01/cryptomind.git
cd cryptomind
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Fill in your API keys in .env
python config.py  # Verify setup
```

---

## Pull Request Process

1. **Fork** the repository
2. **Create a branch** from `main`:
   ```bash
   git checkout -b fix/your-fix-name
   # or
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes** — keep them focused and minimal
4. **Test your changes** — run `python config.py` and `python core/backtester.py` to verify nothing is broken
5. **Write a clear commit message** describing what changed and why
6. **Submit a pull request** with:
   - What the change does
   - Why it's needed
   - How you tested it

---

## Code Style

- Follow existing code style — each file has a consistent pattern
- Add comments for non-obvious logic
- Keep functions focused — one function, one job
- All new config values must go in `.env.example` with a comment explaining them
- Never hardcode API keys, currency symbols, or capital amounts — use config variables

---

## What We Will Not Merge

- Changes that hardcode personal values (currency, capital, tax rates)
- Changes that remove the human-approval requirement for trades
- Untested changes to the execution engine or circuit breaker
- Features that significantly increase running costs without clear benefit
- Any code that transmits user data to external services beyond what is already declared

---

## Reporting Security Issues

Do not open a public issue for security vulnerabilities. Email the maintainer directly. We take security seriously — API key exposure, withdrawal permission risks, and similar issues will be addressed immediately.

---

## Code of Conduct

Be respectful. This project was built by a non-developer learning in public. All skill levels are welcome. Constructive feedback is always appreciated; dismissive or condescending comments are not.

---

## Questions?

Open a [GitHub Discussion](https://github.com/Jigyasu01/cryptomind/discussions) for general questions, ideas, or anything that doesn't fit as a bug report or feature request.
