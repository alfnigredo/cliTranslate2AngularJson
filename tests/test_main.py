"""Tests for cliTranslate2AngularJson main module."""
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

# Ensure the project root is importable
PROJECT_ROOT = Path(__file__).parent.parent
FIXTURES = PROJECT_ROOT / "tests" / "fixtures"

sys.path.insert(0, str(PROJECT_ROOT))
from main import extract_translations, get_input, normalize_input, warn_on_unmatched


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def read_fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def run_cli(content: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["uv", "run", "main.py"],
        input=content,
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
    )


# ---------------------------------------------------------------------------
# T-03 — normalize_input
# ---------------------------------------------------------------------------

class TestNormalizeInput:
    def test_collapses_split_error_tag(self):
        raw = "[ERROR\n    ]"
        result = normalize_input(raw)
        assert "[ERROR]" in result
        assert "\n" not in result

    def test_leaves_normal_text_unchanged(self):
        text = "No ERROR here, just plain text."
        assert normalize_input(text) == text

    def test_multiline_bracket_fixture(self):
        raw = read_fixture("multiline_bracket.txt")
        normalized = normalize_input(raw)
        assert "[ERROR]" in normalized
        assert "[ERROR\n" not in normalized

    def test_basic_input_normalized(self):
        raw = read_fixture("basic_input.txt")
        normalized = normalize_input(raw)
        assert normalized.count("[ERROR]") == 2


# ---------------------------------------------------------------------------
# T-04 — extract_translations
# ---------------------------------------------------------------------------

class TestExtractTranslations:
    def test_basic_two_entries(self):
        normalized = normalize_input(read_fixture("basic_input.txt"))
        result = extract_translations(normalized)
        assert len(result) == 2
        assert result["2934752752934188277"] == "Asegúrate de estar en la sección de la plataforma."
        assert result["3698279973746095787"] == "Copia el ID y pégalo en el campo correspondiente."

    def test_angular_tags_preserved(self):
        normalized = normalize_input(read_fixture("angular_tags.txt"))
        result = extract_translations(normalized)
        assert "2934752752934188277" in result
        assert "{$START_TAG_STRONG}" in result["2934752752934188277"]
        assert "{$CLOSE_TAG_STRONG}" in result["2934752752934188277"]

    def test_label_suffix_discarded(self):
        normalized = normalize_input(read_fixture("label_suffix.txt"))
        result = extract_translations(normalized)
        assert "463621128036426935" in result
        assert result["463621128036426935"] == "Secret"

    def test_duplicate_id_last_wins(self):
        normalized = normalize_input(read_fixture("duplicate_id.txt"))
        result = extract_translations(normalized)
        assert len(result) == 1
        assert result["1111111111111111111"] == "Second occurrence text."

    def test_empty_input_returns_empty_dict(self):
        result = extract_translations("")
        assert result == {}

    def test_no_translations_returns_empty_dict(self):
        normalized = normalize_input(read_fixture("no_translations.txt"))
        result = extract_translations(normalized)
        assert result == {}

    def test_malformed_line_returns_empty_dict(self):
        normalized = normalize_input(read_fixture("malformed_line.txt"))
        result = extract_translations(normalized)
        assert result == {}

    def test_multiline_bracket_single_entry(self):
        normalized = normalize_input(read_fixture("multiline_bracket.txt"))
        result = extract_translations(normalized)
        assert len(result) == 1
        assert result["9999999999999999999"] == "Some translation text."


# ---------------------------------------------------------------------------
# T-05 — warn_on_unmatched
# ---------------------------------------------------------------------------

class TestWarnOnUnmatched:
    def test_no_warning_when_all_matched(self, capsys):
        normalized = normalize_input(read_fixture("basic_input.txt"))
        translations = extract_translations(normalized)
        warn_on_unmatched(normalized, translations)
        captured = capsys.readouterr()
        assert captured.err == ""

    def test_warning_when_malformed(self, capsys):
        normalized = normalize_input(read_fixture("malformed_line.txt"))
        translations = extract_translations(normalized)
        # malformed line has 1 occurrence but 0 matches → should warn
        warn_on_unmatched(normalized, translations)
        captured = capsys.readouterr()
        assert "WARNING" in captured.err or "warning" in captured.err.lower() or captured.err != ""

    def test_no_exception_on_empty(self, capsys):
        warn_on_unmatched("", {})
        captured = capsys.readouterr()
        assert captured.err == ""


# ---------------------------------------------------------------------------
# T-07 — empty stdin → {}
# ---------------------------------------------------------------------------

class TestEmptyStdin:
    def test_empty_file_produces_empty_json(self):
        content = read_fixture("empty.txt")
        result = run_cli(content)
        assert result.returncode == 0
        assert json.loads(result.stdout) == {}


# ---------------------------------------------------------------------------
# T-08 — non-matching input → {}
# ---------------------------------------------------------------------------

class TestNonMatchingInput:
    def test_no_translations_produces_empty_json(self):
        content = read_fixture("no_translations.txt")
        result = run_cli(content)
        assert result.returncode == 0
        assert json.loads(result.stdout) == {}


# ---------------------------------------------------------------------------
# T-09 — ensure_ascii=False (literal Spanish chars)
# ---------------------------------------------------------------------------

class TestEnsureAscii:
    def test_spanish_chars_not_escaped(self):
        content = read_fixture("basic_input.txt")
        result = run_cli(content)
        assert result.returncode == 0
        # If ensure_ascii=True were used, these would be \\uXXXX sequences
        assert "Asegúrate" in result.stdout
        assert "pégalo" in result.stdout

    def test_output_is_valid_json(self):
        content = read_fixture("basic_input.txt")
        result = run_cli(content)
        assert result.returncode == 0
        parsed = json.loads(result.stdout)
        assert isinstance(parsed, dict)


# ---------------------------------------------------------------------------
# T-10 — End-to-end integration tests (subprocess)
# ---------------------------------------------------------------------------

class TestEndToEnd:
    def test_basic_input_full_output(self):
        content = read_fixture("basic_input.txt")
        result = run_cli(content)
        assert result.returncode == 0
        parsed = json.loads(result.stdout)
        assert len(parsed) == 2
        assert parsed["2934752752934188277"] == "Asegúrate de estar en la sección de la plataforma."
        assert parsed["3698279973746095787"] == "Copia el ID y pégalo en el campo correspondiente."

    def test_angular_tags_end_to_end(self):
        content = read_fixture("angular_tags.txt")
        result = run_cli(content)
        assert result.returncode == 0
        parsed = json.loads(result.stdout)
        assert "{$START_TAG_STRONG}" in parsed["2934752752934188277"]
        assert "{$CLOSE_TAG_STRONG}" in parsed["2934752752934188277"]

    def test_label_suffix_end_to_end(self):
        content = read_fixture("label_suffix.txt")
        result = run_cli(content)
        assert result.returncode == 0
        parsed = json.loads(result.stdout)
        assert parsed["463621128036426935"] == "Secret"

    def test_duplicate_last_wins_end_to_end(self):
        content = read_fixture("duplicate_id.txt")
        result = run_cli(content)
        assert result.returncode == 0
        parsed = json.loads(result.stdout)
        assert len(parsed) == 1
        assert parsed["1111111111111111111"] == "Second occurrence text."

    def test_malformed_exits_zero_but_warns(self):
        content = read_fixture("malformed_line.txt")
        result = run_cli(content)
        assert result.returncode == 0
        parsed = json.loads(result.stdout)
        assert parsed == {}
        # Malformed line triggers a warning to stderr
        assert result.stderr != ""


# ---------------------------------------------------------------------------
# TestGetInput — get_input() unit tests
# ---------------------------------------------------------------------------

class TestGetInput:
    def test_file_mode_reads_file(self, tmp_path, monkeypatch):
        """File arg provided → reads file content and returns it."""
        test_file = tmp_path / "errors.txt"
        test_file.write_text("some angular error content", encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["main.py", str(test_file)])
        result = get_input()
        assert result == "some angular error content"

    def test_file_mode_missing_file_exits_1(self, monkeypatch):
        """File arg points to non-existent file → sys.exit(1)."""
        monkeypatch.setattr(sys, "argv", ["main.py", "/nonexistent/path/errors.txt"])
        with pytest.raises(SystemExit) as exc_info:
            get_input()
        assert exc_info.value.code == 1

    def test_pipe_mode_reads_stdin_silently(self, monkeypatch, capsys):
        """No file arg + stdin is not a tty → reads stdin without printing prompt."""
        fake_stdin = io.StringIO("piped content here")
        fake_stdin.isatty = lambda: False
        monkeypatch.setattr(sys, "argv", ["main.py"])
        monkeypatch.setattr(sys, "stdin", fake_stdin)
        result = get_input()
        assert result == "piped content here"
        captured = capsys.readouterr()
        assert captured.err == ""

    def test_interactive_mode_prints_prompt(self, monkeypatch, capsys):
        """No file arg + stdin is a tty → prints prompt to stderr and reads stdin."""
        fake_stdin = io.StringIO("pasted content")
        fake_stdin.isatty = lambda: True
        monkeypatch.setattr(sys, "argv", ["main.py"])
        monkeypatch.setattr(sys, "stdin", fake_stdin)
        result = get_input()
        assert result == "pasted content"
        captured = capsys.readouterr()
        assert "Paste" in captured.err
        assert "Ctrl+D" in captured.err

    def test_interactive_mode_empty_input(self, monkeypatch, capsys):
        """No file arg + stdin is a tty + empty input → returns empty string."""
        fake_stdin = io.StringIO("")
        fake_stdin.isatty = lambda: True
        monkeypatch.setattr(sys, "argv", ["main.py"])
        monkeypatch.setattr(sys, "stdin", fake_stdin)
        result = get_input()
        assert result == ""
