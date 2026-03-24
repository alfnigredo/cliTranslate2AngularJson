# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project does

CLI tool that receives Angular build translation error output (from `ng build`), parses it to extract numeric translation IDs and their source text, deduplicates IDs, and outputs the entries ready to be inserted into an Angular JSON translation file (`messages.*.xlf` or similar).

**Input example:**
```
✘ [ERROR] No translation found for "2934752752934188277" ("Asegúrate de estar en la sección de {$START_TAG_STRONG}Live credentials{$CLOSE_TAG_STRONG}.").
✘ [ERROR] No translation found for "463621128036426935" ("Secret" - "label-paypal-secret").
```

**Output:** cleaned entries with numeric ID + text, deduplicated, ready for the translation JSON.

## Commands

```bash
# Run
uv run

# Install dependencies (when added)
uv add <package>
```

## Stack

- Python 3.12 (enforced via `.python-version`)
- `uv` as package/runtime manager (no pip, no venv manually)
- No dependencies currently (`dependencies = []` in `pyproject.toml`)
- Entry point: `main.py` → `main()`
