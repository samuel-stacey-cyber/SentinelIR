# P08 — `99% False Positives: A Qualitative Study of SOC Analysts’ Perspectives on Security Alarms`

## Reference and Reading Status

- Authors: `Alahmadi, Bushra A.`, `Axon, Louise`, `Martinovic, Ivan`
- Year: 2022
- Venue: `31st USENIX Security Symposium (USENIX Security 22), pp. 2783–2800`
- Source type: `Peer-reviewed conference paper`
- DOI / link: https://www.usenix.org/conference/usenixsecurity22/presentation/alahmadi
- Reading status: `Screened + targeted review completed`
- Sections read: `Abstract, Introduction, Methodology, Results (RQ1–RQ4) & Discussion`
- Date notes last updated: 02/12/2026

## Discovery

- Search date: 01/12/2026
- Search platform / discovery method: `USENIX`
- Exact search terms, if applicable: `soc analysts perspective evaluation`
- Search log entry: 08

## Initial Screening — Is It Worth Reviewing?

- Which part of SentinelIR does it relate to?
  - RQ1 — Literature and design justification: 8/10
    - Separates technical detector correctness from operational alarm usefulness
    - Shows that many reported "false positives" are actually valid alerts triggered by benign/legitimate activity lacking contextual explanation
    - Directly supports SentinelIR's core design rule: alerts prompt investigation rather than confirming compromise, and guidance must include contextual verification checks
  - RQ2 — Detection using combined logs: 4/10
    - Highlights that loosely written single-source rules and missing operational context inflate benign triggers
    - Indirectly motivates pairing HTTP access logs with authentication context, though it does not run controlled detector benchmarks
  - RQ3 — Investigation and response guidance: 7/10
    - Identifies why analysts struggle to validate alarms (black-box alerts, missing context, over-broad thresholds) and proposes the REACT properties (Reliable, Explainable, Analytical, Contextual, Transferable)
    - However, focuses on practitioner perceptions rather than scoring user response plans with vs. without guidance
- What could this paper help me understand or decide?
  - Why SentinelIR must separate alert generation from compromise confirmation
  - What contextual cues (alternative explanations, missing-evidence checks) help investigators distinguish benign lookalikes from true attacks
- Decision: `Keep for detailed reading -> completed sufficiently for review`
- Reason for decision:
  - Key RQ1/RQ3 source explaining the gap between detector accuracy and human alarm interpretation

## Definitions, Abbreviations and Measures

- Term / abbreviation:
  - `Benign triggers (benign true positives)`
    - Alarms that accurately match a detection rule/signature (technically true detections) but are caused by legitimate user, admin or business activity rather than an attack
  - `Alarm validation`
    - The human-centric triage process of cross-referencing raw alerts against logs, asset context and operational knowledge to decide whether an alert requires escalation or closure
  - `REACT model`
    - Five properties proposed by the authors for actionable security alarms: **R**eliable, **E**xplainable, **A**nalytical, **C**ontextual, and **T**ransferable

---

## 1. What Problem Does It Address?

- Research question or aim:
  - How do SOC analysts validate security alarms in practice, what do they actually mean by "false positives", and what limitations in current alerting tools hinder effective alarm triage?
- Claimed limitation in previous work:
  - Prior research treats false positives purely as a technical classification metric to be minimised algorithmically, overlooking how analysts interpret alarms and why technically valid alerts still waste investigation effort
- Main contribution, in my own words:
  - Combines a practitioner survey (`n = 20`) and semi-structured interviews (`n = 21` across 7 SOCs) to show that many reported "false positives" are actually **benign triggers**—valid rule matches lacking sufficient operational context for rapid human validation
- Relevant page / section: `Abstract; Sections 1, 5–8 (USENIX Security 22, pp. 2783–2800)`

## 2. How Did They Investigate It?

- Study approach:
  - Mixed-methods qualitative study combining an online practitioner survey (`n = 20`) with semi-structured interviews (`n = 21` analysts across 7 different SOCs, including internal and MSSP teams)
  - Thematic qualitative coding of analyst workflows, alarm validation steps, tool pain points and desired alarm properties
- Setting: `Operational Security Operations Centres (7 SOCs across internal enterprise and MSSP environments)`
- Dataset or participants:
  - `20` survey respondents + `21` interviewed SOC analysts across `7` organisations
- Sample size and unit of analysis:
  - `n = 20` survey participants; `n = 21` interview participants (unit of analysis: SOC analyst alarm-validation practice)
- Baseline / comparison conditions:
  - Cross-organisational qualitative comparison across SOC structures (internal vs. managed SOCs) and analyst tiers rather than an experimental A/B intervention
- Ground truth or assessment criteria:
  - Qualitative thematic saturation across interview transcripts and survey responses
- Evaluation measures:
  - Self-reported triage workflows, perceived causes of false positives, tool limitations, and desired alarm characteristics (synthesised into the REACT framework)
- Identified limitations:
  - Relies on practitioner self-reports and interviews rather than controlled task scoring or log-replay experiments
  - Findings reflect professional SOC analysts with institutional tacit knowledge, limiting direct transfer to student investigators in a controlled CTF environment

## 3. What Did They Find?

### Finding 1 — Benign Triggers vs. Technical False Positives

- Main finding, in my own words:
  - Analysts routinely label alarms as "false positives" even when the signature fired accurately on the underlying event, because the underlying behaviour was legitimate (e.g., admin scripts, scanners, benign user errors)
  - Technical detector accuracy alone therefore fails to guarantee operational usefulness if the investigator cannot verify intent and context
- Relevant page / section: `Section 5–6 (pp. 2788–2793)`

### Finding 2 — Black-Box Alerts & Missing Context

- Main finding, in my own words:
  - Existing IDS/SIEM alerts lack explainability and fail to surface the surrounding evidence needed to rule out benign explanations, forcing analysts to manually hunt across separate logs
  - Effective alarms need clear explanations of *why* the rule triggered alongside contextual cues to guide verification
- Relevant page / section: `Section 7–8 (pp. 2793–2798)`

---

## RQ1 — Literature and Design Justification

- Supported limitation + source location -> design / evaluation decision it informs:
  - Valid alerts triggered by benign activity are routinely misread when tools omit surrounding context and explanation (`Alahmadi et al., 2022, Sections 6–7`)
  - For SentinelIR -> explicitly separate alert generation from compromise confirmation, include benign lookalikes (password mistakes, success after failures) in test scenarios, and design guidance to prompt alternative explanations and missing-evidence checks
- What would SentinelIR still need to test?
  - Whether providing contextual investigation guidance measurably improves the completeness and technical appropriateness of users' written response plans

## RQ2 — Detection Using Combined Logs

- Direct comparison or indirect evidence?
  - Indirect -> shows that single-source rules without authentication/operational context generate benign triggers, motivating combined HTTP + authentication logs without testing them directly
- Implication for log sources / scenarios / thresholds / evaluation:
  - Supports including benign password mistakes and post-failure legitimate logins alongside attacks in RQ2 scenarios

## RQ3 — Investigation and Response Guidance

- Implication for guidance / response-plan assessment:
  - Directly supports RQ3's scoring criteria: checking whether participants verify evidence and consider alternative explanations rather than treating an alert as automatic proof of compromise
- Does it assess users' plans, tool outputs, behaviour or opinions?
  - Opinions and self-reported workflows -> does not score written response plans under matched guidance vs. no-guidance conditions

## Final Takeaway and Next Action

- One-sentence takeaway -> contribution + what remains unproven:
  - Alahmadi et al. (2022) show that technically valid alarms often stem from benign activity and require contextual explanation to be useful -> this justifies SentinelIR's benign-lookalike scenarios and verification-focused guidance, while leaving measurable improvements in user response-plan quality untested.
- Role in my review:
  - Key RQ1/RQ3 source bridging detector accuracy and human alarm interpretation in Section 3.2
- Matrix updated: `Yes`
- Relevant connection added to synthesis notes: `Yes`
