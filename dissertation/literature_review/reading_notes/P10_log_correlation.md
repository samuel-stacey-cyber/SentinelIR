# P10 — `A Systematic Literature Review of Log-Correlation Tools for Cyberattack Detection and Prediction in Large Networks`

## Reference and Reading Status

- Authors: `Chuah, Edward`, `Kalutarage, Harsha`, `Tasdemir, Kasim`, `Abrham, Atnafu`, `Maple, Carsten`
- Year: 2025
- Venue: `Journal of Information Security and Applications, 92, Article 104096`
- Source type: `Peer-reviewed journal systematic literature review`
- DOI / link: https://doi.org/10.1016/j.jisa.2025.104096
- Reading status: `Screened + targeted review completed`
- Sections read: `Abstract, Methodology, Quality Model, Results & Discussion`
- Date notes last updated: 02/12/2026

## Discovery

- Search date: 02/12/2026
- Search platform / discovery method: `Google Scholar`
- Exact search terms, if applicable: `review log correlation cyberattack detection`
- Search log entry: 10

## Initial Screening — Is It Worth Reviewing?

- Which part of SentinelIR does it relate to?
  - RQ1 — Literature and design justification: 8/10
    - Directly motivates multi-source log correlation over single-source log detection
    - Highlights recurring operational failure modes in log-correlation tools (missing values, spurious joins, threshold sensitivity, and inconsistent evaluation metrics)
    - Directly justifies SentinelIR's design requirement to retain/count missing or conflicting matches and fix thresholds prior to formal evaluation
  - RQ2 — Detection using combined logs: 6/10
    - Synthesises 62 studies on multi-source log correlation for cyberattack detection
    - Broadens the evidence base from individual detectors to evidence-integration reliability
    - However, focuses on large enterprise/distributed networks rather than controlled HTTP-access vs. application-authentication log comparisons
  - RQ3 — Investigation and response guidance: 2/10
    - Discusses alert volume, false positives and multi-step attack reconstruction, which indirectly relates to analyst triage
    - Does not evaluate human response-plan quality or actionable investigation guidance
- What could this paper help me understand or decide?
  - Which data-quality and correlation failure modes must be explicitly measured alongside precision and recall
  - Why correlation thresholds and matching rules must be fixed before running formal evaluation
  - How to bound SentinelIR's contribution (controlled HTTP + auth log comparison vs. large-network correlation frameworks)
- Decision: `Keep for detailed reading -> completed sufficiently for review`
- Reason for decision:
  - Strong RQ1/RQ2 methodological source for log-correlation quality criteria and evaluation design
  - Complements P02, P03 and P06 by shifting focus from single-dataset detector scores to the reliability of evidence integration

## Definitions, Abbreviations and Measures

- Term / abbreviation:
  - `Log correlation`
    - Linking events across multiple heterogeneous log sources (e.g., network, system, application, authentication) using shared identifiers, timestamps or causal rules to reconstruct multi-step attacks and reduce single-source ambiguity
  - `Spurious relationships (false correlations)`
    - Unrelated events mistakenly linked together due to loose time windows, shared dynamic IPs, or weak join keys—producing false-positive alerts
  - `Missing / incomplete log values`
    - Absent fields (such as missing request IDs, unlogged authentication outcomes, or clock skew) that break multi-source joins and cause missed detections or fallback to single-source rules
  - `Correlation threshold`
    - The fixed numeric or temporal boundary (e.g., failure count within a time window) determining when correlated events trigger an alert

---

## 1. What Problem Does It Address?

- Research question or aim:
  - How effective are existing system log-correlation tools for cyberattack detection and prediction in large networks, and what data, methodological and evaluation gaps limit their practical reliability?
- Claimed limitation in previous work:
  - Single-source log analysis is increasingly insufficient against multi-step attacks, yet existing surveys rarely evaluate log-correlation tools systematically against real-world data imperfections (missing fields, noise, threshold tuning) and evaluation consistency
- Main contribution, in my own words:
  - Screens 4,599 candidate publications down to 62 primary studies and establishes a multi-attribute quality model (covering missing values, spurious correlations, threshold selection, dataset realism, and evaluation metrics) to benchmark log-correlation approaches
- Relevant page / section: `Abstract; Sections 1–4 (Journal of Information Security and Applications, Vol. 92, Article 104096)`

## 2. How Did They Investigate It?

- Study approach:
  - Systematic Literature Review (SLR) following structured screening criteria across major computer-science and cybersecurity databases
  - Initial search retrieved `4,599` articles; title/abstract screening and full-text eligibility checks narrowed the corpus to `62` primary studies on log-correlation tools
  - The quality model comprises six attributes: spurious relationships, missing values in the data, correlation threshold value, bias and variance, anomalies in the data, and evaluation metrics.
- Setting: `Secondary synthesis of 62 academic studies targeting large-scale enterprise, cloud and network environments`
- Dataset or participants:
  - Corpus of `62` peer-reviewed studies selected from `4,599` initial records (no primary human participants or live network deployment conducted by the authors)
- Sample size and unit of analysis:
  - `n = 62` primary log-correlation studies (unit of analysis: individual log-correlation tool / detection framework)
- Baseline / comparison conditions:
  - Compared rule-based, statistical, graph-based and machine-learning correlation approaches across shared quality dimensions rather than re-running tools on a single benchmark dataset
- Ground truth or assessment criteria:
  - Six-attribute quality evaluation framework assessing how each study handles incomplete logs, join accuracy, threshold justification, and metric reporting
- Evaluation measures:
  - Presence/rigour of standard detection metrics (precision, recall, false-positive rate, F1-score), dataset availability/realism, and explicit treatment of missing values and threshold sensitivity
- Identified limitations:
  - Relies on reported outcomes across heterogeneous studies rather than empirical re-testing on identical logs
  - Focuses on large-scale network architectures rather than lightweight, single-application HTTP and authentication log correlation

## 3. What Did They Find?

### Finding 1 — Single-Source Limits & Evidence-Integration Failure Modes

- Main finding, in my own words:
  - Combining multiple log sources improves context over isolated logs, but correlation reliability frequently degrades when real-world logs contain missing fields, unaligned timestamps, or poorly justified thresholds
  - Many reviewed studies report high headline detection scores on clean or synthetic datasets without accounting for broken joins or reporting how missing/conflicting records are handled
- Relevant page / section: `Results & Discussion (Quality Model Analysis)`

### Finding 2 — Threshold Sensitivity & Evaluation Inconsistency

- Main finding, in my own words:
  - The review includes correlation threshold value as a quality attribute. Verify the full-text passage before asserting that studies commonly tuned thresholds on test data. Freezing thresholds after piloting is SentinelIR’s proposed safeguard, not a finding established by this summary.
  - Inconsistent reporting of false positives, missing-data exclusions and evaluation metrics prevents direct comparison across correlation tools
- Relevant page / section: `Results & Discussion (Evaluation Metrics & Thresholds)`

---

## RQ1 — Literature and Design Justification

- Supported limitation + source location -> design / evaluation decision it informs:
  - Reviewed log-correlation tools frequently overlook missing/conflicting joins and tune thresholds post-hoc (`Chuah et al., 2025, Quality Model & Discussion`)
  - For SentinelIR -> retain episodes with missing or conflicting request-ID matches, fall back to access-only evidence where applicable, count correlation failures separately alongside detection errors, and fix thresholds/windows after piloting before formal evaluation
- What would SentinelIR still need to test?
  - Whether combining HTTP access logs with application authentication logs improves precision and recall over HTTP access logs alone under controlled, independently verified episodes

## RQ2 — Detection Using Combined Logs

- Direct comparison or indirect evidence?
  - Indirect evidence -> synthesises multi-source log-correlation literature broadly, without testing SentinelIR's specific HTTP-access vs. combined-authentication-log configuration
- Implication for log sources / scenarios / thresholds / evaluation:
  - Supports using non-secret request IDs to join HTTP and authentication logs while explicitly tracking unmatched/conflicting episodes
  - Reinforces fixing rule differences, windows and thresholds after piloting rather than tuning on formal evaluation runs

## RQ3 — Investigation and Response Guidance

- Implication for guidance / response-plan assessment:
  - Indirect -> shows that spurious correlations inflate false alerts for analysts, supporting SentinelIR's rule that alerts prompt investigation rather than confirming compromise
- Does it assess users' plans, tool outputs, behaviour or opinions?
  - Tool outputs / literature synthesis only -> does not assess human response plans, user behaviour or guidance effectiveness

## Final Takeaway and Next Action

- One-sentence takeaway -> contribution + what remains unproven: The review provides a framework for assessing log-correlation quality, supporting explicit treatment of missing data, spurious relationships and thresholds; it does not establish that SentinelIR’s combined logs will outperform access-only detection.
