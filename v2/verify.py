"""Verify the public v2.1 CSVs, human audit logs, and reproduce headline counts."""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def read_csv(relpath):
    with (ROOT / relpath).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def index(rows, key, size):
    result = {row[key]: row for row in rows}
    require(len(rows) == len(result) == size and "" not in result,
            f"Unexpected size, empty key, or duplicate {key}")
    return result


def counts(rows, key):
    return Counter(row[key] for row in rows)


def main():
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, name = line.split(maxsplit=1)
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        require(actual == expected, f"SHA-256 mismatch: {name}")

    corpus = read_csv("data/dataset_s3_corpus_215_v2.csv")
    studies = index(corpus, "record_id", 215)
    require(counts(corpus, "tier") == {"E1": 91, "E2": 119, "E3": 1, "E4": 4},
            "Unexpected study tiers")
    require(counts(corpus, "in_conservative_170")["Yes"] == 199,
            "Unexpected conservative corpus size")
    require("S-Corpus-030" not in counts(corpus, "Dataset_ID"), "IC1 exclusion missing")

    defenses = read_csv("data/dataset_s4_defenses_112_v2.csv")
    index(defenses, "record_id", 112)
    for row in defenses:
        study = studies.get(row["record_id"])
        require(study and study["tier"] == row["evidence_tier"],
                f"Invalid defense-to-corpus link: {row['record_id']}")
        require(study["role"] == row["defense_role"]
                and study["claimed_classes"] == row["classes_claimed"]
                and study["evaluated_classes"] == row["classes_evaluated"],
                f"Corpus/defense parity mismatch: {row['record_id']}")
    require(counts(defenses, "in_conservative_84")["Yes"] == 102,
            "Unexpected conservative defense count")
    status = index(read_csv("audits/DEFENSE_CODING_STATUS_n112.csv"), "record_id", 112)
    require({(r["Dataset_ID"], r["record_id"]) for r in status.values()}
            == {(r["Dataset_ID"], r["record_id"]) for r in defenses}
            and counts(status.values(), "coding_status")["single_coded"] == 24,
            "Unexpected defense coding status")
    # v2.1 adjudicated counts after n=26 blind dual-coding of single-coded baseline defenses:
    # S-Def-11, S-Def-15, S-Def-40 -> L0; S-Def-67 -> adaptive=Yes; 88/112 (78.6%) dual-coded/audited.
    require(counts(defenses, "maturity_level") == {"L0": 23, "L1": 87, "L2": 2},
            f"Unexpected defense maturity counts: {counts(defenses, 'maturity_level')}")
    require(counts(defenses, "adaptive_evaluation")["Yes"] == 7,
            f"Unexpected adaptive defense count: {counts(defenses, 'adaptive_evaluation')['Yes']}")

    advisories = read_csv("data/dataset_temporal_E4_256.csv")
    index(advisories, "HO", 256)
    require(counts(advisories, "decision") == {"Include E4": 216, "Exclude": 40},
            "Unexpected screening counts")
    require(sum(row["decision"] == "Exclude" and row["exclusion_code"].startswith("G6 ")
                for row in advisories) == 7, "Unexpected G6 exclusions")
    eligible = [row for row in advisories if row["decision"] == "Include E4"]
    require(counts(eligible, "absorbed") == {"Yes": 136, "Partial": 53, "No": 27},
            "Unexpected temporal coverage counts")
    require(all("2026-09-26" <= row["published"] <= "2026-11-16" for row in eligible),
            "Advisory date outside temporal window")
    clusters = defaultdict(set)
    for row in eligible:
        clusters[row["cluster_primary"]].add(row["absorbed"])
    require(len(clusters) == 137 and "" not in clusters, "Unexpected cluster count")
    require(sum(fits == {"Yes"} for fits in clusters.values()) == 90,
            "Unexpected direct-fit cluster count")
    require(sum("No" not in fits for fits in clusters.values()) == 123,
            "Unexpected extension-inclusive cluster count")

    # Verify revision audit tables
    require(len(read_csv("audits/COMPLETED_1_P1.1_Advisory_Manual_Audit_n52.csv")) == 52, "Expected 52 advisory audit rows")
    require(len(read_csv("audits/COMPLETED_2_P1.2_Baseline_Defenses_DualCode_n26.csv")) == 26, "Expected 26 defense dual-code rows")
    require(len(read_csv("audits/ADJUDICATION_LOG_P1.2_n26.csv")) == 26, "Expected 26 defense adjudication log rows")
    require(len(read_csv("audits/COMPLETED_3_P1.4_Baseline_Sole_Exclusions_Audit_n50.csv")) == 50, "Expected 50 sole-exclusion audit rows")
    require(len(read_csv("audits/COMPLETED_4_P2.2_Gap_Ranking_Rubric_MultiAuthor.csv")) == 6, "Expected 6 gap-rubric rows")

    print("Verified v2.1: 215 corpus records, 112 defenses (L0=23, L1=87, L2=2; 7 adaptive; 88/112 dual-coded),")
    print("216 of 256 eligible advisories (136 direct, 53 partial, 27 residue), and all 4 human audit artifacts.")


if __name__ == "__main__":
    main()
