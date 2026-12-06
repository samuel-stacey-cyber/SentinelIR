# Gantt Chart

Colour key: grey = complete; pale teal = in progress; blue = planned; red = key deadline or gate.

## Semester 1 & Winter Break

```mermaid
---
config:
  theme: base
  themeCSS: |
    .grid .tick line { stroke: #e2e8f0; }
    .grid .tick text { font-size: 16px; }
    .titleText { font-size: 22px; }
  themeVariables:
    fontFamily: "Arial, Helvetica, sans-serif"
    titleColor: "#0f172a"
    sectionBkgColor: "#f1f5f9"
    altSectionBkgColor: "#ffffff"
    sectionBkgColor2: "#f1f5f9"
    taskBkgColor: "#4f46e5"
    taskBorderColor: "#4338ca"
    taskTextColor: "#ffffff"
    taskTextLightColor: "#ffffff"
    taskTextOutsideColor: "#0f172a"
    taskTextDarkColor: "#0f172a"
    activeTaskBkgColor: "#99f6e4"
    activeTaskBorderColor: "#0f766e"
    doneTaskBkgColor: "#e2e8f0"
    doneTaskBorderColor: "#64748b"
    critBkgColor: "#be123c"
    critBorderColor: "#9f1239"
  gantt:
    useWidth: 1400
    topAxis: true
    fontSize: 19
    sectionFontSize: 19
    barHeight: 24
    barGap: 4
    topPadding: 60
    leftPadding: 200
    rightPadding: 30
    tickInterval: 2week
---
gantt
    title SentinelIR plan (1 of 2) - Semester 1 and winter break
    dateFormat DD-MM-YYYY
    inclusiveEndDates
    axisFormat %d %b
    weekday monday
    todayMarker off

    section Literature (RQ1)
        Define problem and initial scope                   :done, milestone, scope, 14-09-2026, 0d
        Refine main question and RQ1–RQ3                   :done, questions, 01-10-2026, 02-10-2026
        Review and synthesise P01–P07                      :done, papers, 04-10-2026, 28-10-2026
        Initial critical review complete                   :done, milestone, obj1, 02-11-2026, 0d
        Supervisor meeting                                 :done, milestone, meeting, 05-11-2026, 0d
        Refine evaluation design and logistics             :done, logistics, 06-11-2026, 20-11-2026
        Refine literature, objectives and methodology      :done, literature, 09-11-2026, 24-11-2026
        Final literature synthesis and source checks       :done, finalreview, 01-12-2026, 03-12-2026

    section CW2
        Build and check Gantt chart                        :done, chart, 02-11-2026, 01-12-2026
        Send updated CW2 for supervisor review             :done, milestone, draft, 03-12-2026, 0d
        Final revisions (no supervisor feedback received) :done, revision, 04-12-2026, 06-12-2026
        Final checks and upload                            :active, checks, 04-12-2026, 06-12-2026
        CW2 deadline 7 Dec, 18.00                          :crit, milestone, cw2, 07-12-2026, 0d

    section Ethics
        Prepare application and study materials            :done, ethicsprep, 16-11-2026, 25-11-2026
        Application submitted                              :done, milestone, submitted, 25-11-2026, 0d
        Review and requested revisions                     :done, ethicsreview, 26-11-2026, 27-11-2026
        Final application submitted                        :done, milestone, finalsub, 29-11-2026, 0d
        Ethics approval granted (P197383)                  :done, milestone, approval, 30-11-2026, 0d

    section SentinelIR
        Finalise core route and specification              :done, spec, 26-10-2026, 04-12-2026
        Audit existing baseline                            :audit, 08-12-2026, 15-12-2026
        Build both detection configurations                :detection, 08-12-2026, 15-12-2026
        Create fixtures in stages for component tests      :fixtures, 14-12-2026, 16-12-2026
        Component-test with fixtures                       :comptest, 15-12-2026, 22-12-2026
        Draft guidance and check equivalent evidence       :guidance, 18-12-2026, 22-12-2026
        Objective 2 - component testing complete           :milestone, obj2, 24-12-2026, 0d

    section CTF and materials
        Build core CTF scenarios and logging               :build, 28-12-2026, 04-01-2027
        Prepare cases A/B, scoring guide, questionnaire    :prepcase, 05-01-2027, 08-01-2027
        Integrate and tune with CTF logs                   :integrate, 06-01-2027, 13-01-2027
        Document scenarios and ground truths (Obj. 3)      :docground, 06-01-2027, 15-01-2027
        Integrated CTF validation                          :ctfval, 13-01-2027, 15-01-2027
        Check permissions, hosting, logging and resets     :checkperms, 13-01-2027, 15-01-2027
        Readiness review and Objective 3 complete          :crit, milestone, obj3, 15-01-2027, 0d
```

*Component testing begins on 15 December using completed fixtures; remaining fixtures are added as they become available. Full component testing must pass before the 24 December milestone.*

## Semester 2 & Submission

```mermaid
---
config:
  theme: base
  themeCSS: |
    .grid .tick line { stroke: #e2e8f0; }
    .grid .tick text { font-size: 16px; }
    .titleText { font-size: 22px; }
  themeVariables:
    fontFamily: "Arial, Helvetica, sans-serif"
    titleColor: "#0f172a"
    sectionBkgColor: "#f1f5f9"
    altSectionBkgColor: "#ffffff"
    sectionBkgColor2: "#f1f5f9"
    taskBkgColor: "#4f46e5"
    taskBorderColor: "#4338ca"
    taskTextColor: "#ffffff"
    taskTextLightColor: "#ffffff"
    taskTextOutsideColor: "#0f172a"
    taskTextDarkColor: "#0f172a"
    activeTaskBkgColor: "#99f6e4"
    activeTaskBorderColor: "#0f766e"
    doneTaskBkgColor: "#e2e8f0"
    doneTaskBorderColor: "#64748b"
    critBkgColor: "#be123c"
    critBorderColor: "#9f1239"
  gantt:
    useWidth: 1400
    topAxis: true
    fontSize: 19
    sectionFontSize: 19
    barHeight: 24
    barGap: 4
    topPadding: 60
    leftPadding: 200
    rightPadding: 30
    tickInterval: 1week
---
gantt
    title SentinelIR plan (2 of 2) - Semester 2 and submission
    dateFormat DD-MM-YYYY
    inclusiveEndDates
    axisFormat %d %b
    weekday monday
    todayMarker off

    section Pilot
        Pilot recruitment (subject to permission)          :pilotrecruit, 14-01-2027, 18-01-2027
        Pilot tasks and match cases A/B                    :pilottasks, 19-01-2027, 21-01-2027
        Pilot detection runs and tune thresholds           :pilotruns, 19-01-2027, 22-01-2027
        Fix and recheck pilot issues                       :pilotfix, 22-01-2027, 25-01-2027
        Gate - linkage/reset pass, rules and guide fixed   :crit, milestone, gate, 26-01-2027, 0d
        Supervisor feasibility review if gate fails        :milestone, gatereview, 29-01-2027, 0d

    section Formal study
        Recruit and schedule participants                  :recruit, 18-01-2027, 26-01-2027
        Formal RQ2 detection runs                          :formalrq2, 27-01-2027, 05-02-2027
        Participant sessions and response plans (RQ3)      :formalrq3, 27-01-2027, 16-02-2027
        Midway recruitment check                           :milestone, midway, 05-02-2027, 0d
        Collection complete                                :milestone, collectionend, 17-02-2027, 0d

    section Analysis
        Analyse completed RQ2 runs                         :earlyrq2, 01-02-2027, 17-02-2027
        Score completed RQ3 pairs                          :earlyrq3, 01-02-2027, 17-02-2027
        Finish initial RQ2 comparison                      :finalrq2, 18-02-2027, 28-02-2027
        Finish initial RQ3 comparison                      :finalrq3, 18-02-2027, 28-02-2027
        Objectives 4 and 5 complete                        :milestone, obj45, 01-03-2027, 0d
        Compare findings with literature                   :discussion, 02-03-2027, 12-03-2027
        Check random 25% of pairs and discrepancies        :rescore, 08-03-2027, 11-03-2027
        Objective 6 - interpretation complete              :milestone, obj6, 15-03-2027, 0d

    section Dissertation
        Draft methodology and implementation               :writing, 18-01-2027, 25-02-2027
        Write results, analysis and discussion             :results, 15-03-2027, 26-03-2027
        Full draft to supervisor (estimated)               :milestone, fulldraft, 29-03-2027, 0d
        Withdrawal deadline for participant requests       :crit, milestone, withdraw, 29-03-2027, 0d
        Withdrawal reanalysis reserve (proposed)           :reanalysis, 30-03-2027, 02-04-2027
        Supervisor feedback (estimated)                    :milestone, feedbackdue, 05-04-2027, 0d
        Apply feedback and final revisions                 :finalrevision, 05-04-2027, 07-04-2027
        Final proof and formatting                         :proof, 08-04-2027, 08-04-2027
        Upload buffer                                      :uploadbuffer, 09-04-2027, 09-04-2027
        Submission target                                  :crit, milestone, submission, 12-04-2027, 0d
```

# Schedule Risks and Mitigation

The main scheduling risks are participant recruitment, technical integration, log linkage and withdrawal-related reanalysis. Ethics approval (P197383) was granted on 30 November 2026, and participation requires informed consent. Pilot testing precedes formal collection so that technical or task-design problems can be corrected before study materials and scoring criteria are frozen. If the 26 January gate fails, affected collection pauses for fixes and feasibility is reviewed with the supervisor by 29 January. The withdrawal reanalysis reserve and final upload buffer provide contingency time before submission.
