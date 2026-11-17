import unittest

from coldcase.exporters import export_agent_trace, export_json, render_markdown
from coldcase.report import render_html


HOSTILE = "</script><img src=x onerror=alert(1)>"


def hostile_attribution():
    return {
        "kind": "attribution",
        "commit": "a" * 40,
        "commit_epoch": 0,
        "path": "src/" + HOSTILE + ".py",
        "line_no": 7,
        "verdict": "unknown",
        "confidence": 0.0,
        "session_id": HOSTILE,
        "agent": HOSTILE,
        "model": "",
        "evidence": [HOSTILE, "x" * 10],
        "text_excerpt": HOSTILE,
    }


class OutputTests(unittest.TestCase):
    def test_html_escapes_all_transcript_derived_values(self):
        html = render_html([hostile_attribution()], {"kind": "meta"})
        self.assertNotIn("<script", html.lower())
        self.assertNotIn("onerror=alert", html)
        self.assertIn("&lt;/script&gt;", html)
        self.assertIn("&lt;img", html)

    def test_html_has_no_inline_javascript(self):
        html = render_html([hostile_attribution()], {})
        self.assertNotIn("<script", html.lower())
        self.assertNotIn("javascript:", html.lower())
        self.assertIn('<meta charset="utf-8">', html)

    def test_markdown_escapes_hostile_values(self):
        text = render_markdown([hostile_attribution()], {})
        self.assertNotIn(HOSTILE, text)
        self.assertIn("&lt;", text)

    def test_agent_trace_export_is_labeled_as_mapping(self):
        payload = export_agent_trace([hostile_attribution()], {})
        self.assertEqual(payload["coldcase_format"], "agent-trace-0.1.0-mapping")
        self.assertIn("not certified conformance", payload["spec_note"])
        self.assertEqual(payload["record_count"], 1)
        self.assertEqual(payload["records"][0]["record"]["version"], "0.1.0")

    def test_json_export_contains_counts_and_disclaimer(self):
        payload = export_json([hostile_attribution()],
                              {"kind": "meta", "disclaimer": "matches only"})
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["counts"]["unknown"], 1)
        self.assertIn("disclaimer", payload["meta"])

    def test_export_is_deterministic(self):
        first = export_json([hostile_attribution()], {"kind": "meta"})
        second = export_json([hostile_attribution()], {"kind": "meta"})
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
