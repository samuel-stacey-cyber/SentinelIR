# Semester 2 & Submission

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
