"""A case is one failed CI run: the files the agent may read. The label lives next to it but is
never loaded here, so nothing that reaches a model can contain the answer."""

from dataclasses import dataclass, field
from pathlib import Path

from tfa.parsers import junit


@dataclass
class Case:
    case_id: str
    report: junit.Report
    test_log: str
    app_log: str
    rerun: junit.Report | None = None  # failed tests run once more; None if not recorded
    diff: str = ""  # what changed in this run
    source_dir: Path | None = None  # test and app code as tested
    page_dumps: dict[str, str] = field(default_factory=dict)  # file name (test) -> what its page showed


def _page_dumps(folder: Path | None) -> dict[str, str]:
    """What each failed test's page showed when it failed: one text file per test."""
    if folder is None or not Path(folder).is_dir():
        return {}
    return {f.name: f.read_text(errors="replace") for f in sorted(Path(folder).glob("*.txt"))}


def load(path: Path) -> Case:
    path = Path(path)

    def read(name: str) -> str:
        f = path / name
        return f.read_text(errors="replace") if f.exists() else ""

    rerun_xml = read("rerun.xml")
    return Case(
        case_id=path.name,
        report=junit.parse(read("junit.xml")),
        test_log=read("test_log.txt"),
        app_log=read("shop.log"),
        rerun=junit.parse(rerun_xml) if rerun_xml else None,
        diff=read("diff.patch"),
        source_dir=path / "source" if (path / "source").is_dir() else None,
        page_dumps=_page_dumps(path / "page"),
    )


def from_files(junit_xml: Path, *, rerun_xml: Path | None = None, test_log: Path | None = None,
               app_log: Path | None = None, diff: Path | None = None, source_dir: Path | None = None,
               page_dir: Path | None = None, case_id: str = "ci-run") -> Case:
    """A case from a CI run's own files, wherever they are (the analyze command and the Action).
    Only the JUnit report is required; the agent works with whatever else is there."""

    def read(p: Path | None) -> str:
        return Path(p).read_text(errors="replace") if p and Path(p).is_file() else ""

    rerun_text = read(rerun_xml)
    return Case(
        case_id=case_id,
        report=junit.parse(read(junit_xml)),
        test_log=read(test_log),
        app_log=read(app_log),
        rerun=junit.parse(rerun_text) if rerun_text else None,
        diff=read(diff),
        source_dir=Path(source_dir) if source_dir and Path(source_dir).is_dir() else None,
        page_dumps=_page_dumps(page_dir),
    )
