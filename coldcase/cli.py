"""Command line interface. Thin adapter over the pipeline module.

This module translates argv into calls. It owns no evidence stage, no persistence
wiring, and no output path decision. See docs/adr/0001-extract-pipeline.md.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import __version__, pipeline
from .calibrate import calibrate
from .config import DEFAULT_LIMITS
from .errors import ColdcaseError
from .exporters import export_agent_trace, export_json, render_markdown
from .report import render_html
from .util import canonical_json


def cmd_scan(args: argparse.Namespace) -> int:
    summary = pipeline.run_scan(args.repo, args.transcripts,
                                args.out_dir, DEFAULT_LIMITS)
    print("coldcase scan")
    print("files_scanned=%d" % summary["files_scanned"])
    print("records=%d" % summary["records"])
    print("events=%d" % summary["events"])
    print("adapters=%s" % ",".join(summary["adapters"]))
    print("added_lines=%d" % summary["added_lines"])
    print("attributions=%d" % summary["attributions"])
    print("ledger=evidence.db")
    return 0


def cmd_blame(args: argparse.Namespace) -> int:
    ledger = pipeline.open_ledger(Path(args.db))
    rows = ledger.attributions()
    wanted_file = args.file
    wanted_line = args.line
    count = 0
    for item in rows:
        if wanted_file and str(item.get("path", "")) != wanted_file:
            continue
        if wanted_line is not None and int(item.get("line_no", 0)) != wanted_line:
            continue
        evidence = ",".join(str(v) for v in item.get("evidence", []))
        print("%s\t%s:%s\t%s\t%s\t%s\t%s\t%s\t%s" % (
            str(item.get("commit", ""))[:12],
            item.get("path", ""), item.get("line_no", ""),
            item.get("verdict", ""), item.get("confidence", ""),
            item.get("session_id", ""), item.get("agent", ""),
            item.get("model", ""), evidence,
        ))
        count += 1
    print("total=%d" % count)
    ledger.close()
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    ledger = pipeline.open_ledger(Path(args.db))
    attributions = ledger.attributions()
    meta = ledger.meta()
    if args.format == "agent-trace":
        payload = export_agent_trace(attributions, meta)
    elif args.format == "json":
        payload = export_json(attributions, meta)
    else:
        ledger.close()
        raise ColdcaseError("unsupported export format")
    text = canonical_json(payload) + "\n"
    pipeline.write_bundle_file(Path(args.db), args.out, text)
    print("format=%s records=%d bytes=%d" % (args.format, len(attributions), len(text)))
    ledger.close()
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    ledger = pipeline.open_ledger(Path(args.db))
    attributions = ledger.attributions()
    meta = ledger.meta()
    if args.format == "html":
        text = render_html(attributions, meta)
    elif args.format in ("markdown", "md"):
        text = render_markdown(attributions, meta)
    else:
        ledger.close()
        raise ColdcaseError("unsupported report format")
    pipeline.write_bundle_file(Path(args.db), args.out, text)
    print("format=%s bytes=%d" % (args.format, len(text)))
    ledger.close()
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    db = Path(args.db).resolve(strict=True)
    ledger = pipeline.open_ledger(db)
    result = ledger.verify(db.parent / "evidence.head.json")
    ledger.close()
    print(canonical_json(result))
    return 0 if result["ok"] else 1


def cmd_calibrate(args: argparse.Namespace) -> int:
    path = Path(args.labels).resolve(strict=True)
    if path.stat().st_size > DEFAULT_LIMITS.max_file_bytes:
        raise ColdcaseError("labels file exceeds the size limit")
    try:
        labels = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ColdcaseError("labels file is not valid JSON") from exc
    if not isinstance(labels, list):
        raise ColdcaseError("labels file must contain a JSON array")
    ledger = pipeline.open_ledger(Path(args.db))
    result = calibrate(ledger.attributions(), labels)
    ledger.close()
    text = canonical_json(result) + "\n"
    if args.out:
        pipeline.write_bundle_file(Path(args.db), args.out, text)
    print(text, end="")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    from . import demo
    return demo.run(args.out)


def cmd_version(_args: argparse.Namespace) -> int:
    print("coldcase/" + __version__)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="coldcase",
        description="Offline retrospective AI code provenance reconstruction.")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="parse transcripts and rebuild the evidence ledger")
    scan.add_argument("--repo", required=True)
    scan.add_argument("--transcripts", required=True)
    scan.add_argument("--out-dir")
    scan.set_defaults(func=cmd_scan)

    blame = sub.add_parser("blame", help="show line verdicts from the ledger")
    blame.add_argument("--db", required=True)
    blame.add_argument("--file")
    blame.add_argument("--line", type=int)
    blame.set_defaults(func=cmd_blame)

    export = sub.add_parser("export", help="export evidence")
    export.add_argument("--db", required=True)
    export.add_argument("--format", choices=("agent-trace", "json"), required=True)
    export.add_argument("--out", required=True)
    export.set_defaults(func=cmd_export)

    report = sub.add_parser("report", help="render an offline report")
    report.add_argument("--db", required=True)
    report.add_argument("--format", choices=("html", "markdown", "md"), required=True)
    report.add_argument("--out", required=True)
    report.set_defaults(func=cmd_report)

    verify = sub.add_parser("verify", help="verify the hash chain")
    verify.add_argument("--db", required=True)
    verify.set_defaults(func=cmd_verify)

    cal = sub.add_parser("calibrate", help="score predictions against labeled fixtures")
    cal.add_argument("--db", required=True)
    cal.add_argument("--labels", required=True)
    cal.add_argument("--out")
    cal.set_defaults(func=cmd_calibrate)

    demo = sub.add_parser("demo", help="build a labeled synthetic fixture and run the pipeline")
    demo.add_argument("--out")
    demo.set_defaults(func=cmd_demo)

    version = sub.add_parser("version", help="print the version")
    version.set_defaults(func=cmd_version)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ColdcaseError as exc:
        print("error: " + str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        print("error: " + type(exc).__name__, file=sys.stderr)
        return 2
