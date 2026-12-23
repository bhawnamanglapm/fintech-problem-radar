"""F4.4c: the quality set is scored before every change to the claim prompt or model. Once quality/results/ has
any score, this test fails until the current prompt and CHECK_MODEL have been scored too. Free: it only reads the
saved results."""
import json

import pytest

from lib.checks import check_model, prompt_version
from quality.scoring import QUALITY_DIR, results_dir


def test_the_current_claim_prompt_and_model_have_been_scored():
    files = sorted(results_dir(QUALITY_DIR).glob("*.json"))
    if not files:
        pytest.skip("no quality scores yet: label the set and run quality.score (F4.4a, F4.4d)")
    scored = {(r["prompt_version"], r["model"]) for r in (json.loads(f.read_text(encoding="utf-8")) for f in files)}
    assert (prompt_version(), check_model()) in scored, (
        f"Run quality/score.py: the claim prompt or CHECK_MODEL changed since the last score "
        f"(now prompt {prompt_version()} with {check_model()}; scored: {sorted(scored)})")
