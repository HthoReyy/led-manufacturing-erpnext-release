# AC-52: root cause and correction

**Date**: 2026-12-19 UTC (site date 2026-12-20) · **Site**: `led-f005-test.localhost`, isolated, synthetic data · **Authority**: [owner-decision-ac52.md](owner-decision-ac52.md)

An approval can no longer be saved on changed planning data. The change is found before anything is saved, also when it is committed while the approval is being calculated. The complete approval still takes minutes: 174 to 291 seconds on the test data. Native saving is blocked only for the last 7 to 9 seconds.

## 1. Root cause

| Fact | Consequence |
|---|---|
| An approval read its sources from one snapshot, opened when the calculation started | It could not see anything committed later |
| The calculation takes 100 to 180 seconds | The blind interval was that long |
| The lock used was a named lock of this application | ERPNext users never take it, so they were not stopped |
| Only supplier, price, rule, Item, forecast and approver were locked before saving | Stock, demand and purchasing documents were not |

**Observed effect before the correction**: 1,000 units were received 175 seconds before `LED-PP-00059` was approved. It was approved, and 2,574,000 VND were shown as verified. Feature 003 refused the release.

## 2. Correction

```mermaid
sequenceDiagram
    actor M as Manager
    participant A as Approval
    participant D as Planning sources
    actor N as Native user
    M->>A: Approve
    A->>D: Long calculation, nothing held
    N->>D: Saves normally
    A->>D: Hold all rows of the source tables
    N--xD: Waits
    A->>D: Calculate again from the latest committed data
    alt Any difference
        A-->>M: Refused, nothing saved
    else No difference
        A-->>M: Approved and saved
    end
    A->>D: Commit or rollback releases all rows
    N->>D: Continues
```

Only the second calculation decides. It is complete, not a comparison of timestamps. It takes seconds instead of minutes, because inside one read-only snapshot a source right that was checked once does not need to be checked again for every row.

| File | Change |
|---|---|
| `services/decision_guard.py` | New. Holds the sources, gives everything back on a conflict, tries again for up to 15 seconds |
| `services/procurement_proposal.py` | The approval now checks, protects, checks again and saves. The planner confirms the forecast when several cover the demand |
| `adapters/procurement_planning.py`, the page | Pass and show the forecast choice. An amount no longer breaks over two lines |

### Why this stays inside the approved architecture

The owner asked for a stop if the correction needed a Feature 003 redesign, new broad locking or a material architecture change.

- **Feature 003 is unchanged.** The approval reuses its table list, size limits, writer checks and read-only reader. It cannot call the release boundary itself, because that needs an enabled release profile.
- **The locked tables are the ones already accepted for a release.** This is the effect described for option C: native writers of all Companies wait for seconds. What is new is that each approval now has this effect, not only a release. The owner should know this before operational use.
- **No release right arises.** No release profile is read, and the release check refuses inside this section.

## 3. Verification of the points named by the owner

| Point | Answer | Evidence |
|---|---|---|
| Native writers take part | Yes. They are stopped by database row and gap locks, not by the named lock | Stock Entry, Sales Order and Purchase Order each waited about 2.2 s and were saved after the approval |
| Complete dependencies | The 76 source tables of Feature 003 and the settings table, plus the supplier, price, rules and proposals named in the decision | Section 4, four source types |
| Fresh reads | A new read-only snapshot is opened after the rows are held | A change committed just before this moment was refused |
| Lock order | Proposal, purchase workflow, order rules, then tables by name | Unit tests |
| Locks until commit or rollback | Yes | Writers saved only after the approval was committed |
| Permission and Company | Role, Company and source rights are read again behind the locks | Unit tests; phase `closure` withdraws a role during an approval |
| Duplicates and retry | One result, one history entry | Two requests at once, then a repeat |
| Deadlock | Not possible from this side: a row lock is requested without waiting, so the approval never waits while it holds rows | Open native transactions of 3 s and 22 s |
| Timeout | After 15 s: "Other users are saving stock, orders or planning data. Nothing was approved. Try again in a moment." | 15.06 s measured |

## 4. Test results

Phase `protected`, 11 checks, 11 passed. Every case used real database sessions and native ERPNext documents.

| Case | Result |
|---|---|
| **The earlier defect**: 1,000 units received as the calculation starts, full length | **Refused** after 178.8 s. Proposal still Pending Approval, Projected 0 |
| Source changed before the approval starts | Refused by the first calculation, sources not held |
| Stock receipt, Sales Order of 300, Purchase Order of 500, Material Request of 50, each committed just before the sources are held | Refused, four of four |
| Native writers while the sources are held | Waited, then saved. The approval was valid when it was saved |
| Next check after these later changes | "Changed". 2,574,000 VND left the verified amount and are listed under "Needs review" |
| A native transaction open for 3 s | The approval waited, saw the change and refused |
| A native transaction open for 22 s | The approval gave up after 15 s; the native document was saved |
| Change of an unrelated Item | Approval accepted |
| Process killed during the calculation, and while the sources are held | Pending Approval, no lock kept, native saving worked at once (0.04 s and 0.07 s) |
| Two approvals at the same moment, then a repeat | One approval; the repeat returns it |
| Two competing proposals at the same moment (phase `closure`) | One approved; the other refused because the period is covered |
| Supplier blocked, approver role withdrawn, or overlapping forecast approved during an approval (phase `closure`) | Refused, three of three |
| Failure between both writes of a replacement (phase `closure`) | Both proposals kept their earlier state |
| Overlapping Approved forecasts at hand-over | Refused without a choice and with another version. Accepted with the confirmed version, which is kept in the history |

## 5. Measured times

| Measurement | Value |
|---|---|
| Complete approval, phase `protected` | 174 to 181 s |
| Complete approval, phase `closure`, later the same day with more purchase documents on the site | 270 to 291 s |
| Complete approval in the browser | 280 s |
| Sources held, 9 measurements | 6.7 s shortest, 7.0 s median, 9.1 s longest |
| Taking the locks | 0.02 to 0.05 s for about 26,400 rows |
| Wait of a native writer | 2.2 s in this test. At most the time the sources are held, plus the writer's own work |

The longest value includes the pause in which the test started three native writers.

## 6. Limits that remain

- **All Companies wait** for 7 to 9 seconds per approval when they save stock, order or planning documents. A refused approval also costs this time if it reached the protected part.
- **Steady saving can refuse an approval.** The approval needs a moment without an open transaction in the source tables, within 15 seconds.
- **Size.** Above 20,000 rows in one table or 100,000 in total, approvals are refused. The test site has about 26,400 in total. The time held grows with the data.
- **The long first calculation is unchanged and grows with the purchase documents.** Daily operation stays limited, and the measured time is now higher than in the previous report.
- **Other checks stay a point in time.** Hand-over, refresh and submission record when the sources were read. Only an approval saves a decision, so only it is protected.
- The accepted Feature 004 page still offers the newest Approved forecast first when a material plan is calculated. It was not changed. The conflict is asked at hand-over.
