"""A case is one failed CI run: the files the agent may read. The label lives next to it but is
never loaded here, so nothing that reaches a model can contain the answer."""

from dataclasses import dataclass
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
    )
