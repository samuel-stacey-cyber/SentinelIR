# Local isolation rehearsal

Use disposable runtime directories and fictional records. Keep the deployed environment decision separate. Record a revision, test date, operator role and actual observations in private notes.

## Operator checklist

1. Start with two independent application instances, each with its own database, capture root and browser profile. Confirm both start signed out.
2. Sign into the first fictional account and record whether the displayed identity matches the task card. Confirm the other profile has not inherited the session.
3. Check the same points on the second instance. Compare run IDs privately. Record only whether they differ in the shared checklist.
4. Use the automated reset test against the disposable fixture. Do not reset a shared runtime. Confirm the other session remains active.
5. After the test, check which files were retained. Database reset and log removal are separate operations. Follow the approved retention procedure for any non-fictional data.

## Delivery review

| Check | Evidence to retain privately | Stop condition |
| --- | --- | --- |
| Runtime separation | Distinct resolved paths and run IDs | Any overlap |
| Session behaviour | First reset invalidates only the intended session | Other session lost or inherited |
| Application paths | Expected missing-page responses | Any exposed runtime file |
| Host configuration | Document root, proxy rules and infrastructure logs checked | Unknown exposure or routing |
| Operator access | Approved roles can access only their intended records | Unexpected access |
| Disposal | Retention and removal responsibilities documented | No agreed procedure |

Record each row as passed, failed or unobserved. A test-client result covers Flask routing only. Check the final delivery environment separately before using it with anyone.
