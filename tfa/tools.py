"""Read-only tools the agent can call. Every result is plain text with a size cap: a small model
on a laptop CPU reads slowly, and a long tool result costs minutes on the next step."""

import ast
import inspect
import re
from collections import Counter
from pathlib import Path

from tfa import testnames
from tfa.case import Case
from tfa.parsers import logs

CAP = 2500  # characters per tool result
CLIENT = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}:\d+\b")  # 127.0.0.1:44500


def _cap(text: str, limit: int = CAP) -> str:
    return text if len(text) <= limit else text[:limit] + f"\n...(cut, {len(text) - limit} more characters)"


def _test_key(test_id: str) -> str:
    """'tests.x::test_y[chromium]' and 'tests.x::test_y' are the same test."""
    return re.sub(r"\[.*\]$", "", test_id)


class Tools:
    def __init__(self, case: Case, memory=None):
        self.case = case
        self.memory = memory  # tfa.memory.Memory, or None when the agent runs without history

    # ---- what the model sees: name, description, parameters ---------------------------------
    SPECS = [
        ("finish", "Call this when you have enough evidence to decide. You will then be asked for your answer.", {}),
        ("get_rerun_result", "Whether each failed test failed again when it was rerun once, right after the run. "
         "Failing again points to a consistent cause; passing on rerun points to an intermittent one.", {}),
        ("list_changed_files", "Files changed in this run (like a commit), with lines added and removed.", {}),
        ("get_diff", "The full diff of this run's changes. Not every change is related to the failure.",
         {"path": ("string", "optional: only the diff for this file", False)}),
        ("get_test_source", "Source code of a failing test, plus the helper functions in its file that it calls.",
         {"test": ("string", "the test name as shown in the failures list", True)}),
        ("read_source", "Read a file from the tested code (test code and app code), by its path as the "
         "diff or the failures name it. "
         "Give a function or class name to read just that part.",
         {"path": ("string", "a path from the diff or a stack trace, e.g. src/cart.py or tests/test_cart.py", True),
          "symbol": ("string", "optional: function or class name", False)}),
        ("search_logs", "Lines containing some text, from the test log or the application log, with counts.",
         {"text": ("string", "text to look for, not a regex", True),
          "log": ("string", "'app' or 'test'", True)}),
        ("get_page_dump", "What the browser page showed when a failed test failed: its URL, visible text "
         "and visible form fields. Shows what was on screen, e.g. that no error message appeared.",
         {"test": ("string", "the test name as shown in the failures list", True)}),
        ("get_app_log_summary", "HTTP status counts, requests that got a server error, and exceptions in the "
         "application log.", {}),
        ("search_history", "Resolved past failures that look most like this run, with a similarity score "
         "(0 to 1) and what they have in common. Low scores are probably unrelated.", {}),
    ]
    MEMORY_TOOLS = {"search_history"}

    @classmethod
    def schemas(cls, with_memory: bool = False) -> list[dict]:
        out = []
        for name, desc, params in cls.SPECS:
            if name in cls.MEMORY_TOOLS and not with_memory:
                continue
            props = {k: {"type": t, "description": d} for k, (t, d, _) in params.items()}
            req = [k for k, (_, _, r) in params.items() if r]
            out.append({"type": "function", "function": {"name": name, "description": desc,
                        "parameters": {"type": "object", "properties": props, "required": req}}})
        return out

    def call(self, name: str, args: dict) -> str:
        fn = getattr(self, "t_" + name, None)
        if fn is None or not isinstance(args, dict):
            return f"error: no tool named {name!r}" if fn is None else "error: arguments must be an object"
        # Small models often add arguments a tool doesn't take; ignore those instead of failing.
        accepted = set(inspect.signature(fn).parameters)
        kwargs = {k: v for k, v in args.items() if k in accepted and isinstance(v, str)}
        try:
            return _cap(fn(**kwargs))
        except TypeError as e:
            needed = ", ".join(accepted) or "no arguments"
            return f"error: {name} takes: {needed} ({e})"

    # ---- implementations ---------------------------------------------------------------------
    def t_search_history(self) -> str:
        if self.memory is None:
            return "No history of past failures is available."
        from tfa import memory as mem
        from tfa.signature import extract
        sig = extract(self.case)
        return mem.describe(sig, self.memory.search(sig))

    def t_get_rerun_result(self) -> str:
        rerun = self.case.rerun
        if rerun is None:
            return "No rerun was recorded for this run."
        total = len(self.case.report.failures)
        if rerun.tests < total:
            # A rerun that ran fewer tests than failed (e.g. "No tests found") says nothing about
            # whether they pass on a second try. Counting every test missing from its failures as
            # "passed" once turned an empty rerun into "flaky" (real-world run 4).
            return (f"The rerun ran {rerun.tests} test(s) for {total} failed test(s), so it is incomplete and "
                    "says nothing about whether they pass on a second try. Do not treat it as passing.")
        again = {_test_key(f.test) for f in rerun.failures}
        lines, n_again = [], 0
        for f in self.case.report.failures:
            if _test_key(f.test) in again:
                n_again += 1
                lines.append(f"- failed again: {f.test}")
            else:
                lines.append(f"- passed on rerun: {f.test}")
        return f"{n_again} of {total} failed tests failed again on rerun; {total - n_again} passed.\n" + "\n".join(lines)

    def _diff_files(self) -> list[tuple[str, str]]:
        parts = re.split(r"(?m)^diff --git ", self.case.diff)
        out = []
        for p in parts[1:]:
            m = re.match(r"a/(\S+) b/", p)
            out.append((m.group(1) if m else "?", "diff --git " + p))
        return out

    def t_list_changed_files(self) -> str:
        files = self._diff_files()
        if not files:
            return "No changes recorded for this run."
        rows = []
        for path, text in files:
            added = sum(1 for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
            removed = sum(1 for line in text.splitlines() if line.startswith("-") and not line.startswith("---"))
            rows.append(f"- {path}: +{added} -{removed}")
        return "\n".join(rows)

    def t_get_diff(self, path: str = "") -> str:
        files = self._diff_files()
        if path:
            files = [(p, t) for p, t in files if p == path or p.endswith("/" + path)]
            if not files:
                return f"No changes to {path} in this run."
        return "\n".join(t for _, t in files) or "No changes recorded for this run."

    def _source_file(self, rel: str) -> Path:
        root = self.case.source_dir
        if root is None:
            raise FileNotFoundError("no source snapshot for this run")
        rel = rel.strip().lstrip("/")
        base = root.resolve()
        # A diff names files from the repository root, a snapshot may start lower down (and the
        # reverse): try the path as given, then with leading folders dropped, then by its ending.
        parts = Path(rel).parts
        for i in range(len(parts)):
            f = (root / Path(*parts[i:])).resolve()
            if base in f.parents and f.is_file():
                return f
        hits = sorted(p for p in root.rglob(Path(rel).name) if p.is_file() and str(p).endswith(rel.split("/", 1)[-1]))
        if len(hits) == 1:
            return hits[0]
        tops = ", ".join(sorted(p.name + "/" for p in root.iterdir() if p.is_dir())[:8])
        raise FileNotFoundError(f"no file {rel!r}; the snapshot has: {tops}")

    def t_read_source(self, path: str, symbol: str = "") -> str:
        try:
            f = self._source_file(path)
        except FileNotFoundError as e:
            return f"error: {e}"
        text = f.read_text(errors="replace")
        if symbol and f.suffix == ".py":
            seg = _python_symbol(text, symbol)
            return seg or f"error: no function or class {symbol!r} in {path}"
        numbered = "\n".join(f"{i:>4} {line}" for i, line in enumerate(text.splitlines(), 1))
        return numbered

    def _find_test(self, test: str) -> tuple[str, str] | None:
        """(relative file, function name) for a test given in any common form: the full id from the
        failures list, a bare function name, with or without a [param] suffix."""
        key = _test_key(test.strip())
        module, _, func = key.rpartition("::")
        func = func or key.split(".")[-1]
        if module:
            return testnames.module_file(module), func
        for f in self.case.report.failures:  # bare name: match it to a failing test first
            fmod, _, fname = _test_key(f.test).rpartition("::")
            if fname == func:
                return fmod.replace(".", "/") + ".py", func
        root = self.case.source_dir
        if root is not None:  # then any test file that defines it
            for path in sorted((root / "tests").rglob("test_*.py")):
                if re.search(rf"^def {re.escape(func)}\(", path.read_text(errors="replace"), re.M):
                    return str(path.relative_to(root)), func
        return None

    def t_get_test_source(self, test: str) -> str:
        found = self._find_test(test)
        if found is None:
            return f"error: no test named {test!r}; use a name from the failures list"
        rel, func = found
        try:
            path = self._source_file(rel)
            text = path.read_text(errors="replace")
        except FileNotFoundError as e:
            return f"error: {e}"
        if path.suffix in testnames.JS_EXT:
            block = _js_test(text, testnames.title(func))
            return f"# {rel}\n{block}" if block else f"error: no test titled {testnames.title(func)!r} in {rel}"
        main = _python_symbol(text, func)
        if not main:
            return f"error: no test {func!r} in {rel}"
        helpers = [h for h in _module_functions(text) if h != func and re.search(rf"\b{re.escape(h)}\(", main)]
        parts = [f"# {rel}", main] + [_python_symbol(text, h) for h in helpers]
        return "\n\n".join(parts)

    def t_search_logs(self, text: str, log: str = "app") -> str:
        source = self.case.app_log if log.strip().lower() != "test" else self.case.test_log
        needle = text.strip().lower()
        if not needle:
            return "error: give some text to look for"
        hits = Counter(
            CLIENT.sub("<client>", line.strip())[:200] for line in source.splitlines() if needle in line.lower()
        )
        if not hits:
            return f"No lines in the {log} log contain {text!r}."
        return "\n".join(f"{n}x {line}" for line, n in hits.most_common(20))

    def t_get_page_dump(self, test: str) -> str:
        dumps = self.case.page_dumps
        if not dumps:
            return "No page dumps were recorded for this run."
        func = _test_key(test.strip()).rpartition("::")[2] or test.strip()
        for name, text in dumps.items():
            if _test_key(name.removesuffix(".txt")) == func:
                return text
        return f"No page dump for {test!r}. Recorded for: " + ", ".join(n.removesuffix(".txt") for n in dumps)

    def t_get_app_log_summary(self) -> str:
        app = self.case.app_log
        return "\n".join([
            f"HTTP status counts: {logs.status_summary(app) or 'none'}",
            "Server errors by endpoint:", *(logs.endpoint_error_rates(app) or ["(none)"]),
            "Exceptions:", *(logs.exception_summary(app) or ["(none)"]),
        ])


def _python_symbol(text: str, name: str) -> str:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return ast.get_source_segment(text, node) or ""
    return ""


def _module_functions(text: str) -> list[str]:
    try:
        return [n.name for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)]
    except SyntaxError:
        return []


def _js_test(text: str, title: str) -> str:
    """The test("title", ...) or it("title", ...) block in a JavaScript/TypeScript spec, with numbered
    lines: from its opening line to the brace that closes it (strings and comments are not parsed,
    which is enough for test files)."""
    lines = text.splitlines()
    want = title.strip()
    for i, line in enumerate(lines):
        if re.search(r"\b(?:test|it)(?:\.\w+)?\s*\(", line) and want and want in line:
            depth, seen = 0, False
            for j in range(i, len(lines)):
                depth += lines[j].count("{") - lines[j].count("}")
                seen = seen or "{" in lines[j]
                if seen and depth <= 0:
                    return "\n".join(f"{n + 1:>4} {lines[n]}" for n in range(i, j + 1))
            return "\n".join(f"{n + 1:>4} {lines[n]}" for n in range(i, min(i + 80, len(lines))))
    return ""
