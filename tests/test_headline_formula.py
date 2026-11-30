# SPDX-FileCopyrightText: BoxRouter, Inc.
# SPDX-License-Identifier: Apache-2.0
"""A document's bar is made of what its headline metric adds up: the steps it stacks are terms
of the headline's formula, the headline is one value per trial, and the unit word of its names
row is the headline's `per`. R2E-Gym broke all three (a bar of ten steps over a tool time per
rollout, called a time per task); this check fails on any document that does."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from sandbox_benchmark_verifier import catalog
from sandbox_benchmark_verifier.name_refs import canonical_name_map
from sandbox_benchmark_verifier.names import load_tables
from sandbox_benchmark_verifier.parameters import Fold, StepTerm, parse_formula

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[1]

# Documents whose headline does not cover a stacked step, with the reason; a new one is not here.
STACKS_OUTSIDE_THE_FORMULA = {
    "pause-resume": "the stacked pause is the time before the resume the headline measures",
    "previews": "the stacked server-listening step is on the sandbox clock, not the client's",
}
# Documents whose headline `per` is another word than their names row's unit, with the reason.
PER_IS_NOT_THE_UNIT = {
    "terminal-bench-4-0": "the headline is per session, the names row's unit is the trace",
}


def _terms(tree: Any) -> set[str]:
    if isinstance(tree, StepTerm):
        return set(tree.steps)
    if isinstance(tree, Fold):
        return _terms(tree.argument)
    return _terms(tree.left) | _terms(tree.right)


def _trial_fold(tree: Any) -> bool:
    if isinstance(tree, StepTerm):
        return False
    if isinstance(tree, Fold):
        return tree.name.startswith("trial_") or _trial_fold(tree.argument)
    return _trial_fold(tree.left) or _trial_fold(tree.right)


def document_problems(document: Mapping[str, Any], unit: str | None) -> list[str]:
    """What is wrong with how a document's bar and its headline metric fit together."""
    procedure = document.get("procedure") or {}
    stacked = [step for step in procedure.get("steps", []) if step.get("show") == "stack"]
    if not stacked or not document.get("metrics"):
        return []
    identifier, headline = document["id"], document["metrics"][0]
    problems = []
    if (formula := headline.get("formula")) and identifier not in STACKS_OUTSIDE_THE_FORMULA:
        tree = parse_formula(formula)
        outside = sorted(
            {r for step in stacked for r in step.get("record_steps", [])} - _terms(tree)
        )
        if outside:
            problems.append(
                f"{identifier}: stacks {outside}, which {headline['name']} does not add up"
            )
        sandboxes = procedure.get("sandboxes_per_trial", 1)
        if isinstance(sandboxes, int) and sandboxes > 1 and not _trial_fold(tree):
            problems.append(
                f"{identifier}: {headline['name']} is a value per sandbox, not per trial"
            )
    if unit and headline.get("per") != unit and identifier not in PER_IS_NOT_THE_UNIT:
        problems.append(
            f"{identifier}: {headline['name']} is per {headline.get('per')}, "
            f"its names row's unit is {unit}"
        )
    return problems


def test_every_document_stacks_what_its_headline_adds_up() -> None:
    names = canonical_name_map(load_tables(ROOT))
    found = []
    for item in catalog.load_methodology(ROOT):
        if isinstance(item.document, dict) and isinstance(item.document.get("id"), str):
            found += document_problems(item.document, names.get(f"unit.{item.document['id']}"))
    assert not found, "\n".join(found)


def test_the_check_refuses_r2e_gyms_old_shape() -> None:
    """Ten stacked steps over a tool time that sums a rollout's calls: what the document said."""
    document = next(
        item.document
        for item in catalog.load_methodology(ROOT)
        if item.document.get("id") == "r2e-gym"
    )
    old = {
        **document,
        "metrics": [{**document["metrics"][0], "per": "rollout", "formula": "sum(runtime(cmd))"}],
        "procedure": {
            **document["procedure"],
            "steps": [
                {**step, "show": "stack"} if step["id"] in ("create", "reward") else step
                for step in document["procedure"]["steps"]
            ],
        },
    }
    problems = document_problems(old, "task")
    assert len(problems) == 3, problems
