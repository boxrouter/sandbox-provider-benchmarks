# SPDX-FileCopyrightText: BoxRouter, Inc.
# SPDX-License-Identifier: Apache-2.0
"""A retired word reaches no reader: the scan covers every source a consumer draws from."""

import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from sandbox_benchmark_verifier.conventions import load_conventions
from sandbox_benchmark_verifier.names import load_tables
from sandbox_benchmark_verifier.vocabulary import retired_word_errors, retired_words

ROOT = Path(__file__).resolve().parents[1]
WORD = "typical"


def _errors(bundle: dict[str, Any]) -> list[str]:
    aliases = load_tables(ROOT).aliases["document"]
    return retired_word_errors(bundle, load_conventions(ROOT), aliases)


def test_the_vocabulary_rule_allows_the_retired_word_in_no_context() -> None:
    assert retired_words(load_conventions(ROOT)) == [WORD]


def test_no_source_a_consumer_draws_holds_the_retired_word(bundle: dict[str, Any]) -> None:
    assert _errors(bundle) == []


def test_the_scan_covers_contract_text_reader_copy_and_current_definitions(
    bundle: dict[str, Any],
) -> None:
    """Each place the sweep found the word (2026-11-01) is read by the scan."""
    broken = deepcopy(bundle)
    broken["content_criteria"]["index_copy"]["descriptions"]["time"] = "A Typical time."
    broken["content_criteria"]["methodology_page"]["metric_names"]["typical_cost"] = "Typical Cost"
    broken["reader"]["methods"]["common"]["text"]["notes"]["statistics_rules"] = "labeled typical"
    row = broken["methodologies"]["time-index"]
    row["reader_definition"]["metrics"][0]["description"] = "each workload's typical time"
    row["text"]["notes"]["summary"] = "typical trace or job"
    found = "\n".join(_errors(broken))
    for path in (
        "content_criteria.index_copy.descriptions.time",
        "content_criteria.methodology_page.metric_names.typical_cost",
        "reader.methods.common.text.notes.statistics_rules",
        "time-index.reader_definition.metrics[0].description",
        "time-index.text.notes.summary",
    ):
        assert re.search(rf"{re.escape(path)}: ", found), path


def test_only_andres_nearest_size_sentence_keeps_the_retired_word(bundle: dict[str, Any]) -> None:
    """Andre, 2026-11-25: only the Nearest Size line says "the typical ... machine sizes"."""
    conventions = load_conventions(ROOT)
    template = bundle["content_criteria"]["ranking_status_footer"]["nearest_size_footer_template"]
    assert conventions["naming"]["retired_word_exceptions"] == [template]
    broken = deepcopy(bundle)
    broken["content_criteria"]["ranking_status_footer"]["nearest_size_footer_template"] = (
        template.replace("machine", "typical machine")
    )
    assert any("nearest_size_footer_template" in error for error in _errors(broken))
