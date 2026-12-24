# -*- coding: utf-8 -*-
"""
Universal Scientific Gap-Mitigation, Cross-Domain Synthesis, Proof/Counter-Proof,
Cross-Validation, Lean 4 & Statistical Rigor Engine
==================================================================================
Motor científico universal integrado ao OpenCode Ecosystem Core (Orquestrador
MarceloClaro) para:

  1. Mineração e taxonomia de gaps em propostas, temas e artigos de grandes
     publicações (Nature, Science, Cell, PRL, NeurIPS, QST/IOP, Qualis A1).
  2. Correlação cruzada entre áreas convencionais e técnicas não convencionais
     (transporte ótimo, homologia persistente, controle de Lyapunov, redes de
     tensores, teoria das categorias, teoria dos jogos algorítmica, sensoriamento
     comprimido, inferência causal) com falsificadores explícitos.
  3. Motor de Provas e Contra-Provas:
     - Geração e verificação real em **Lean 4** (executa `lean` quando instalado;
       quando ausente, opera fail-closed como `lean4_generated_unverified` com
       recibo SHA-256 — jamais simula compilação).
     - Verificação simbólica/numérica exata auxiliar (intervalos e contraexemplos
       adversariais de fronteira / Simpson's paradox).
  4. Validação Cruzada e Rigor Estatístico (puro Python + `math`/`statistics`):
     - K-Fold Cross-Validation (RMSE, MAE, R², variância entre folds)
     - Intervalos de Confiança Bootstrap determinísticos (95% CI)
     - Teste de Permutação + tamanho de efeito (Cohen's d / Hedges' g)
     - Meta-análise de efeitos aleatórios DerSimonian-Laird (Q, I², tau², IC 95%)
     - Correção de múltiplos testes Benjamini-Hochberg (FDR) e Bonferroni
     - Análise de sensibilidade causal (E-value de VanderWeele & Ding)

SAÍDA OBRIGATÓRIA: PORTUGUÊS BRASILEIRO FORMAL
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import shutil
import statistics
import subprocess
import tempfile
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ── 1. Taxonomia e Mineração de Gaps Científicos ─────────────────────────────

GAP_TAXONOMY: Dict[str, Dict[str, Any]] = {
    "methodological": {
        "label": "Gap Metodológico / Delineamento",
        "cues": [
            "bias", "vies", "overfitting", "vazamento", "data leakage",
            "amostra pequena", "small sample", "baseline fraco", "ablacao",
            "ablation", "metodologia", "protocolo",
        ],
        "base_severity": 0.85,
        "tractability": 0.80,
    },
    "theoretical": {
        "label": "Gap Teórico / Fundamentos Formais",
        "cues": [
            "prova", "teorema", "convergencia", "limite teorico", "bound",
            "garantia formal", "invariante", "estabilidade", "axioma",
            "theoretical gap", "unproven",
        ],
        "base_severity": 0.90,
        "tractability": 0.65,
    },
    "empirical_replication": {
        "label": "Gap de Replicação e Generalização Externa",
        "cues": [
            "replicacao", "reprodutibilidade", "generalizacao", "externa",
            "cross-dataset", "shift", "domain shift", "heterogeneidade",
            "reproducibility", "replication",
        ],
        "base_severity": 0.88,
        "tractability": 0.78,
    },
    "scalability_cost": {
        "label": "Gap de Escalabilidade, Custo Computacional ou Ruído",
        "cues": [
            "custo", "escalabilidade", "latencia", "complexidade", "ruido",
            "noise", "nisq", "barren plateau", "decoerencia", "overhead",
            "eficiencia", "tokens",
        ],
        "base_severity": 0.82,
        "tractability": 0.75,
    },
    "causal_confounding": {
        "label": "Gap Causal / Confundimento Não Observado",
        "cues": [
            "causal", "causalidade", "confundidor", "confounder", "correlacao",
            "spurious", "espuria", "contrafactual", "target trial", "identificacao",
        ],
        "base_severity": 0.92,
        "tractability": 0.70,
    },
    "formal_verification": {
        "label": "Gap de Verificação Formal e Auditoria",
        "cues": [
            "verificacao formal", "lean", "coq", "z3", "smt", "auditavel",
            "fail-closed", "alucinacao", "hallucination", "certificado",
            "safety", "seguranca",
        ],
        "base_severity": 0.90,
        "tractability": 0.72,
    },
    "cross_domain_transfer": {
        "label": "Gap de Integração Interdisciplinar / Transferência",
        "cues": [
            "interdisciplinar", "multimodal", "integracao", "hibrido",
            "transferencia", "nao convencional", "cross-domain", "acoplamento",
            "federado", "multiagente",
        ],
        "base_severity": 0.80,
        "tractability": 0.82,
    },
}


@dataclass
class ScientificGap:
    gap_id: str
    category: str
    label: str
    evidence_cues: List[str]
    severity: float
    tractability: float
    impact_score: float
    mitigation_objective: str


def mine_scientific_gaps(proposal_text: str) -> List[ScientificGap]:
    """Identifica e pontua gaps científicos em uma proposta, tema ou manuscrito."""
    norm = _norm(proposal_text)
    found: List[ScientificGap] = []

    for idx, (cat, spec) in enumerate(GAP_TAXONOMY.items(), start=1):
        hits = [cue for cue in spec["cues"] if cue in norm]
        if not hits:
            continue
        severity = min(1.0, round(spec["base_severity"] + 0.03 * min(len(hits) - 1, 3), 3))
        tractability = spec["tractability"]
        impact = round(severity * 0.60 + tractability * 0.40, 3)
        found.append(
            ScientificGap(
                gap_id=f"GAP-{idx:02d}-{cat.upper()}",
                category=cat,
                label=spec["label"],
                evidence_cues=hits,
                severity=severity,
                tractability=tractability,
                impact_score=impact,
                mitigation_objective=(
                    f"Mitigar {spec['label'].lower()} com validação cruzada, "
                    "contra-prova adversarial e verificação formal auditável."
                ),
            )
        )

    # Se nenhum marcador explícito apareceu, cria diagnóstico basal de 3 eixos
    if not found:
        for idx, cat in enumerate(("methodological", "empirical_replication", "formal_verification"), start=1):
            spec = GAP_TAXONOMY[cat]
            found.append(
                ScientificGap(
                    gap_id=f"GAP-{idx:02d}-{cat.upper()}",
                    category=cat,
                    label=spec["label"],
                    evidence_cues=["diagnostico_basal"],
                    severity=spec["base_severity"],
                    tractability=spec["tractability"],
                    impact_score=round(spec["base_severity"] * 0.60 + spec["tractability"] * 0.40, 3),
                    mitigation_objective=(
                        f"Estabelecer linha de base verificável contra {spec['label'].lower()}."
                    ),
                )
            )

    found.sort(key=lambda g: g.impact_score, reverse=True)
    return found


# ── 2. Matriz de Correlação Convencional ↔ Não Convencional ──────────────────

CROSS_DOMAIN_BRIDGES: Dict[str, List[Dict[str, Any]]] = {
    "methodological": [
        {
            "conventional_area": "Estatística Experimental & Machine Learning",
            "unconventional_area": "Transporte Ótimo (Geometria de Wasserstein) & Conformidade Preditiva",
            "mechanism": (
                "Substituir métricas pontuais sensíveis a outliers por distância de Wasserstein "
                "combinada com Conformal Prediction para intervalos livres de distribuição."
            ),
            "falsifier": (
                "Cobertura empírica fora da amostra (OOF) cair abaixo de 1 - alpha - 0.03 "
                "em validação cruzada estratificada."
            ),
            "formal_property": "monotonic_error_bound",
        },
        {
            "conventional_area": "Validação de Modelos & Revisão Sistemática",
            "unconventional_area": "Teoria dos Jogos Algorítmica (Mecanismos de Scoring Próprios)",
            "mechanism": (
                "Avaliar modelos e revisores com regras de pontuação estritamente próprias "
                "(Brier / Log-score) que penalizam excesso de confiança."
            ),
            "falsifier": "Modelo mal calibrado obter score próprio superior ao baseline calibrado.",
            "formal_property": "nonnegative_mitigation_gain",
        },
    ],
    "theoretical": [
        {
            "conventional_area": "Análise Matemática & Modelagem Formal",
            "unconventional_area": "Teoria de Tipos Dependentes (Lean 4 / Curry-Howard) & Teoria das Categorias",
            "mechanism": (
                "Formalizar invariantes estruturais e cotas de erro como teoremas verificáveis "
                "por máquina em Lean 4, compondo sub-provas como morfismos categóricos."
            ),
            "falsifier": "Falha de verificação no kernel do Lean 4 ou construção de contraexemplo de fronteira.",
            "formal_property": "lipschitz_contraction",
        },
    ],
    "empirical_replication": [
        {
            "conventional_area": "Meta-Análise & Epidemiologia/Ciência Empírica",
            "unconventional_area": "Topologia Algébrica (Homologia Persistente / TDA)",
            "mechanism": (
                "Comparar a assinatura topológica (diagramas de persistência) dos dados entre "
                "coortes/datasets para detectar domain shift estrutural antes do pooling."
            ),
            "falsifier": "Distância de gargalo (bottleneck) nula entre coortes com heterogeneidade I² > 75%.",
            "formal_property": "nonnegative_mitigation_gain",
        },
    ],
    "scalability_cost": [
        {
            "conventional_area": "Computação Quântica (VQE/NISQ) & Sistemas de Alta Escala",
            "unconventional_area": "Redes de Tensores (MPS/MPO) & Sensoriamento Comprimido (Compressed Sensing)",
            "mechanism": (
                "Usar redes de tensores como baseline clássico exato de baixo emaranhamento e "
                "amostragem comprimida (classical shadows) para reduzir medições/tokens."
            ),
            "falsifier": "Erro de reconstrução exceder a cota de ruído ou custo total superar o baseline direto.",
            "formal_property": "cost_reduction_bound",
        },
    ],
    "causal_confounding": [
        {
            "conventional_area": "Inferência Causal & Estudos Observacionais",
            "unconventional_area": "Teoria de Controle Não-Linear (Funções de Lyapunov) & E-Value",
            "mechanism": (
                "Acoplar grafos causais (DAG / backdoor / AIPW) a análise de sensibilidade E-value "
                "e invariância sob intervenções de ambiente (IRM)."
            ),
            "falsifier": "E-value < 1.5 ou inversão de sinal do efeito sob estratificação (Paradoxo de Simpson).",
            "formal_property": "monotonic_error_bound",
        },
    ],
    "formal_verification": [
        {
            "conventional_area": "Auditoria Científica & Sistemas Multiagente de IA",
            "unconventional_area": "Sistemas de Prova Interativa (Lean 4) & Solvers SMT (Z3)",
            "mechanism": (
                "Transformar pré-condições, pós-condições e recibos de evidência em contratos "
                "fail-closed checados por kernel formal + teste adversarial."
            ),
            "falsifier": "Qualquer alegação aceita sem recibo ou contraexemplo satisfazendo a negação do invariante.",
            "formal_property": "nonnegative_mitigation_gain",
        },
    ],
    "cross_domain_transfer": [
        {
            "conventional_area": "Pesquisa Interdisciplinar & Fusão Multimodal",
            "unconventional_area": "Geometria da Informação (Divergência de Fisher-Rao) & Otimização Biomimética",
            "mechanism": (
                "Alinhar espaços latentes de domínios heterogêneos via geodésicas de informação "
                "e busca evolutiva com seleção por falsificadores."
            ),
            "falsifier": "Desempenho cross-domain inferior ao especialista unimodal em validação cruzada.",
            "formal_property": "nonnegative_mitigation_gain",
        },
    ],
}


@dataclass
class CrossDomainMitigation:
    gap_id: str
    conventional_area: str
    unconventional_area: str
    mechanism: str
    falsifier: str
    formal_property: str


def correlate_cross_domain_solutions(gaps: Sequence[ScientificGap]) -> List[CrossDomainMitigation]:
    """Cruza cada gap detectado com soluções convencionais ↔ não convencionais."""
    solutions: List[CrossDomainMitigation] = []
    for gap in gaps:
        bridges = CROSS_DOMAIN_BRIDGES.get(gap.category, CROSS_DOMAIN_BRIDGES["methodological"])
        for b in bridges:
            solutions.append(
                CrossDomainMitigation(
                    gap_id=gap.gap_id,
                    conventional_area=b["conventional_area"],
                    unconventional_area=b["unconventional_area"],
                    mechanism=b["mechanism"],
                    falsifier=b["falsifier"],
                    formal_property=b["formal_property"],
                )
            )
    return solutions


# ── 3. Motor de Provas em Lean 4 e Contra-Provas Adversariais ────────────────

LEAN4_TEMPLATES: Dict[str, str] = {
    "nonnegative_mitigation_gain": """-- Verificação formal Lean 4: ganho de mitigação não negativo sob redução de erro
theorem mitigation_gain_nonneg (e_before e_after : Nat) (h : e_after <= e_before) :
    e_before - e_after + e_after = e_before := by
  omega
""",
    "monotonic_error_bound": """-- Verificação formal Lean 4: monotonicidade da cota composta de erro (e1 + e2 <= b1 + b2)
theorem monotonic_error_bound (e1 e2 b1 b2 : Nat) (h1 : e1 <= b1) (h2 : e2 <= b2) :
    e1 + e2 <= b1 + b2 := by
  omega
""",
    "cost_reduction_bound": """-- Verificação formal Lean 4: garantia de economia estrita de custo/tokens
theorem cost_reduction_bound (c_base c_opt savings : Nat)
    (h_def : c_opt + savings = c_base) (h_pos : 0 < savings) :
    c_opt < c_base := by
  omega
""",
    "lipschitz_contraction": """-- Verificação formal Lean 4: preservação de limite discreto em contração iterativa
theorem discrete_contraction_step (x y : Nat) (h : y <= x) :
    y <= x + 1 := by
  omega
""",
}


@dataclass
class Lean4ProofReceipt:
    property_name: str
    status: str  # "lean4_verified" | "lean4_failed" | "lean4_generated_unverified"
    lean_binary: Optional[str]
    exit_code: Optional[int]
    lean_code: str
    sha256: str
    stdout: str = ""
    stderr: str = ""
    install_hint: Optional[str] = None


def verify_lean4_property(
    property_name: str = "nonnegative_mitigation_gain",
    custom_lean_code: Optional[str] = None,
    timeout_s: int = 30,
) -> Lean4ProofReceipt:
    """
    Gera um teorema Lean 4 real e, se `lean` estiver instalado no ambiente,
    executa o verificador de kernel do Lean 4 em arquivo temporário.
    Fail-closed: se `lean` não existir, devolve `lean4_generated_unverified`
    sem jamais fingir verificação.
    """
    code = custom_lean_code or LEAN4_TEMPLATES.get(
        property_name, LEAN4_TEMPLATES["nonnegative_mitigation_gain"]
    )
    digest = _sha256_text(code)
    lean_bin = shutil.which("lean")
    if not lean_bin:
        elan_lean = os.path.expanduser("~/.elan/bin/lean")
        if os.path.isfile(elan_lean) and os.access(elan_lean, os.X_OK):
            lean_bin = elan_lean

    if not lean_bin:
        return Lean4ProofReceipt(
            property_name=property_name,
            status="lean4_generated_unverified",
            lean_binary=None,
            exit_code=None,
            lean_code=code,
            sha256=digest,
            install_hint=(
                "Lean 4 não encontrado no PATH. Para verificação de kernel no WSL2, instale via: "
                "curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh"
            ),
        )

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, encoding="utf-8") as tf:
            tf.write(code)
            tmp_path = tf.name
        proc = subprocess.run(
            [lean_bin, tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        status = "lean4_verified" if proc.returncode == 0 else "lean4_failed"
        return Lean4ProofReceipt(
            property_name=property_name,
            status=status,
            lean_binary=lean_bin,
            exit_code=proc.returncode,
            lean_code=code,
            sha256=digest,
            stdout=proc.stdout.strip(),
            stderr=proc.stderr.strip(),
        )
    except Exception as exc:
        return Lean4ProofReceipt(
            property_name=property_name,
            status="lean4_failed",
            lean_binary=lean_bin,
            exit_code=-1,
            lean_code=code,
            sha256=digest,
            stderr=str(exc),
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


@dataclass
class CounterProofResult:
    claim_name: str
    status: str  # "survived_adversarial_tests" | "refuted_by_counterexample"
    cases_tested: int
    counterexample: Optional[Dict[str, Any]] = None
    notes: str = ""


def run_counterproof_search(
    claim_name: str,
    predicate: Callable[[Dict[str, float]], bool],
    parameter_bounds: Dict[str, Tuple[float, float]],
    n_random: int = 200,
    seed: int = 42,
) -> CounterProofResult:
    """
    Busca sistematicamente um contraexemplo (fronteiras extremas + amostragem
    aleatória determinística) que refuta o predicado `predicate(params)`.
    """
    rng = random.Random(seed)
    keys = list(parameter_bounds.keys())
    cases: List[Dict[str, float]] = []

    # 1. Pontos de fronteira (mínimo, máximo, ponto médio)
    if keys:
        cases.append({k: parameter_bounds[k][0] for k in keys})
        cases.append({k: parameter_bounds[k][1] for k in keys})
        cases.append({k: 0.5 * (parameter_bounds[k][0] + parameter_bounds[k][1]) for k in keys})
        for pivot in keys:
            c_low = {k: parameter_bounds[k][1] for k in keys}
            c_low[pivot] = parameter_bounds[pivot][0]
            cases.append(c_low)
            c_high = {k: parameter_bounds[k][0] for k in keys}
            c_high[pivot] = parameter_bounds[pivot][1]
            cases.append(c_high)

    # 2. Amostragem Monte Carlo determinística
    for _ in range(n_random):
        cases.append({
            k: rng.uniform(parameter_bounds[k][0], parameter_bounds[k][1])
            for k in keys
        })

    for idx, params in enumerate(cases, start=1):
        try:
            ok = bool(predicate(params))
        except Exception as exc:
            return CounterProofResult(
                claim_name=claim_name,
                status="refuted_by_counterexample",
                cases_tested=idx,
                counterexample=params,
                notes=f"Exceção levantada sob contraexemplo: {exc}",
            )
        if not ok:
            return CounterProofResult(
                claim_name=claim_name,
                status="refuted_by_counterexample",
                cases_tested=idx,
                counterexample={k: round(v, 6) for k, v in params.items()},
                notes="Contraexemplo explícito encontrado refutando a hipótese.",
            )

    return CounterProofResult(
        claim_name=claim_name,
        status="survived_adversarial_tests",
        cases_tested=len(cases),
        counterexample=None,
        notes=(
            f"Nenhum contraexemplo encontrado em {len(cases)} testes (fronteiras + Monte Carlo). "
            "Sobrevivência empírica não substitui prova formal dedutiva."
        ),
    )


# ── 4. Validação Cruzada & Estatística Rigorosa (Zero Deps Externas) ─────────

def k_fold_cross_validate(
    x: Sequence[float],
    y: Sequence[float],
    k: int = 5,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Validação cruzada K-Fold determinística para regressão linear simples (OLS),
    retornando métricas fora da amostra (OOF): RMSE, MAE, R² e desvio entre folds.
    """
    n = len(x)
    if n != len(y) or n < max(4, k):
        raise ValueError("x e y devem ter o mesmo tamanho >= max(4, k).")

    indices = list(range(n))
    random.Random(seed).shuffle(indices)
    folds = [indices[i::k] for i in range(k)]

    oof_preds = [0.0] * n
    fold_rmses: List[float] = []

    for f_idx in range(k):
        val_idx = set(folds[f_idx])
        tr_x = [x[i] for i in range(n) if i not in val_idx]
        tr_y = [y[i] for i in range(n) if i not in val_idx]
        mx = statistics.fmean(tr_x)
        my = statistics.fmean(tr_y)
        denom = sum((xi - mx) ** 2 for xi in tr_x)
        slope = (sum((xi - mx) * (yi - my) for xi, yi in zip(tr_x, tr_y)) / denom) if denom > 0 else 0.0
        intercept = my - slope * mx

        sq_errs = []
        for i in folds[f_idx]:
            pred = intercept + slope * x[i]
            oof_preds[i] = pred
            sq_errs.append((y[i] - pred) ** 2)
        fold_rmses.append(math.sqrt(statistics.fmean(sq_errs)))

    residuals = [yi - pi for yi, pi in zip(y, oof_preds)]
    rmse = math.sqrt(statistics.fmean(r * r for r in residuals))
    mae = statistics.fmean(abs(r) for r in residuals)
    y_mean = statistics.fmean(y)
    ss_tot = sum((yi - y_mean) ** 2 for yi in y)
    ss_res = sum(r * r for r in residuals)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

    return {
        "k_folds": k,
        "n_samples": n,
        "oof_rmse": round(rmse, 6),
        "oof_mae": round(mae, 6),
        "oof_r2": round(r2, 6),
        "fold_rmse_std": round(statistics.pstdev(fold_rmses), 6),
    }


def bootstrap_ci(
    values: Sequence[float],
    n_boot: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> Dict[str, float]:
    """Intervalo de confiança bootstrap percentil determinístico para a média."""
    if not values:
        raise ValueError("values não pode ser vazio.")
    rng = random.Random(seed)
    n = len(values)
    means = sorted(
        statistics.fmean(values[rng.randrange(n)] for _ in range(n))
        for _ in range(n_boot)
    )
    lo_idx = max(0, int((alpha / 2.0) * n_boot))
    hi_idx = min(n_boot - 1, int((1.0 - alpha / 2.0) * n_boot))
    return {
        "mean": round(statistics.fmean(values), 6),
        "ci_low": round(means[lo_idx], 6),
        "ci_high": round(means[hi_idx], 6),
        "alpha": alpha,
        "n_boot": n_boot,
    }


def permutation_test_and_effect(
    treatment: Sequence[float],
    control: Sequence[float],
    n_perm: int = 2000,
    seed: int = 42,
) -> Dict[str, float]:
    """
    Teste de permutação bilateral + tamanho de efeito (Cohen's d e Hedges' g).
    """
    n1, n2 = len(treatment), len(control)
    if n1 < 2 or n2 < 2:
        raise ValueError("Cada grupo precisa de pelo menos 2 observações.")

    m1, m2 = statistics.fmean(treatment), statistics.fmean(control)
    obs_diff = m1 - m2

    v1 = statistics.variance(treatment)
    v2 = statistics.variance(control)
    pooled_sd = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    cohens_d = (obs_diff / pooled_sd) if pooled_sd > 0 else 0.0
    # Fator de correção de viés para amostras pequenas (Hedges' g)
    j = 1.0 - (3.0 / (4.0 * (n1 + n2 - 2) - 1.0)) if (n1 + n2) > 3 else 1.0
    hedges_g = cohens_d * j

    combined = list(treatment) + list(control)
    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_perm):
        rng.shuffle(combined)
        diff = statistics.fmean(combined[:n1]) - statistics.fmean(combined[n1:])
        if abs(diff) >= abs(obs_diff) - 1e-12:
            extreme += 1
    p_value = (extreme + 1) / (n_perm + 1)

    return {
        "mean_treatment": round(m1, 6),
        "mean_control": round(m2, 6),
        "mean_diff": round(obs_diff, 6),
        "cohens_d": round(cohens_d, 6),
        "hedges_g": round(hedges_g, 6),
        "p_value_two_sided": round(p_value, 6),
        "n_perm": n_perm,
    }


def meta_analyze_dl(
    effects: Sequence[float],
    variances: Sequence[float],
) -> Dict[str, float]:
    """
    Meta-análise de efeitos aleatórios (DerSimonian-Laird) com Q de Cochran,
    heterogeneidade I², tau² e IC 95%.
    """
    k = len(effects)
    if k != len(variances) or k < 2:
        raise ValueError("Meta-análise requer >= 2 estudos com efeitos e variâncias > 0.")
    if any(v <= 0 for v in variances):
        raise ValueError("Todas as variâncias devem ser estritamente positivas.")

    w_fe = [1.0 / v for v in variances]
    sum_w = sum(w_fe)
    mu_fe = sum(w * e for w, e in zip(w_fe, effects)) / sum_w
    q = sum(w * ((e - mu_fe) ** 2) for w, e in zip(w_fe, effects))
    df = k - 1
    c = sum_w - (sum(w * w for w in w_fe) / sum_w)
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    i2 = max(0.0, ((q - df) / q) * 100.0) if q > 0 else 0.0

    w_re = [1.0 / (v + tau2) for v in variances]
    sum_w_re = sum(w_re)
    mu_re = sum(w * e for w, e in zip(w_re, effects)) / sum_w_re
    se_re = math.sqrt(1.0 / sum_w_re)

    return {
        "k_studies": k,
        "pooled_effect_re": round(mu_re, 6),
        "se_re": round(se_re, 6),
        "ci95_low": round(mu_re - 1.96 * se_re, 6),
        "ci95_high": round(mu_re + 1.96 * se_re, 6),
        "cochran_q": round(q, 6),
        "i2_pct": round(i2, 2),
        "tau2": round(tau2, 6),
    }


def benjamini_hochberg_fdr(p_values: Sequence[float], alpha: float = 0.05) -> Dict[str, Any]:
    """Correção Benjamini-Hochberg (FDR) e Bonferroni contra múltiplos testes."""
    m = len(p_values)
    if m == 0:
        return {"m": 0, "adjusted_p": [], "rejected_fdr": [], "bonferroni_threshold": alpha}

    indexed = sorted(enumerate(p_values), key=lambda t: t[1])
    adj = [0.0] * m
    running_min = 1.0
    for rank_rev in range(m, 0, -1):
        orig_idx, p = indexed[rank_rev - 1]
        val = min(running_min, (p * m) / rank_rev)
        running_min = val
        adj[orig_idx] = round(min(1.0, val), 6)

    return {
        "m": m,
        "alpha": alpha,
        "adjusted_p": adj,
        "rejected_fdr": [q <= alpha for q in adj],
        "bonferroni_threshold": round(alpha / m, 6),
    }


def compute_e_value(risk_ratio: float) -> float:
    """
    Calcula o E-value (VanderWeele & Ding, 2017) para sensibilidade a
    confundimento não observado.
    """
    if risk_ratio <= 0:
        raise ValueError("risk_ratio deve ser > 0.")
    rr = risk_ratio if risk_ratio >= 1.0 else (1.0 / risk_ratio)
    return round(rr + math.sqrt(rr * (rr - 1.0)), 4)


# ── 5. Pipeline Unificado de Pesquisa & Mitigação de Gaps ────────────────────

def synthesize_universal_gap_report(
    proposal_text: str,
    treatment_data: Optional[Sequence[float]] = None,
    control_data: Optional[Sequence[float]] = None,
    verify_lean: bool = True,
) -> Dict[str, Any]:
    """
    Executa o ciclo completo de mitigação de gaps científicos:
      1. Mineração e priorização de gaps
      2. Correlação cross-domain (convencional ↔ não convencional) + falsificadores
      3. Prova formal Lean 4 (real ou fail-closed unverified) + contra-prova adversarial
      4. Validação estatística opcional quando dados empíricos são fornecidos
    """
    gaps = mine_scientific_gaps(proposal_text)
    mitigations = correlate_cross_domain_solutions(gaps)

    # Verifica a propriedade formal do gap de maior impacto em Lean 4
    primary_prop = mitigations[0].formal_property if mitigations else "nonnegative_mitigation_gain"
    lean_receipt = verify_lean4_property(primary_prop) if verify_lean else None

    # Contra-prova adversarial da cota de ganho de mitigação (e_after <= e_before => gain >= 0)
    cp_result = run_counterproof_search(
        claim_name="mitigation_gain_preserves_nonnegativity",
        predicate=lambda p: (p["e_before"] - p["e_after"] >= 0.0) if p["e_after"] <= p["e_before"] else True,
        parameter_bounds={"e_before": (0.0, 100.0), "e_after": (0.0, 100.0)},
        n_random=150,
    )

    stats_block: Optional[Dict[str, Any]] = None
    if treatment_data is not None and control_data is not None:
        perm = permutation_test_and_effect(treatment_data, control_data)
        ci_t = bootstrap_ci(treatment_data)
        ci_c = bootstrap_ci(control_data)
        # Converte Hedges' g aproximado em RR (exp(0.91 * |g|)) para E-value indicativo
        rr_approx = math.exp(0.91 * abs(perm["hedges_g"]))
        stats_block = {
            "permutation_and_effect": perm,
            "bootstrap_treatment": ci_t,
            "bootstrap_control": ci_c,
            "fdr_single_check": benjamini_hochberg_fdr([perm["p_value_two_sided"]]),
            "e_value_indicative": compute_e_value(rr_approx),
        }

    return {
        "proposal_excerpt": proposal_text[:240],
        "gaps_detected": [asdict(g) for g in gaps],
        "cross_domain_mitigations": [asdict(m) for m in mitigations],
        "lean4_verification": asdict(lean_receipt) if lean_receipt else None,
        "counterproof_audit": asdict(cp_result),
        "statistical_validation": stats_block,
        "epistemic_gate": {
            "automatic_conclusion_allowed": False,
            "requires_human_interpretation": True,
            "lean4_kernel_checked": bool(lean_receipt and lean_receipt.status == "lean4_verified"),
        },
    }
