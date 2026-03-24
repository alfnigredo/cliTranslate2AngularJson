import argparse
import json
import re
import sys

PATTERN = re.compile(
    r'No translation found for "(\d+)" \("([^"]+)"(?:\s*-\s*"[^"]+")?.*?\)\.'
)


def normalize_input(text: str) -> str:
    """Collapse split [ERROR\\n    ] tags into [ERROR]."""
    return re.sub(r'\[ERROR\s*\n\s*\]', '[ERROR]', text)


def extract_translations(text: str) -> dict[str, str]:
    """Extract {id: translation_text} pairs from normalized CLI output.

    - Angular interpolation tags (e.g. {$START_TAG_STRONG}) are preserved as-is.
    - Label suffixes (e.g. - "label-paypal-secret") are discarded.
    - For duplicate IDs, the last occurrence wins.
    """
    matches = PATTERN.findall(text)
    result: dict[str, str] = {}
    for translation_id, translation_text in matches:
        result[translation_id] = translation_text
    return result


def warn_on_unmatched(text: str, translations: dict) -> None:
    """Write a warning to stderr for each occurrence that could not be parsed."""
    occurrences = text.count("No translation found for")
    matched = len(translations)
    if occurrences > matched:
        unmatched = occurrences - matched
        print(
            f"WARNING: {unmatched} occurrence(s) of 'No translation found for' "
            "could not be parsed and were skipped.",
            file=sys.stderr,
        )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Parse Angular build translation errors and output entries "
            "ready to insert into an Angular JSON translation file."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  # Pipe mode — feed output from ng build directly:\n"
            "  ng build 2>&1 | uv run main.py\n"
            "\n"
            "  # File mode — pass a saved log file:\n"
            "  uv run main.py errors.txt\n"
            "\n"
            "  # Interactive mode — paste and press Ctrl+D when done:\n"
            "  uv run main.py\n"
        ),
    )
    parser.add_argument(
        "file",
        nargs="?",
        default=None,
        help="Path to a file containing Angular build error output (optional).",
    )
    return parser.parse_args()


def get_input() -> str:
    args = _parse_args()
    if args.file is not None:
        try:
            with open(args.file, encoding="utf-8") as fh:
                return fh.read()
        except FileNotFoundError:
            print(f"Error: file not found: {args.file}", file=sys.stderr)
            sys.exit(1)
    elif not sys.stdin.isatty():
        return sys.stdin.read()
    else:
        print(
            "Paste Angular build error output below. Press Ctrl+D when done:\n",
            file=sys.stderr,
        )
        return sys.stdin.read()


def main() -> None:
    text = get_input()
    normalized = normalize_input(text)
    translations = extract_translations(normalized)
    warn_on_unmatched(normalized, translations)
    print(json.dumps(translations, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
