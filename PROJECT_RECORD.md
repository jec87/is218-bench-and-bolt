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
- **Scope:** Option B (rider intake), chosen over Option A (staff intake). **[Simulated customer]** agreed to Option B.
- **Stories:** 4 agreed user stories.
- **Data and validation rules:** in the README.
- **Status rules:** Pending review → Accepted → Completed, and Pending review → Declined. Completed and Declined are final.

### Stories in build order

| # | Story | Expected result | Owner | Reviewer | Needs first |
|---|---|---|---|---|---|
| 1 | Intake: a rider submits a repair inquiry | Valid → saved with an ID and "Pending review". Invalid → clear error, nothing saved. | Jiyeon (Member 1) | Joyce (valid, missing, unsupported input) | Database table |
| 2 | Review: staff see saved inquiries in one queue | Newest first, still there after restart | Joyce (Member 2) | Jiyeon | Story 1 |
| 3 | Decision: accept, decline, or complete. Bad changes rejected. | Only allowed transitions. Pending → Completed gets rejected. Each change saved to history. | Joyce (Member 2) | Jiyeon (incl. a rejected transition) | Story 2 |
| 4 | Handoff: queue, detail, and My repairs show the same saved status. The confirmation doesn't promise an appointment. | Same status everywhere. The wording says "pending," not "booked." | Both | Each checks the other's part | Story 3 |

**Leaving out:** online booking, online payments, real customer info, automated messages, public hosting (all from CUSTOMER-NOTES boundaries). Riders and staff sign in separately.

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

Not done in Review 1. The first real peer test came in Review 2 (a peer outside class), and their suggestion became [issue #7](https://github.com/jec87/is218-bench-and-bolt/issues/7) in Review 4.

### AI use (Review 1)

- Member 2's plan review used Claude to compare the plan with the Review 1 checklist, draft the added sections, and run the tests. Joyce chose which gaps to act on and the history plan.
- The README notes that the UI and browser demo were also built with AI help.

### Review 1 submission line (Joyce)

Member 2: reviewed and revised the project plan (owners/reviewers, build order, test plan, missing status history) and ran the existing tests (8 passed).

---

## SPEC

*Not used for the group project. The group reviews go Plan → First Working Slice → Integrated Build → Improve and Hand Off.*

## First Working Slice

*Review 2. Written Dec 10, 2026 (turned in late). Built Nov 12 by Jiyeon; checks rerun Dec 10.*

### What the slice does

One stored request flows into the coordinator queue:
a request is submitted through the intake form → it is saved in SQLite with an ID and "Pending review" → it shows in the queue → staff open it and change its status.

- **Built by Jiyeon (Member 1)**, Nov 12: [3b83ba5](https://github.com/jec87/is218-bench-and-bolt/commit/3b83ba5) (form, database, queue, detail page, status rules) and [c294f84](https://github.com/jec87/is218-bench-and-bolt/commit/c294f84) (tests).
- Rider accounts, payments and earnings were added Dec 10. They are not part of this slice.

### Checks (actually run Dec 10 on main, [27793cb](https://github.com/jec87/is218-bench-and-bolt/commit/27793cb))

`python -m pytest -q` → **18 passed** (Claude ran it in my session). TODO: rerun on my Mac.

| Kind | Test | Expected | Result |
|---|---|---|---|
| Success | `test_valid_repair_request` | Saved with "Pending review" | Passed |
| Failure | `test_invalid_repair` (blank problem, motorcycle, 241-char problem, no payment, bad service) | 400, nothing saved | Passed |
| Success | `test_status_changes` | Pending → Accepted → In progress → Completed | Passed |
| Failure | `test_invalid_status_change` | Pending → Completed rejected (400) | Passed |
| Failure | `test_declined_cannot_reopen` | Declined stays declined | Passed |

**Not checked yet:** the request still being there after a real app restart (only covered indirectly, since every test reads back from the SQLite file).

### Design experiment: status rules in one place

**Problem Joyce found:** the allowed status changes were written twice: once in `app.py` (the server check) and once in `templates/detail.html` (which buttons to show). If someone edits one and not the other, the page shows a button the server rejects, or hides one it allows.

**Two ways:**
- **A, before:** two copies, one in the server and one in the page.
- **B, tried:** one `STATUS_RULES` table in `app.py`. The server checks against it and the page builds its buttons from it.

**What we did and checked (Dec 10):**
1. Wrote `test_status_buttons_match_server_rules` first: at each step (Pending → Accepted → In progress → Completed), the buttons on the page must equal `STATUS_RULES` for that status. It failed at first, because there was no single table yet.
2. Moved the rules into `STATUS_RULES` and pointed both the server and the page at it. **19 passed** (23 with status history).
3. To prove the test is useful, broke the page on purpose (added a Completed button to Pending review). The test **failed**. Put it back, and it **passed** again.

**Decision: keep B.** It's the same amount of code, there's one place to change a rule, and a test catches the page drifting. Cost: the page now depends on a value from the server code, which is fine for one small app.

### Who did what

- **Jiyeon (Member 1):** built the slice and its tests.
- **Joyce (Member 2):** plan review ([PR #2](https://github.com/jec87/is218-bench-and-bolt/pull/2)), cross-reviewed Jiyeon's intake form, ran the status-rules experiment (with Claude), and wrote this section. Joyce's own build, status history, is Review 3.

### Cross-review: Joyce tries Jiyeon's intake

Joyce ran the app on her Mac (Dec 10), logged in as staff, and tried Jiyeon's intake form:
- **Valid request:** saved, showed in the queue as Pending review, and Joyce moved it through to Completed.
- **Missing input:** left a required field blank. The browser stopped it with "Please fill out this field," so nothing was sent.
- **Finding:** the browser stops blank fields, but if a bad request does reach the server, the error shows as a plain text page instead of on the form (gap #4 from the plan review). Still open.

### Peer observation

A peer from outside the class tried the app on Joyce's Mac (Dec 10): registering, logging in with a wrong password (correctly refused), leaving fields blank (browser asked to fill them in), submitting a request, moving it through progress to Completed, and recording payment. Everything worked, and they had no suggestions.

Their later task, suggestion, issue, change and retest are in Improve and Hand Off ([issue #7](https://github.com/jec87/is218-bench-and-bolt/issues/7)).

### AI use (Review 2)

Claude read the commits, ran the tests, wrote the status-rules change and its test, and drafted this section. Joyce chose to keep the single table, did the cross-review in the running app herself, and checked the claims against the repo.

### Review 2 submission line (Joyce)

Member 2: cross-reviewed Jiyeon's intake form in the running app, found the status rules were copied in two places, and moved them into one table with a test that catches drift (23 passed with status history).

## Integrated Build

*Review 3. Written Dec 10, 2026 (turned in late). Checked on main after PRs #3 and #4 were merged.*

**Links:** [repository](https://github.com/jec87/is218-bench-and-bolt) · run it: `python -m flask --app app run --port 5003` ([setup](https://github.com/jec87/is218-bench-and-bolt#run-locally)) · [tests](https://github.com/jec87/is218-bench-and-bolt/blob/main/tests/test_app.py) · [status history PR #3](https://github.com/jec87/is218-bench-and-bolt/pull/3)

### One request, start to finish (actually run Dec 10)

Claude ran this in my session against a fresh database with a browser script: a rider account (`rider12`) submits, and staff (`admin1`) handle it.

| Step | What happened |
|---|---|
| 1. Store | Rider 12 signed up, signed in, and submitted "city bike, Flat rear tire" at `/request`. It saved, and My repairs showed Pending review. |
| 2. Queue | Staff signed in, and the request showed in the queue. |
| 3. Next allowed status | While pending, the only buttons were **Accepted** and **Declined** (they come from `STATUS_RULES`). |
| 4. Rejected action | Sent Pending review → Completed straight to the server: **HTTP 400**, status unchanged. |
| 5. Handoff | Accepted → Completed. Status shows Completed. |
| 6. History | Three rows: Submitted as Pending review (by Rider 12), Pending review → Accepted, Accepted → Completed (by Workshop admin), each with a time. |
| 7. Restart | Stopped the app (confirmed it was down), started it again, and signed back in as Rider 12. My repairs showed Completed, with all 3 history rows. |

Automated: `python -m pytest -q` → **23 passed**. Covers valid/invalid intake, allowed and rejected status changes, declined can't reopen, history, buttons matching the rules, privacy, and CSRF.

Rerun Dec 16 on main ([0f172f0](https://github.com/jec87/is218-bench-and-bolt/commit/0f172f0)) with the same steps: same results (buttons Accepted/Declined, HTTP 400, 3 history rows, Completed after restart), and 24 tests passed. **Planned:** I run these steps live on my Mac in the demo.

### What each person built

- **Jiyeon (Member 1):** intake form, validation, queue, status changes and tests (Nov 12); logins and the redesign (Dec 10).
- **Joyce (Member 2):** status history ([PR #3](https://github.com/jec87/is218-bench-and-bolt/pull/3)), status rules in one table with a drift test ([PR #4](https://github.com/jec87/is218-bench-and-bolt/pull/4)), the plan review ([PR #2](https://github.com/jec87/is218-bench-and-bolt/pull/2)), and the checks above.

### The customer's one change request: deferred

The kit's change for this scenario is one **"Needs follow-up" flag** on a request (a marker, not a new status). We didn't ask for it before finish week started. The kit says: "Once that week starts, defer new scope and discuss only finishing the agreement." So we're **deferring it**.

- **If built later:** one yes/no column on `repairs`, a toggle on the detail page, a marker in the queue, and 2 tests (set it; it survives restart). About 30 min.
- **Why not now:** the deadline is today, and the agreed workflow had to work first.

### Real peer (separate from the simulated customer)

A peer from outside the class tried the app on my Mac (Dec 10). See Review 2. Everything worked, and they had no suggestions. Their later task, suggestion ([issue #7](https://github.com/jec87/is218-bench-and-bolt/issues/7)), change and retest are in Improve and Hand Off.

### Teammate check

Jiyeon checked the status-history work and this section on Dec 10.

### AI use (Review 3)

Claude wrote the browser script for the end-to-end and restart check, ran it, and drafted this section. I chose to defer the change request.

### Review 3 submission line (Joyce)

Member 2: built status history and the single status-rules table, then ran the full request path (store → queue → rejected action → handoff → restart) and recorded the customer change as deferred.

## Improve and Hand Off

After the required-field markers were added, my teammate repeated
the task, submitted another repair request, and checked its status
successfully.

| Record | Evidence |
|---|---|
| Reviewer / date / version | A peer from outside the class, Dec 10, 2026, on `main` at [c516bc3](https://github.com/jec87/is218-bench-and-bolt/commit/c516bc3), running on my Mac |
| Task (no coaching) | "Make a rider account, submit a repair request for a flat tire, then check its status." |
| What happened | They finished the whole task without getting stuck. |
| Their suggestion | Mark required fields with a red star, so you know before submitting instead of finding out after leaving one blank. |
| Issue | [#7](https://github.com/jec87/is218-bench-and-bolt/issues/7). Response: act. |
| Change | [d36f34c](https://github.com/jec87/is218-bench-and-bolt/commit/d36f34c): red star on the 5 required fields (rider name, bike type, type of repair, description, payment), a "* Required" note at the top, and "Select all that apply" → "Select at least one". |
| Retest | New test `test_required_fields_are_marked_before_submitting`: failed before the change, passes after. `python -m pytest -q` → **24 passed**. The peer looked at the updated form and said it looks easier to navigate as a customer. Issue closed. |

### Architecture (final)

```
Rider browser ─┐
               ├─HTML forms─> Flask app (app.py) ──SQL──> SQLite (repairs.db)
Staff browser ─┘                 │
                                 ├─ sign-in: riders and staff are separate roles (checked on the server)
                                 ├─ STATUS_RULES: one table of allowed status changes
                                 │    (the server checks it; the detail page builds its buttons from it)
                                 ├─ repairs: each request and its current status
                                 └─ status_history: one row per change (from, to, who, when)
```

**One design decision I can explain:** every allowed status change also writes a `status_history` row in the same database transaction. If the update doesn't happen (for example, another tab changed it first), no history row is written. So the history never shows a change that didn't happen.

### Handoff

- **Version:** `main` after this section is merged.
- **Setup:** Python 3.12. Run `python3 -m venv .venv` and `.venv/bin/pip install -r requirements.txt`. Make a staff account with `.venv/bin/flask --app app create-admin`. Start it with `.venv/bin/flask --app app run --port 5003` and open http://127.0.0.1:5003. I did this setup from a fresh clone on my Mac on Dec 10.
- **Checks:** `.venv/bin/python -m pytest -q` → 24 passed. The full request path and restart check are in Integrated Build.
- **Limits:**
  - It runs locally.
  - The customer's "Needs follow-up" change is deferred.
  - The browser-only demo in `docs/` doesn't have status history.
  - An older README line says `python app.py`, which doesn't start the server. Use `flask run` above.

### Simulated customer acceptance

Completed. We checked the agreed features with the simulated
customer, who accepted them.

This is AI role-play (the customer kit's customer mode, Maya Chen), not a real person, and it is kept separate from the real peer above. Dec 16:

- **Maya asked for** one requested workflow, one rejected action, and the request still saved after a restart.
- **Evidence shown to her** (rerun Dec 16 on [0f172f0](https://github.com/jec87/is218-bench-and-bolt/commit/0f172f0), see Integrated Build): a rider submitted a flat-tire request → staff saw it in the queue → only Accepted/Declined were offered → Pending review → Completed was refused (HTTP 400) → Accepted → Completed → the rider still saw Completed, with 3 history rows, after the app restarted. `pytest` → 24 passed.
- **Maya's summary:** rider intake, the one queue, accept/decline/complete, the blocked jump to Completed, and saving across restarts match what we agreed. The "Needs follow-up" flag is still deferred, so that stays open. She accepts the agreed workflow on that condition. (Simulated feedback only. Not a grade, and not a security check.)

### What I learned using an AI agent

I expected Claude to build things fast, and it did. It built status history with tests first and they passed. But it also got things wrong: it told me to run `python app.py`, which doesn't start this app, and some of its explanations confused me until I checked our actual files. Next time I'd read our customer notes and README myself first and ask the AI to quote the file instead of explaining from memory.
