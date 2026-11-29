"""Champion-challenger test with a fairness guardrail (Chapter 8)."""

import numpy as np


def run_governed_ab_test(champion_preds, challenger_preds, labels,
                         fairness_tolerance=0.05):
    """Compare a challenger against the champion under a governance guardrail."""
    champ_acc = float(np.mean(champion_preds == labels))
    chal_acc = float(np.mean(challenger_preds == labels))
    champ_rate = float(np.mean(champion_preds))
    chal_rate = float(np.mean(challenger_preds))
    approval_gap = abs(chal_rate - champ_rate)
    guardrail_ok = approval_gap <= fairness_tolerance
    accuracy_gain = chal_acc - champ_acc
    verdict = "promote" if (guardrail_ok and accuracy_gain > 0) else "hold"
    if not guardrail_ok:
        verdict = "halt"
    return {"accuracy_gain": round(accuracy_gain, 4),
            "approval_gap": round(approval_gap, 4),
            "guardrail_passed": guardrail_ok, "verdict": verdict}


def _predictions(labels, false_pos, false_neg, rng):
    """Copy labels, then flip a fixed number of negatives and positives."""
    preds = labels.copy()
    neg, pos = np.flatnonzero(labels == 0), np.flatnonzero(labels == 1)
    preds[rng.choice(neg, false_pos, replace=False)] = 1
    preds[rng.choice(pos, false_neg, replace=False)] = 0
    return preds


def build_ab_scenario(n=20_000, seed=42):
    """Labels, a champion, and two challengers with controlled error profiles.

    Challenger A makes fewer errors with a similar approval rate.
    Challenger B approves far more applicants and makes more errors.
    """
    rng = np.random.default_rng(seed)
    labels = rng.permutation(np.repeat([0, 1], n // 2))
    champion = _predictions(labels, 2000, 2000, rng)
    challenger_a = _predictions(labels, 1679, 1435, rng)
    challenger_b = _predictions(labels, 3335, 1505, rng)
    return labels, champion, challenger_a, challenger_b
