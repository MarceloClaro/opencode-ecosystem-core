# -*- coding: utf-8 -*-
"""
Testes TDD — Pesquisador Universal de Mitigação de Gaps, Provas Lean 4,
Contra-Provas Adversariais, Validação Cruzada e Rigor Estatístico
========================================================================
"""

from __future__ import annotations

import json

from academic.universal_gap_solver import (
    benjamini_hochberg_fdr,
    bootstrap_ci,
    compute_e_value,
    correlate_cross_domain_solutions,
    k_fold_cross_validate,
    meta_analyze_dl,
    mine_scientific_gaps,
    permutation_test_and_effect,
    run_counterproof_search,
    synthesize_universal_gap_report,
    verify_lean4_property,
)
from marceloclaro import cli as mc_cli


def test_mine_gaps_and_cross_domain_correlation_for_top_venue_proposal():
    proposal = (
        "Proposta para Nature/PRL sobre simulacao quantica NISQ com barren plateau e ruido, "
        "apresentando vies de amostra pequena, gap de replicacao externa, confundimento causal "
        "e ausencia de verificacao formal em Lean 4."
    )
    gaps = mine_scientific_gaps(proposal)
    cats = {g.category for g in gaps}
    assert "scalability_cost" in cats
    assert "causal_confounding" in cats
    assert "formal_verification" in cats
    assert "empirical_replication" in cats

    solutions = correlate_cross_domain_solutions(gaps)
    assert len(solutions) >= len(gaps)
    assert all(s.unconventional_area and s.falsifier and s.formal_property for s in solutions)


def test_lean4_verification_is_honest_and_fail_closed():
    receipt = verify_lean4_property("monotonic_error_bound")
    assert receipt.status in ("lean4_verified", "lean4_generated_unverified")
    assert "theorem monotonic_error_bound" in receipt.lean_code
    assert len(receipt.sha256) == 64
    if receipt.lean_binary is None:
        assert receipt.status == "lean4_generated_unverified"
        assert receipt.install_hint is not None


def test_counterproof_search_refutes_false_claim_and_passes_valid_bound():
    # Afirmação FALSA: x^2 >= x para todo x in [0, 2] (falsa em x = 0.5!)
    refuted = run_counterproof_search(
        claim_name="false_square_dominance",
        predicate=lambda p: (p["x"] ** 2) >= p["x"],
        parameter_bounds={"x": (0.0, 2.0)},
        n_random=100,
    )
    assert refuted.status == "refuted_by_counterexample"
    assert refuted.counterexample is not None
    assert 0.0 < refuted.counterexample["x"] < 1.0

    # Afirmação VERDADEIRA: (a + b)^2 >= 0
    survived = run_counterproof_search(
        claim_name="nonnegative_square",
        predicate=lambda p: (p["a"] + p["b"]) ** 2 >= 0.0,
        parameter_bounds={"a": (-10.0, 10.0), "b": (-10.0, 10.0)},
        n_random=100,
    )
    assert survived.status == "survived_adversarial_tests"
    assert survived.counterexample is None


def test_statistical_rigor_kfold_bootstrap_permutation_meta_fdr_evalue():
    # 1. K-Fold CV em relação linear limpa (y = 2x + 1)
    x = [float(i) for i in range(1, 21)]
    y = [2.0 * xi + 1.0 + (0.1 if i % 2 == 0 else -0.1) for i, xi in enumerate(x)]
    cv = k_fold_cross_validate(x, y, k=5)
    assert cv["oof_r2"] > 0.99
    assert cv["oof_rmse"] < 0.25

    # 2. Bootstrap CI
    ci = bootstrap_ci([10.0, 11.0, 12.0, 10.5, 11.5, 12.5])
    assert ci["ci_low"] <= ci["mean"] <= ci["ci_high"]

    # 3. Teste de permutação + Hedges' g
    perm = permutation_test_and_effect(
        treatment=[10.2, 11.1, 10.8, 11.5, 10.9, 11.3],
        control=[5.1, 4.9, 5.4, 5.0, 5.2, 4.8],
        n_perm=500,
    )
    assert perm["hedges_g"] > 2.0
    assert perm["p_value_two_sided"] < 0.02

    # 4. Meta-análise DerSimonian-Laird
    ma = meta_analyze_dl(effects=[0.40, 0.55, 0.48, 0.62], variances=[0.04, 0.05, 0.03, 0.06])
    assert 0.40 <= ma["pooled_effect_re"] <= 0.62
    assert ma["ci95_low"] < ma["pooled_effect_re"] < ma["ci95_high"]

    # 5. Benjamini-Hochberg FDR
    fdr = benjamini_hochberg_fdr([0.001, 0.01, 0.04, 0.50], alpha=0.05)
    assert fdr["rejected_fdr"][0] is True
    assert fdr["rejected_fdr"][-1] is False

    # 6. E-value (RR = 2.0 => 2 + sqrt(2) ≈ 3.4142)
    assert abs(compute_e_value(2.0) - 3.4142) < 1e-3


def test_synthesize_universal_gap_report_and_cli_commands(capsys):
    report = synthesize_universal_gap_report(
        proposal_text="Estudo causal com risco de vies, ruido em escala e necessidade de prova formal.",
        treatment_data=[8.5, 9.0, 8.8, 9.2, 8.7],
        control_data=[6.1, 6.3, 6.0, 6.2, 5.9],
    )
    assert report["epistemic_gate"]["automatic_conclusion_allowed"] is False
    assert report["statistical_validation"]["e_value_indicative"] > 2.0

    rc_gap = mc_cli.dispatch_cli(["gap-solve", "proposta", "causal", "com", "vies", "e", "lean"])
    assert rc_gap == 0
    out_gap = json.loads(capsys.readouterr().out)
    assert len(out_gap["gaps_detected"]) >= 1
    assert out_gap["lean4_verification"] is not None

    rc_lean = mc_cli.dispatch_cli(["lean-check", "cost_reduction_bound"])
    assert rc_lean == 0
    out_lean = json.loads(capsys.readouterr().out)
    assert "theorem cost_reduction_bound" in out_lean["lean_code"]
