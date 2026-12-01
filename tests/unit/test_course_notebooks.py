"""Course notebooks must carry steps and commented code, while the theory stays in ``LESSON.md``.

Each topic directory under ``course/`` holds a lesson, an exercise notebook and a solution
notebook. These tests define "done" for the notebooks: they report notebook cells that duplicate
the lesson, one notebook at a time. Fenced content of markdown cells is not scanned, because
lesson-mandated verbatim strings live there. Verbatim prose fragments shorter than 40
characters are not scanned. Cell numbers in the messages count ``# COMMAND ----------``
separators from the top of the file, starting at 1.
"""

import difflib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = "databricks_notebook_source.py"
SOLUTION = "solution.py"

CELL_SEPARATOR = re.compile(r"^# COMMAND ----------\s*$", re.MULTILINE)
MAGIC_PREFIX = re.compile(r"^#\s*MAGIC\s?")
HEADING = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
FENCE_OPEN = re.compile("^(```|~~~)")
LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
CELL_TITLE = re.compile(r"^# DBTITLE \d,\s*\S")
THEORY_HEADING = re.compile(
    r"^(learning goals|before you start|check your work|lesson\b|.*\brecap\b|.*cheatsheet)", re.IGNORECASE
)
LESSON_EXERCISE = re.compile(r"\*\*(Exercise \d+[^*]*)\*\*")

SHARED_HEADINGS = {"Deliverable", "Cleanup"}
MIN_UNIT = 40
MAX_CELL_PROSE = 600
SIMILARITY = 0.8
QUOTE_LIMIT = 140


def norm(text):
    """Collapse all whitespace to single spaces."""
    return " ".join(text.split())


def split_fences(text):
    """Return the prose outside fenced code blocks, and the fence marker left open at the end, or None."""
    prose = []
    fence = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence):
                fence = None
        elif FENCE_OPEN.match(stripped):
            fence = stripped[0]
        else:
            prose.append(line)
    return "\n".join(prose), fence


def strip_fences(text):
    """Drop fenced code blocks so that only prose remains."""
    return split_fences(text)[0]


def units(prose):
    """Split prose into normed sentences of at least MIN_UNIT characters."""
    found = []
    for line in prose.splitlines():
        text = norm(LIST_MARKER.sub("", line, count=1).replace("|", " "))
        found.extend(piece for piece in SENTENCE_END.split(text) if len(piece) >= MIN_UNIT)
    return found


def headings(prose):
    """Return the normed text of each Markdown heading in the prose."""
    return [norm(match.group(1)) for match in HEADING.finditer(prose)]


def cell_kind(body):
    """Classify a cell body as "markdown", "code" or "empty"."""
    content = [line for line in body.splitlines() if line.strip() and not line.strip().startswith("# DBTITLE")]
    if not content:
        return "empty"
    if all(line.startswith("# MAGIC") for line in content):
        first_payload = MAGIC_PREFIX.sub("", content[0])
        return "markdown" if first_payload.startswith("%md") else "code"
    return "code"


def markdown_text(body):
    """Return the Markdown content of a ``# MAGIC %md`` cell, whether or not text follows ``%md``."""
    lines = [MAGIC_PREFIX.sub("", line) for line in body.splitlines() if line.startswith("# MAGIC")]
    return "\n".join(lines).removeprefix("%md").lstrip()


def parse_cells(source):
    """Split notebook source into ``(index, kind, text)`` cells, numbered from 1 after the file header.

    ``text`` is the Markdown of a markdown cell and the raw body of a code cell.
    """
    cells = []
    for index, body in enumerate(CELL_SEPARATOR.split(source)[1:], start=1):
        kind = cell_kind(body)
        cells.append((index, kind, markdown_text(body) if kind == "markdown" else body))
    return cells


def markdown_cells(cells):
    """Return the ``(index, text)`` of each markdown cell."""
    return [(index, text) for index, kind, text in cells if kind == "markdown"]


def similarity_to_lesson(unit, lesson_units):
    """Return the similarity of `unit` to its closest lesson sentence, or 0.0 when none comes close."""
    best = 0.0
    for other in lesson_units:
        # A ratio of SIMILARITY is impossible outside this length window, so this only skips work.
        if not 0.66 * len(unit) <= len(other) <= 1.5 * len(unit):
            continue
        matcher = difflib.SequenceMatcher(None, unit, other, autojunk=False)
        if matcher.quick_ratio() >= SIMILARITY:
            best = max(best, matcher.ratio())
    return best


def quote(text):
    """Shorten text so a violation message stays readable."""
    return text if len(text) <= QUOTE_LIMIT else f"{text[:QUOTE_LIMIT]}..."


def check_copied_theory(cells, lesson_units, lesson_prose, lesson_title):
    """[G1] No notebook sentence repeats or closely rewords a lesson sentence (`lesson_prose` is normed)."""
    violations = []
    for position, (index, text) in enumerate(markdown_cells(cells)):
        prose = strip_fences(text)
        # Only a first heading equal to the lesson title is exempt; G3 exempts the same heading.
        if position == 0 and (title := HEADING.search(prose)) and norm(title.group(1)) == lesson_title:
            prose = prose[: title.start()] + prose[title.end() :]
        for unit in units(prose):
            if unit in lesson_prose:
                violations.append(f"[G1] cell {index}: copied from the lesson: {quote(unit)!r}")
                continue
            similarity = similarity_to_lesson(unit, lesson_units)
            if similarity >= SIMILARITY:
                violations.append(
                    f"[G1] cell {index}: near-duplicate of a lesson sentence ({similarity:.2f}): {quote(unit)!r}"
                )
    return violations


def check_minimal_cells(cells):
    """[G2] Each markdown cell carries at most MAX_CELL_PROSE characters of prose."""
    violations = []
    for index, text in markdown_cells(cells):
        prose = norm(strip_fences(text))
        if len(prose) > MAX_CELL_PROSE:
            violations.append(
                f"[G2] cell {index}: {len(prose)} characters of prose, limit {MAX_CELL_PROSE}: {quote(prose)!r}"
            )
    return violations


def check_theory_headings(cells, lesson_headings, lesson_title):
    """[G3] Markdown headings do not recreate the sections of the lesson."""
    violations = []
    for position, (index, text) in enumerate(markdown_cells(cells)):
        for offset, heading in enumerate(headings(strip_fences(text))):
            # Only a first heading equal to the lesson title is exempt.
            if (position == offset == 0 and heading == lesson_title) or heading in SHARED_HEADINGS:
                continue
            if heading in lesson_headings:
                violations.append(f"[G3] cell {index}: heading {quote(heading)!r} repeats a lesson heading")
            elif THEORY_HEADING.match(heading):
                violations.append(f"[G3] cell {index}: heading {quote(heading)!r} is a theory section")
    return violations


def check_code_comments(cells, lesson_units, lesson_exercises):
    """[G1] Code-cell comment lines and ``# DBTITLE`` titles do not carry lesson sentences.

    Exercise names are exempt: [G5] requires the notebook to name them.
    """
    violations = []
    for index, kind, text in cells:
        if kind != "code":
            continue
        lines = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                lines.append(re.sub(r"^#\s*(?:DBTITLE \d,\s*)?", "", stripped))
        for unit in units("\n".join(lines)):
            if any(unit in name for name in lesson_exercises):
                continue
            similarity = similarity_to_lesson(unit, lesson_units)
            if similarity >= SIMILARITY:
                violations.append(
                    f"[G1] cell {index}: near-duplicate of a lesson sentence in a comment ({similarity:.2f}): {quote(unit)!r}"
                )
    return violations


def check_cell_titles(cells):
    """[G4] Every code cell has a ``# DBTITLE <n>,<title>`` line, and Databricks only reads it as the first non-blank line."""
    violations = []
    for index, kind, body in cells:
        if kind != "code":
            continue
        first = next(line for line in body.splitlines() if line.strip())
        if not CELL_TITLE.match(first):
            violations.append(
                f"[G4] cell {index}: code cell without a `# DBTITLE <n>,<title>` line as its first non-blank line: {quote(first)!r}"
            )
    return violations


def check_exercise_references(source, lesson_exercises):
    """[G5] Every exercise the lesson names in bold is named in the exercise notebook."""
    return [
        f"[G5] lesson exercise {quote(name)!r} is not named in the notebook"
        for name in lesson_exercises
        if name not in source
    ]


def check_unclosed_fences(cells):
    """[G6] Every code fence in a markdown cell is closed, so that no prose hides from the other checks."""
    violations = []
    for index, text in markdown_cells(cells):
        _, open_fence = split_fences(text)
        if open_fence:
            violations.append(f"[G6] cell {index}: unclosed code fence")
    return violations


def check_file_header(source, lesson_units, lesson_title):
    """[G1] The comment block before the first ``# COMMAND ----------`` does not carry lesson text.

    A header line that mirrors the lesson title is exempt, like the notebook title.
    """
    header = CELL_SEPARATOR.split(source)[0]
    lines = [re.sub(r"^#+\s*", "", line.strip()) for line in header.splitlines() if line.strip().startswith("#")]
    violations = []
    for unit in units("\n".join(lines)):
        if similarity_to_lesson(unit, [lesson_title]) >= SIMILARITY:
            continue
        similarity = similarity_to_lesson(unit, lesson_units)
        if similarity >= SIMILARITY:
            violations.append(
                f"[G1] header comment: near-duplicate of a lesson sentence ({similarity:.2f}): {quote(unit)!r}"
            )
    return violations


def check_notebook(source, lesson_text, *, is_exercise):
    """Return every violation of the notebook contract found in the notebook source."""
    cells = parse_cells(source)
    prose = strip_fences(lesson_text)
    lesson_units = units(prose)
    lesson_title = next(iter(headings(prose)), "")
    violations = [
        *check_copied_theory(cells, lesson_units, norm(prose), lesson_title),
        *check_minimal_cells(cells),
        *check_theory_headings(cells, frozenset(headings(prose)), lesson_title),
        *check_cell_titles(cells),
        *check_code_comments(cells, lesson_units, LESSON_EXERCISE.findall(lesson_text)),
    ]
    violations.extend(check_file_header(source, lesson_units, lesson_title))
    if is_exercise:
        violations.extend(check_exercise_references(source, LESSON_EXERCISE.findall(lesson_text)))
    violations.extend(check_unclosed_fences(cells))
    return violations


def notebook_paths():
    """Return the exercise and solution notebook of every topic, in topic order."""
    lessons = sorted((ROOT / "course").glob("*/LESSON.md"))
    assert lessons, f"no topic found under {ROOT / 'course'}"
    return [lesson.parent / name for lesson in lessons for name in (EXERCISE, SOLUTION)]


@pytest.mark.parametrize("notebook", notebook_paths(), ids=lambda path: f"{path.parent.name}/{path.name}")
def test_notebook_keeps_theory_in_the_lesson(notebook):
    lesson = notebook.parent.joinpath("LESSON.md").read_text(encoding="utf-8")
    violations = check_notebook(notebook.read_text(encoding="utf-8"), lesson, is_exercise=notebook.name == EXERCISE)
    assert not violations, "\n".join(violations)
