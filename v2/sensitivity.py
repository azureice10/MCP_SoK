"""Monte Carlo sensitivity analyses of the revised manuscript (standard library only).

1. Defense coding (Sections 6.5 and S5): perturbs the 24 defenses that remain
   single-coded, using the disagreement rates observed in the blind dual-coding
   audit of 26 defenses.
2. Gap ranking (Sections 8.2 and S8): draws random criterion weights for G1-G6.

Model for part 1. In each trial every single-coded L1 record moves to L0 with
probability p(L1->L0). Otherwise a "No" adaptive flag becomes "Yes" with
probability p(adaptive), each evaluated class is dropped with probability
p(drop), and each other class is added with probability p(add). The other 88
records stay fixed.

Assumptions. Single-coded L0 records are not perturbed, because the audit saw no
L0->L1 change. Grades above L1 are not simulated, because neither coder assigned
any; the count of structural defenses at L2 or above is therefore constant by
construction and is not a simulation result.

--audited-codes selects the codes of the 26 audited records:
  adjudicated  final v2.1 codes (default)
  coder2       second coder's codes before adjudication

Usage: python v2/sensitivity.py [--audited-codes coder2] [--trials N] [--seed N]
"""
import argparse
import csv
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLASSES = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3", "C4",
           "C5", "C6", "C7", "D1", "D2", "D3"]
TOP5 = ["A1", "A2", "C1", "C5", "D1"]
GAP = ["A3", "B3", "C2", "C4", "C6", "C7", "D2"]


def read_csv(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def classes(text):
    return {item for item in text.split(";") if item in CLASSES}


def interval(values):
    """Median and 2.5th/97.5th percentiles, by order statistics."""
    ordered = sorted(values)
    n = len(ordered)
    return ordered[int(0.025 * n)], ordered[n // 2], ordered[int(0.975 * n)]


def observed_rates(audit):
    first_l1 = [row for row in audit if row["C1_maturity"] == "L1"]
    joint = [row for row in first_l1 if row["C2_maturity"] == "L1"]
    both = only_first = only_second = neither = 0
    for row in joint:
        one, two = classes(row["C1_classes_eval"]), classes(row["C2_classes_eval"])
        both += len(one & two)
        only_first += len(one - two)
        only_second += len(two - one)
        neither += len(CLASSES) - len(one | two)
    return {
        "p(L1->L0)": (sum(row["C2_maturity"] == "L0" for row in first_l1), len(first_l1)),
        "p(adaptive)": (sum(row["C1_adaptive"] == "No" and row["C2_adaptive"] == "Yes"
                            for row in joint), len(joint)),
        "p(drop)": (only_first, both + only_first),
        "p(add)": (only_second, only_second + neither),
    }


def defense_sensitivity(audited_codes, trials, seed):
    audit = read_csv("audits/ADJUDICATION_LOG_P1.2_n26.csv")
    status = {row["Dataset_ID"]: row["coding_status"]
              for row in read_csv("audits/DEFENSE_CODING_STATUS_n112.csv")}
    rates = observed_rates(audit)
    p_l0, p_adaptive, p_drop, p_add = (a / b for a, b in rates.values())
    second = {row["Dataset_ID"]: row for row in audit} if audited_codes == "coder2" else {}

    fixed, fixed_classes, single = Counter(), Counter(), []
    for row in read_csv("data/dataset_s4_defenses_112_v2.csv"):
        key = row["Dataset_ID"]
        level, adaptive = row["maturity_level"], row["adaptive_evaluation"]
        evaluated = classes(row["classes_evaluated"])
        if key in second:
            level, adaptive = second[key]["C2_maturity"], second[key]["C2_adaptive"]
            evaluated = classes(second[key]["C2_classes_eval"])
        if status[key] == "single_coded" and level == "L1":
            single.append((adaptive, evaluated))
        else:
            fixed[level] += 1
            fixed["adaptive"] += adaptive == "Yes"
            fixed_classes.update(evaluated)

    rng = random.Random(seed)
    l1, l0, adaptive_counts = [], [], []
    per_class = {name: [] for name in CLASSES}
    separated = 0
    for _ in range(trials):
        totals, counts = Counter(fixed), Counter(fixed_classes)
        for adaptive, evaluated in single:
            if rng.random() < p_l0:
                totals["L0"] += 1
                continue
            totals["L1"] += 1
            if adaptive == "Yes" or rng.random() < p_adaptive:
                totals["adaptive"] += 1
            for name in CLASSES:
                draw = rng.random()
                if (draw >= p_drop) if name in evaluated else (draw < p_add):
                    counts[name] += 1
        l1.append(totals["L1"])
        l0.append(totals["L0"])
        adaptive_counts.append(totals["adaptive"])
        for name in CLASSES:
            per_class[name].append(counts[name])
        separated += min(counts[c] for c in TOP5) > max(counts[c] for c in GAP)

    n_single = sum(value == "single_coded" for value in status.values())
    print(f"1. DEFENSE CODING ({trials:,} trials, seed {seed}, audited codes: {audited_codes})")
    print(f"   {n_single} single-coded records, {len(single)} of them L1 and perturbed")
    print("   Observed rates: " + ", ".join(
        f"{name} = {a}/{b} = {a / b:.3f}" for name, (a, b) in rates.items()))
    for label, values in (("L1", l1), ("L0", l0)):
        low, mid, high = interval(values)
        print(f"   {label}: 95% interval {low / 112:.1%}-{high / 112:.1%}, median {mid / 112:.1%}")
    low, _, high = interval(adaptive_counts)
    print(f"   Adaptive: 95% interval [{low}, {high}] of 112")
    start = Counter(fixed_classes)
    for _, evaluated in single:
        start.update(evaluated)
    bounds = {name: interval(per_class[name]) for name in CLASSES}
    print("   Class: unperturbed count, 95% interval")
    for name in CLASSES:
        print(f"     {name}: {start[name]:2d}  [{bounds[name][0]}, {bounds[name][2]}]")
    for label, group in (("Top-5 classes", TOP5), ("Gap classes", GAP)):
        print(f"   {label} ({', '.join(group)}): intervals span "
              f"[{min(bounds[c][0] for c in group)}, {max(bounds[c][2] for c in group)}]")
    print(f"   Every top-5 class above every gap class in {separated / trials:.1%} of trials")


def gap_sensitivity(trials, seed):
    criteria = ["Prevalence_Exposure", "Exploitability", "Security_Impact",
                "Structural_Defense_Deficit", "Tractability"]
    scores = {row["Gap_ID"].split()[0]: [
        (float(row["Rater1_" + c].split()[0]) + float(row["Rater2_" + c].split()[0])) / 2
        for c in criteria] for row in read_csv("audits/COMPLETED_4_P2.2_Gap_Ranking_Rubric_MultiAuthor.csv")}
    rng = random.Random(seed)
    print(f"\n2. GAP RANKING ({trials:,} weight vectors per distribution, seed {seed})")
    for alpha in (1.0, 3.0):
        tiers = first = 0
        for _ in range(trials):
            draws = [rng.gammavariate(alpha, 1.0) for _ in criteria]
            total = sum(draws)
            value = {gap: sum(w / total * s for w, s in zip(draws, row))
                     for gap, row in scores.items()}
            tiers += min(value[g] for g in ("G1", "G2", "G3", "G4")) > max(value["G5"], value["G6"])
            first += value["G1"] == max(value.values())
        print(f"   Dirichlet({alpha:.0f}): Tier 1 above Tier 2 in {tiers / trials:.1%}, "
              f"G1 first in {first / trials:.1%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Monte Carlo sensitivity analyses")
    parser.add_argument("--audited-codes", choices=["adjudicated", "coder2"], default="adjudicated")
    parser.add_argument("--trials", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261222)
    options = parser.parse_args()
    defense_sensitivity(options.audited_codes, options.trials, options.seed)
    gap_sensitivity(options.trials, options.seed)
