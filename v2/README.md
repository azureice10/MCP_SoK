# MCP_SoK Replication Package — Version 2.1 (Revision Release)

This directory contains the canonical v2.1 dataset tables, verification script, SHA-256 checksums, and all four non-AI human validation/audit logs accompanying the revised manuscript *Security of the Model Context Protocol in Agentic AI Systems: A Systematization of Knowledge on Threats, Trust Boundaries, and Defense Mechanisms* (*AI and Security Convergence*, AISC12351).

## Contents
- `data/dataset_s3_corpus_215_v2.csv`: 215 MCP-specific synthesis studies (91 E1, 119 E2, 1 E3, 4 E4; 199 conservative).
- `data/dataset_s4_defenses_112_v2.csv`: 112 coded defense records reconciled to v2.1 after blind dual-coding of 26/50 previously single-coded baseline defenses (88/112 = 78.6% dual-coded/audited; L0=23, L1=87, L2=2, L3=0; 7/112 adaptive; 0/64 structural L2+).
- `data/dataset_temporal_E4_256.csv`: 256 screened temporal advisories (216 eligible: 136 direct as-written [63.0%], 53 extension-inclusive [87.5%], 27 residue).
- `audits/COMPLETED_1_P1.1_Advisory_Manual_Audit_n52.csv`: Non-AI manual audit of 52/256 (20.3%) temporal advisories.
- `audits/COMPLETED_2_P1.2_Baseline_Defenses_DualCode_n26.csv` & `audits/ADJUDICATION_LOG_P1.2_n26.csv`: Blind full-text dual-coding of 26/50 single-coded baseline defenses and PDF-verified adjudication log.
- `audits/COMPLETED_3_P1.4_Baseline_Sole_Exclusions_Audit_n50.csv`: Blind audit of 50/161 remaining baseline sole exclusions (0/50 reinstated; 0/134 combined with v1 Audit 2).
- `audits/COMPLETED_4_P2.2_Gap_Ranking_Rubric_MultiAuthor.csv`: Independent 2-author 5-criterion scoring rubric for threat-specific research gaps G1–G6 (Meta-Gap M0 separated).
- `audits/DEFENSE_CODING_STATUS_n112.csv`: Coding status of each of the 112 defenses (88 dual-coded or audited, 24 single-coded).
- `sensitivity.py`: Monte Carlo sensitivity of the defense counts to the 24 single-coded records, and weight sensitivity of the gap ranking. The default uses the adjudicated v2.1 codes; `--audited-codes coder2` uses the second coder's codes before adjudication. The two differ only in the A2 interval ([36, 42] and [35, 41]).
- `verify.py`: Reproduces all headline counts and verifies SHA-256 integrity.

## Verification
```bash
python verify.py
python sensitivity.py
```
