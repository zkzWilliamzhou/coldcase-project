"""Deep module: hides the six-stage evidence pipeline behind a small interface.

Callers see three functions: `run_scan`, `open_ledger` and `write_bundle_file`.
The stages behind `run_scan` are path validation, transcript discovery, git history
reading, evidence matching, ledger creation and head manifest writing. Deleting this
module would scatter those stages into every caller, which is the deletion-test signal
that the depth is real.

The writer is one adapter on a hypothetical seam. No polymorphism is added here.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from . import __version__
from .config import Limits
from .errors import FilesystemBoundaryError
from .gitreader import read_added_lines, validate_repo
from .ledger import Ledger
from .matching import reconstruct
from .redaction import Redactor
from .transcripts import parse_all
from .util import ensure_output_root, write_output


def open_ledger(db: Path) -> Ledger:
    """Open an existing bundle ledger read-only."""
    path = Path(db).resolve(strict=True)
    if not path.is_file():
        raise FilesystemBoundaryError("ledger file not found")
    return Ledger(path, create=False)


def write_bundle_file(db: Path, out: str, text: str) -> None:
    """Write one named file beside the ledger. Rejects escaping and symlinked targets."""
    root = Path(db).resolve(strict=True).parent
    target = Path(out)
    name = target.name
    if not name or name.startswith(".") or "/" in name or "\\" in name:
        raise FilesystemBoundaryError("output must be a plain file name")
    parent = root if str(target.parent) in (".", "") else target.parent.resolve(strict=False)
    if parent != root:
        raise FilesystemBoundaryError("output file must sit beside the ledger")
    write_output(root, name, text)


def run_scan(repo_arg: str, transcripts_arg: str, out_dir_arg: str | None,
             limits: Limits) -> dict:
    """Rebuild a bundle and return the summary the CLI prints.

    No public string, schema, exit code or artifact byte changes here: the command
    layer renders the returned summary verbatim.
    """
    repo = validate_repo(Path(repo_arg))
    transcripts = Path(transcripts_arg).resolve(strict=True)
    if not transcripts.is_dir():
        raise FilesystemBoundaryError("transcript root is not a directory")
    out_root = ensure_output_root(
        Path(out_dir_arg) if out_dir_arg else repo / ".coldcase")
    db_path = out_root / "evidence.db"
    head_path = out_root / "evidence.head.json"
    for existing in (db_path, head_path):
        if existing.is_symlink():
            raise FilesystemBoundaryError("refusing to replace a symlinked evidence file")
        if existing.exists():
            if not existing.is_file():
                raise FilesystemBoundaryError("evidence path is not a regular file")
            existing.unlink()

    redactor = Redactor(roots=[str(repo), str(transcripts)])
    parsed = parse_all(transcripts, limits, redactor)
    added = read_added_lines(repo, limits, redactor)
    attributions = reconstruct(parsed.events, parsed.labels, added, limits, redactor)
    meta = {
        "kind": "meta",
        "generator": "coldcase/" + __version__,
        "schema": "coldcase-evidence/1",
        "repo_label": ".",
        "transcript_root_label": transcripts.name,
        "parse_stats": parsed.stats,
        "added_lines": len(added),
        "attributions": len(attributions),
        "limits": asdict(limits),
        "disclaimer": "matches only; not proof of authorship or AI detection",
    }
    ledger = Ledger(db_path, create=True)
    head = ledger.append_many([meta] + [item.to_dict() for item in attributions])
    ledger.write_head(out_root, head, len(attributions) + 1)
    ledger.close()
    return {
        "files_scanned": parsed.stats["files_scanned"],
        "records": parsed.stats["records"],
        "events": parsed.stats["events"],
        "adapters": list(parsed.stats["adapters_used"]),
        "added_lines": len(added),
        "attributions": len(attributions),
    }
