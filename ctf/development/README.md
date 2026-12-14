# Development capture contract

Development-only material, not the reserved formal evaluation partition.

## Units and boundaries

- **Scenario:** a behaviour category such as successful_login or benign_mistake.
- **Variant:** the configured accounts, attempt order and timing in episodes.py. Both initial cases are dev-01. Record a new version if these settings change; they are not the five formal variants.
- **Run:** one Flask application instance's capture lifetime, identified by its generated run_id. Restarting the server starts a new run; reset-db alone does not.
- **Episode:** one run_episode invocation using a fresh cookie jar. Boundaries are started/ended UTC timestamps and its explicit ordered request_ids. It starts signed out. The initial protected-page check and outcome probes are observer requests and are not included in detector inputs or request membership.

One run can contain several episodes. Replaying files or invoking the same development variant repeatedly does not create independent formal observations. Requests from simultaneous manual activity can share the source alias/run; execute development captures sequentially, and use a fresh server/run for an isolated detection comparison.

## Outcome verification

The runner reads protected-page access and its explicit account element. It does not infer the outcome from the login POST status, the authentication log or SentinelIR output. The observer acknowledgement, run ID and reset epoch must remain valid. Missing/ambiguous form fields, unrecognised responses, duplicate IDs, a changed run or a mid-episode reset stop capture before a verified label is appended.

This observation is independent of detector output, but uses the same application and session mechanism: it is not a fully independent external ground-truth oracle. Pilot the observation procedure and retain that limitation.

Only completed, valid observations produce a verification_status=verified development label. Failed captures leave their raw inputs in place; the operator must record the failed attempt and reason. Do not silently drop failures in formal collection. This development fail-fast policy does not remove missing/conflicting authentication evidence from a completed episode's evaluation.

Labels contain scenario, variant, actor, membership and observations in evaluation/labels.jsonl. The database reset epoch and observer key are not stored in detector inputs or labels. No participant or formal study data belongs in these development definitions.

## Operation

Run the website and runner on 127.0.0.1 with the same CTF_OBSERVER_KEY and CTF_RUNS_DIR. The runner accepts --base-url for a different loopback port; hostnames and external destinations are rejected. Use only one operator/capture at a time for this implementation.

A reset between episodes preserves the current run ID but invalidates old sessions. A reset during an episode aborts that capture. Restart the server with a fresh disposable runs directory when you need an isolated run; do not delete previous research records to manufacture a clean result.

## First controlled repeated-login cycle (M3)

repeated_failures sends five wrong credentials to one fictional account, waiting 0.25 seconds after each preceding attempt before starting the next form request. below_threshold sends four. Actual event timestamps include processing overhead; the configured pause is not the measured POST-to-POST interval. Preserve actual timestamps.

The deliberate development weakness is absence of rate limiting/account lockout. Do not remove CSRF, password hashing or session controls. The runner submits valid form tokens so rejected credentials reach normal authentication processing.

The provisional rule is five distinct POST /login requests from one source/run within ten seconds, inclusive. Access-only reports repeated submissions; combined mode may confirm five rejections. Neither output proves malicious intent. The intended activity is recorded separately in labels.

Use a fresh server/run for each control: ordinary development clients share a loopback source alias, so nearby episodes can form a cross-episode burst. The frozen formal episode/matching design remains future work.

Only POST /login requests are eligible for an authentication match. Ordinary GET requests are not missing authentication evidence. Authentication rows for ineligible or unknown request keys are counted as orphan rows. Distinct account/outcome assertions for one eligible request are conflicting; duplicates remain unavailable, not confirmed evidence.

Boundary tests use explicitly synthetic timestamp-controlled inputs. Live HTTP tests use real captured timestamps and fail if the machine takes too long for the intended ten-second burst. Do not alter captures or retune the rule just to force a passing result. These are engineering checks, not precision/recall estimates or formal RQ2 results.

## Expected evidence and counted-alert contract (M4.2.1)

A replay finding is a candidate, not automatically a counted alert. Access-only mode can use only the qualifying request pattern. Combined mode may confirm or contradict that pattern using uniquely matched authentication evidence. If an essential authentication match is missing, duplicated or conflicting, combined mode retains one unconfirmed access-only fallback rather than silently treating unavailable evidence as confirmation or contradiction.

Independent observations remain evaluation-side evidence. They are not detector inputs and do not determine whether the detector emits a candidate.

| Scenario | Intended activity | Independent observation | Access-only expectation | Combined confirmation | Complete contradiction | Unavailable evidence |
|---|---|---|---|---|---|---|
| `successful_login` | One correct login by a legitimate user. | Starts signed out, then `test_account` is signed in. | One login submission; no repeated-submission candidate and therefore no counted alert. | One uniquely matched `accepted` login is expected as evidence, but there is still no candidate to count. | Not applicable without a candidate. | Missing/ambiguous authentication evidence is recorded as unavailable evidence but does not create an access-only fallback because no candidate exists. |
| `benign_mistake` | One wrong password followed by the correct password for the same legitimate account. | Signed out after the mistake, then signed in as `test_account`. | Two login submissions; no threshold candidate and therefore no counted alert in the current development case. | One uniquely matched `rejected` event followed by one uniquely matched same-account `accepted` event. This is benign activity, not a suspicious-pattern confirmation. | Not applicable to the current two-request development case because no candidate exists. | Missing/ambiguous authentication evidence is recorded but does not manufacture a candidate. A separate benign shared-source lookalike that does create a candidate is required later by D4. |
| `repeated_failures` | Five rejected attempts against one fictional account from one source within the qualifying window. | Remains signed out after every attempt. | The five-request submission pattern is a candidate and is counted once. Access-only cannot prove rejection or account identity. | All five essential requests have one unique `login` authentication match, all are `rejected`, and they refer to the same fictional account. | All essential authentication matches are available but the same-account five-rejection pattern is not satisfied. A later request outside the confirmed five does not erase already confirmed rejections. | Any essential match is missing, duplicated or conflicting. Keep one counted unconfirmed fallback and report it separately. |
| `failures_then_success` | Five rejected attempts against one fictional account followed by a successful login to that same account. | Signed out after the first five attempts, then signed in as the attempted account. | The qualifying repeated-submission pattern is a candidate and is counted once. Access-only cannot establish the rejection/acceptance sequence. | The rejection window is uniquely matched and confirmed, and a later uniquely matched `accepted` event belongs to the same fictional account. | Essential matches are complete but do not establish the required same-account rejection-then-acceptance sequence. A later acceptance does not erase the earlier confirmed rejection window. | Any authentication event required to establish the pattern is missing, duplicated or conflicting. Keep one counted unconfirmed fallback and report it separately. |
| `multi_account_guessing` | Five rejected attempts from one source against five distinct seeded fictional accounts inside the qualifying window. | Remains signed out after every attempt; attempted accounts are the five distinct fixture accounts. | The five-request submission pattern is a candidate and is counted once. Access-only cannot establish account diversity or rejection outcomes. | All five essential requests have one unique rejected authentication match and the five matched fictional accounts are distinct. | Essential matches are complete but the five-distinct-rejected-account pattern is not satisfied. | Any essential match is missing, duplicated or conflicting. Keep one counted unconfirmed fallback and report it separately. |
| `slow_multi_account_guessing` | Five rejected attempts from one source against five distinct fictional accounts at deliberately slower measured intervals. | Expected to remain signed out after every attempt; preserve the actual measured timestamps. | Retain the original ten-second rule as the baseline. A candidate under the later shared comparison window is not frozen until M4.1.6 development evidence is inspected. | Once a candidate exists under the shared comparison window, confirmation uses the same five-distinct-rejected-account evidence rule as standard multi-account guessing. | Complete evidence is available but does not satisfy the five-distinct-rejected-account pattern. | Any essential match is missing, duplicated or conflicting. If an access-only candidate exists, retain one unconfirmed fallback. |

`below_threshold` remains a development-only control rather than a seventh formal scenario category. Its four rejected attempts should not satisfy the current five-request candidate threshold.

For any combined candidate, the three evaluation-side evidence states are:

- `confirmed` — complete essential authentication evidence supports the scenario-specific pattern;
- `contradicted` — complete essential authentication evidence is available but does not support the pattern;
- `unavailable` — one or more essential authentication matches are missing, duplicated or conflicting.

The counted-alert decision is separate from ground-truth scoring. Evaluation labels may later determine whether a counted alert is a true or false positive, but labels must never be supplied to SentinelIR replay or used to manufacture a detector finding.

The exact longer shared observation window for slower guessing remains deliberately unfrozen until M4.1.6 development evidence is measured. Do not use this table to claim that M4.1.6 has been implemented or evaluated.

## Failures followed by success (development)

`failures_then_success` submits five wrong passwords followed by a correct password for the same fictional account, with a configured 0.25-second pause between attempts.

For a six-submission burst inside the existing ten-second development window, both replay modes retain one repeated-submission finding. Access-only replay cannot establish authentication outcomes. Combined replay confirms a five-rejection window and may additionally set `success_after_failures_confirmed=true` with the accepted request ID when the later uniquely matched accepted authentication event belongs to the same fictional account.

Separate protected-page observations show five signed-out states followed by the fictional account being signed in. These observations remain independent of detector output.

This confirms the observed authentication sequence only. It does not establish malicious intent or account compromise. `dev-01` is development material and is not a reserved formal evaluation variant.

## Standard multi-account guessing (development)

`multi_account_guessing` submits five rejected logins from one development source against five distinct seeded fictional accounts inside the existing ten-second development window.

Access-only replay can establish only the repeated `/login` submission pattern because the sanitised access stream does not contain submitted account identity or authentication outcome.

Combined replay may additionally set `five_failures_confirmed=true` and `multi_account_rejections_confirmed=true`, with `targeted_accounts` listing the five fictional accounts, only when every qualifying request has one uniquely matched rejected authentication event and all five matched accounts are distinct.

This confirms the observed pattern of rejected authentication attempts across multiple fictional accounts. It does not by itself establish malicious intent, password spraying, successful compromise or a particular attacker technique. Independent protected-page observations remain separate from detector inputs. `dev-01` is development material and is not a reserved formal evaluation variant.
