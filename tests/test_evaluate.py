import json
import unittest

from evaluate import score_row


CASE = {
    "pii": [
        {"value": "Ava Stone", "category": "PERSON"},
        {"value": "ava@example.com", "category": "EMAIL"},
    ],
    "business_critical": [{"label": "case", "value": "CS-1024"}],
}


def row(output, **overrides):
    values = {
        "raw_output": json.dumps(output),
        "provider": "ollama",
        "error": "",
        "input_tokens": "10",
        "output_tokens": "5",
        "e2e_latency_ms": "100",
    }
    values.update(overrides)
    return values


class ScoreRowTests(unittest.TestCase):
    def test_perfect_redaction_is_successful(self):
        result = score_row(row({
            "redacted_text": "[REDACTED] ([REDACTED]); case CS-1024",
            "redactions": [
                {"original": "Ava Stone", "category": "person"},
                {"original": "ava@example.com", "category": "email"},
            ],
        }), CASE)
        self.assertEqual(result["pii_true_positive"], 2)
        self.assertEqual(result["pii_false_negative"], 0)
        self.assertEqual(result["pii_precision"], 1)
        self.assertEqual(result["pii_recall"], 1)
        self.assertTrue(result["task_success"])
        self.assertFalse(result["human_review_required"])

    def test_unredacted_claim_is_a_false_negative(self):
        result = score_row(row({
            "redacted_text": "[REDACTED] (ava@example.com); case CS-1024",
            "redactions": [
                {"original": "Ava Stone", "category": "person"},
                {"original": "ava@example.com", "category": "email"},
            ],
        }), CASE)
        self.assertEqual(result["pii_true_positive"], 2)
        self.assertEqual(result["pii_false_negative"], 0)
        self.assertEqual(result["pii_recall"], 1)
        self.assertEqual(result["pii_redaction_completion_rate"], 0.5)
        self.assertFalse(result["task_success"])
        self.assertTrue(result["human_review_required"])

    def test_removed_entity_counts_even_when_claim_is_omitted(self):
        result = score_row(row({
            "redacted_text": "[REDACTED] (ava@example.com); case CS-1024",
            "redactions": [
                {"original": "ava@example.com", "category": "email"},
            ],
        }), CASE)
        self.assertEqual(result["pii_true_positive"], 1)
        self.assertEqual(result["pii_false_negative"], 1)
        self.assertEqual(result["pii_precision"], 1)
        self.assertEqual(result["pii_recall"], 0.5)
        self.assertEqual(result["pii_redaction_completion_rate"], 0.5)

    def test_extra_claim_and_missing_business_marker_require_review(self):
        result = score_row(row({
            "redacted_text": "[REDACTED] ([REDACTED]); case",
            "redactions": [
                {"original": "Ava Stone", "category": "PERSON"},
                {"original": "ava@example.com", "category": "EMAIL"},
                {"original": "CS-1024", "category": "CASE"},
            ],
        }), CASE)
        self.assertEqual(result["pii_false_positive"], 1)
        self.assertEqual(result["business_preservation_rate"], 0)
        self.assertFalse(result["task_success"])
        self.assertTrue(result["human_review_required"])

    def test_invalid_schema_is_not_scored_as_success(self):
        result = score_row(row({
            "redacted_text": "[REDACTED] ([REDACTED]); case CS-1024",
            "redactions": [],
            "unexpected": True,
        }), CASE)
        self.assertFalse(result["task_success"])
        self.assertTrue(result["human_review_required"])


if __name__ == "__main__":
    unittest.main()
