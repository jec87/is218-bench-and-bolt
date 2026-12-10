# Bench & Bolt — Project Record

IS218-003 Group Customer Studio · Team: Jiyeon Choi (Member 1), Joyce Rhee (Member 2)

- Repository: https://github.com/jec87/is218-bench-and-bolt
- Customer agreements: [customer-kit/CUSTOMER-NOTES.md](customer-kit/CUSTOMER-NOTES.md) (linked, not repeated here)
- Original plan and scope: [README.md](README.md)

Labels used in this record:
- **[Simulated customer]**: said by the AI customer (Maya Chen) from the kit. This is a simulated decision, not proof.
- **[Real peer]**: a real classmate outside our team.
- **[Teammate]**: Jiyeon or Joyce.

Anything not actually run is marked **planned**.

---

## Plan

*Review 1.*

### Team responsibilities (from the README)

**Member 1 — Jiyeon Choi**
- Initial repository and project plan
- Customer interview and scope notes
- Proposed intake form and validation
- Planned intake tests
- Review partner's queue/status work

**Member 2 — Joyce Rhee**
- Review and revise the project plan
- Proposed queue and status management
- Planned persistence/status tests
- Review Member 1's intake work

**Both**
- Agree on final responsibilities
- Cross-review each other's work
- Document real feedback in GitHub
- Integrate and test the full workflow

### Customer, scope, stories, data, statuses

All set in the README and CUSTOMER-NOTES and not repeated here:
- **Customer:** Bench & Bolt, a bike repair shop.
- **Scope:** Option A (staff intake), chosen over Option B (rider intake). **[Simulated customer]** agreed to Option A.
- **Stories:** 4 agreed user stories.
- **Data and validation rules:** in the README.
- **Status rules:** Pending review → Accepted → Completed, and Pending review → Declined. Completed and Declined are final.

### Stories in build order

| # | Story | Expected result | Owner | Reviewer | Needs first |
|---|---|---|---|---|---|
| 1 | Intake: staff submit a repair inquiry | Valid → saved with an ID and "Pending review". Invalid → clear error, nothing saved. | Jiyeon (Member 1) | Joyce (valid, missing, unsupported input) | Database table |
| 2 | Review: staff see saved inquiries in one queue | Newest first, still there after restart | Joyce (Member 2) | Jiyeon | Story 1 |
| 3 | Decision: accept, decline, or complete. Bad changes rejected. | Only allowed transitions. Pending → Completed gets rejected. Each change saved to history. | Joyce (Member 2) | Jiyeon (incl. a rejected transition) | Story 2 |
| 4 | Handoff: queue and detail show the same saved status. The confirmation doesn't promise an appointment. | Same status everywhere. The wording says "pending," not "booked." | Both | Each checks the other's part | Story 3 |

**Leaving out:** online booking, payments, real customer info, automated messages, a customer portal, public hosting (all from CUSTOMER-NOTES boundaries), plus logins. It's a local app for trusted staff.

### Plan review and revisions (Member 2)

Gaps I found while reviewing the plan. I own the fixes (planned until done), and Jiyeon reviews each one.

1. **Status history is missing.** The course requirements say "status changes with history." Right now the app overwrites `status` and keeps no record of who changed what or when. **Planned:** add a `status_history` table (repair id, from, to, time) and show it on the detail page. Owner: Joyce. Reviewer: Jiyeon.
2. **The customer's one change request isn't recorded yet** (CUSTOMER-NOTES says "Not requested yet"). **Planned:** ask the simulated customer after the first slice, then make it or record a reason to defer. Owner: Joyce. Reviewer: Jiyeon.
3. **Roles are still marked "proposed"** in the README. Both teammates confirm them in the plan-review issue.
4. **Errors show as a plain text page** (e.g. "Invalid bike type."). **Planned:** show the error on the form with what was typed still filled in. Owner: Joyce. Reviewer: Jiyeon.

### How the parts fit

```
Staff browser (HTML forms)
   |  POST /submit, GET /queue, GET /repair/<id>, POST /repair/<id>/status
   v
Flask app (app.py)
   ├─ validate the form (rider, bike type, problem 1–240, preferred day ≤ 40)
   ├─ save with status "Pending review"
   ├─ queue + detail read from the same table
   └─ status change: check allowed_transitions, then update
   |
   v
SQLite file (repairs.db)
   repairs:        id, rider, bike_type, problem, preferred_day, status
   status_history: repair_id, from_status, to_status, changed_at   ← planned (gap 1)
```

### Module jobs

- `app.py`: routes. It takes a request, calls validation and the database, and returns a page.
- `database.py`: opens SQLite and creates the table. The only place the file name lives, so tests can swap in a temp file.
- `templates/`: the pages (form, confirmation, queue, detail).
- `tests/test_app.py`: pytest tests using a temporary database.
- `docs/`: a separate browser-only demo (localStorage). It's **not** the real persisted app, so we don't count it for persistence.

**SOLID in plain words:** validation, status rules, and saving are mixed inside the route functions right now. Pulling the status rules into one place (below) gives each piece one job and makes it easier to test.

### Design pattern vs. simpler option

- **Simpler (what's there now):** an `allowed_transitions` dictionary inside `update_status()`.
- **Pattern (planned experiment):** a small state-transition module (`workflow.py`) with `can_move(from, to)` and `move(repair, to)` that also writes the history row. Routes call it instead of holding the rules.
- **What we'll compare:** how easy each is to test without the web server, and how many places change if the customer adds a status. My guess is the module wins once history is added, because two routes would otherwise need the same rules.

### Tools: what we use vs. other options

| Need | Using | Other option | Why |
|---|---|---|---|
| Server | Flask (Python) | Express (Node) | Small and simple to read. The team knows Python. |
| Data | SQLite file | Postgres, browser localStorage | Free, no server, survives restart. localStorage isn't shared and doesn't count for persistence. |
| Tests | pytest + Flask test client | unittest | Short tests, easy temp database |
| Hosting | Local only, trusted staff | Render or another public host | The customer agreed to local. Public would need logins first (security). |
| Cost | $0 | | |

**Security:** local only. If it ever went public, coordinator actions would need sign-in and server-side permission checks (already noted in CUSTOMER-NOTES). All data is fake ("Rider 12").

### Test plan

| Level | What | Typical | Invalid | Boundary |
|---|---|---|---|---|
| Unit (planned, after `workflow.py`) | Transition rules | Pending → Accepted | Pending → Completed, Declined → anything | Final statuses have no moves |
| Integration (pytest + temp DB) | Form → database → queue/detail | Valid inquiry saved (exists) | Blank problem, unsupported bike type, overlong problem (exist). Missing rider (planned). | Problem exactly 240 → saved, preferred day 40 / 41 (planned) |
| Persistence (planned) | Restart | Create, reopen the app on the same DB file, still there | | |
| History (planned) | Each status change adds a history row | Accept → 1 row | Rejected change → no row | |
| End-to-end (planned, manual first) | Submit → queue → accept → complete in the browser | | | Keyboard only, phone width |

- **Test data:** fake riders like "Rider 12" and made-up problems.
- **Command:** `python -m pytest -q`
- **Local vs. CI:**
  - Locally before every push.
  - **Planned:** a GitHub Actions workflow that runs pytest on every push and pull request.

### Formatting and code checks (planned)

- **Formatting:** `black` keeps the Python formatting consistent.
- **Linting:** `ruff` catches unused imports and simple bugs.
- **When:** before pushing and in CI. A failing check gets fixed before merging.

### Phone, keyboard, privacy, one measure (planned)

- **Phone:** check the form and queue at a phone width. Nothing should overflow, and the buttons should be big enough to tap.
- **Keyboard:** submit a request and change a status using only Tab, Enter, and Space.
- **Privacy:** fake rider labels only. The form tells staff not to type real names or phone numbers.
- **Measure + tool:** the number of requests in each status, shown at the top of the queue, so the coordinator sees what's waiting. Lighthouse accessibility score on the form page.

### Checks run for Review 1 (actually run)

- `python -m pytest -q` on the current main branch: **8 passed**. The tests cover:
  - home page
  - a valid request
  - blank problem, invalid bike type, and overlong problem rejected
  - allowed status changes
  - pending can't be completed
  - declined can't be reopened
- **Not tested yet:** restart persistence, status history (doesn't exist yet), preferred-day boundary, keyboard, phone.

### Real peer review (Review 1)

TODO: real classmate review. Needs a classmate **outside our team** to try story 1 and say what's confusing. Recorded in a GitHub issue with act / investigate / defer / decline.

### AI use (Review 1)

- Member 2's plan review used Claude to compare the plan with the Review 1 checklist, draft the added sections, and run the tests. Joyce chose which gaps to act on and the history plan.
- The README notes that the UI and browser demo were also built with AI help.

### Review 1 submission line (Joyce)

Member 2: reviewed and revised the project plan (owners/reviewers, build order, test plan, missing status history) and ran the existing tests (8 passed).

---

## SPEC

*Not used for the group project. The group reviews go Plan → First Working Slice → Integrated Build → Improve and Hand Off.*

## First Working Slice

*Review 2. Not started.*

## Integrated Build

*Review 3. Not started.*

## Improve and Hand Off

*Review 4. Not started.*
