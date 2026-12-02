# P09 — `Do You Play It by the Books? A Study on Incident Response Playbooks and Influencing Factors`

## Reference and Reading Status

- Authors: `Schlette, Daniel`, `Empl, Philip`, `Caselli, Marco`, `Schreck, Thomas`, `Pernul, Günther`
- Year: 2024
- Venue: `2024 IEEE Symposium on Security and Privacy (SP), pp. 3625–3643`
- Source type: `Peer-reviewed conference paper`
- DOI / link: https://doi.org
- Reading status: `Screened + targeted review completed`
- Sections read: `Abstract, Introduction, Methodology, Playbook Analysis, Survey/Interviews & Discussion`
- Date notes last updated: 02/12/2026

## Discovery

- Search date: 01/12/2026
- Search platform / discovery method: `IEEE`
- Exact search terms, if applicable: `incident response playbooks`
- Search log entry: 09

## Initial Screening — Is It Worth Reviewing?

- Which part of SentinelIR does it relate to?
  - RQ1 — Literature and design justification: 8/10
    - Demonstrates across 1,217 real-world playbooks that incident-response guidance suffers from inconsistent structure, ambiguous definitions and heavy reliance on local adaptation
    - Complements P07 (Stevens et al., 2022) by scaling from a single-organisation field study to a broad cross-industry empirical analysis
  - RQ2 — Detection using combined logs: 1/10
    - Mentions detection triggers and SIEM/SOAR integration as playbook inputs, but does not evaluate detection precision/recall or log correlation
  - RQ3 — Investigation and response guidance: 7/10
    - Shows that generic playbooks cannot be applied off-the-shelf without case-specific tailoring and clear action triggers
    - However, examines playbook artefacts and practitioner perceptions rather than comparing user response plans with vs. without guidance
- What could this paper help me understand or decide?
  - Why SentinelIR's guidance must be tailored directly to the specific evidence in each case rather than offering generic boilerplate playbooks
  - Why case-specific conditional actions and verification prompts are needed
- Decision: `Keep for detailed reading -> completed sufficiently for review`
- Reason for decision:
  - Strong RQ1/RQ3 empirical source quantifying playbook variation and adaptation needs across organisations

## Definitions, Abbreviations and Measures

- Term / abbreviation:
  - `Incident response playbook`
    - A documented, repeatable workflow specifying detection triggers, investigation steps, containment/remediation actions and roles for handling a specific security incident
  - `SOAR (Security Orchestration, Automation, and Response)`
    - Platforms that execute machine-readable playbooks (e.g., CACAO) to automate or guide incident-response workflows
  - `Playbook adaptation / tailoring`
    - Modifying generic community or vendor playbook templates to fit local systems, available log evidence and organisational procedures

---

## 1. What Problem Does It Address?

- Research question or aim:
  - How are incident-response playbooks structured and used in practice across organisations, what ambiguities exist in their content, and what factors influence their adoption and effectiveness?
- Claimed limitation in previous work:
  - Prior studies examined small sets of playbooks or single organisations, leaving broader industry-wide variations in playbook structure, completeness and adaptation requirements unquantified
- Main contribution, in my own words:
  - Analyses `1,217` incident-response playbooks alongside a practitioner survey (`n = 147`) and expert interviews (`n = 9`), showing substantial inconsistency in playbook definitions/content and proving that available playbooks require significant case-specific adaptation before use
- Relevant page / section: `Abstract; Sections 1, 3–6 (2024 IEEE Symposium on Security and Privacy, pp. 3625–3643)`

## 2. How Did They Investigate It?

- Study approach:
  - Three-part empirical study combining:
    1. Large-scale structural and content analysis of `1,217` publicly available and industry incident-response playbooks (including SOAR repositories and community templates)
    2. Quantitative/qualitative online survey of `147` security practitioners
    3. In-depth semi-structured interviews with `9` incident-response experts
- Setting: `Cross-industry empirical analysis of public/vendor playbook repositories and practitioner survey/interviews`
- Dataset or participants:
  - `1,217` incident-response playbooks; `147` survey participants; `9` interviewed experts
- Sample size and unit of analysis:
  - `n = 1,217` playbooks; `n = 147` survey respondents; `n = 9` interviewees (unit of analysis: playbook artefact structure and organisational playbook practice)
- Baseline / comparison conditions:
  - Compared playbook formats, action types, automation levels and structural elements across repositories rather than running a controlled user experiment
- Ground truth or assessment criteria:
  - Structured taxonomy of playbook components (triggers, investigation steps, response phases, roles, tool integrations)
- Evaluation measures:
  - Frequency and completeness of structural playbook elements, practitioner-reported usage barriers, and influencing factors
- Identified limitations:
  - Analysed static playbook repositories and practitioner self-reports rather than observing or scoring human response plans under controlled guidance vs. no-guidance conditions

## 3. What Did They Find?

### Finding 1 — High Structural Variation & Ambiguity

- Main finding, in my own words:
  - Across `1,217` playbooks, terminology, granularity and required steps vary widely—many omit clear triggering conditions, verification checks or decision branches
  - Practitioners disagree on what constitutes a complete playbook, creating ambiguity during live incident handling
- Relevant page / section: `Section 4 (pp. 3630–3635)`

### Finding 2 — Off-the-Shelf Playbooks Require Adaptation

- Main finding, in my own words:
  - Survey (`n = 147`) and interview (`n = 9`) findings confirm that generic playbooks cannot simply be followed "by the book"; responders must adapt guidance to local logs, tools and incident context
  - Without environment-specific detail, generic guidance slows triage or leaves responders uncertain about concrete next steps
- Relevant page / section: `Section 5–6 (pp. 3635–3641)`

---

## RQ1 — Literature and Design Justification

- Supported limitation + source location -> design / evaluation decision it informs:
  - Playbook content varies widely and generic templates fail without environment-specific tailoring (`Schlette et al., 2024, Sections 4–6`)
  - For SentinelIR -> generate evidence-linked, case-specific guidance tied directly to the observed HTTP/authentication fields rather than presenting generic static checklists
- What would SentinelIR still need to test?
  - Whether tailored, evidence-linked guidance actually improves users' written response plans compared with presenting equivalent alert evidence alone

## RQ2 — Detection Using Combined Logs

- Direct comparison or indirect evidence?
  - No direct evidence -> focuses on incident-response playbooks rather than log-correlation detection accuracy
- Implication for log sources / scenarios / thresholds / evaluation:
  - Reinforces documenting clear initiating triggers for each scenario so alerts map unambiguously to investigation steps

## RQ3 — Investigation and Response Guidance

- Implication for guidance / response-plan assessment:
  - Complements Stevens et al. (2022) by showing that case-specific detail is essential across the wider industry, motivating RQ3's fixed case-specific prompts and rubric scoring for evidence verification and conditional actions
- Does it assess users' plans, tool outputs, behaviour or opinions?
  - Artefact analysis + practitioner opinions -> does not evaluate user response plans under matched experimental conditions

## Final Takeaway and Next Action

- One-sentence takeaway -> contribution + what remains unproven:
  - Schlette et al. (2024) show across 1,217 playbooks and 147 practitioners that generic playbooks suffer from ambiguity and require case-specific adaptation -> this motivates SentinelIR's evidence-linked, case-tailored guidance without proving a general performance gain on user response plans.
- Role in my review:
  - Key RQ1/RQ3 source broadening Stevens et al. (2022) from a single field study to cross-industry playbook evidence in Section 3.2
- Matrix updated: `Yes`
- Relevant connection added to synthesis notes: `Yes`
