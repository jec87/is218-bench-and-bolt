# Bench & Bolt — Bicycle Repair Management

**IS218-003 | Group Customer Studio | Fall 2026**

## Project Overview

Bench & Bolt is a bicycle repair management application
that connects customers with workshop staff through
a centralized repair management system.

## Current Implementation

The application has been implemented and tested locally.

### Customer Features

- Customer registration and secure login
- Personalized customer dashboard
- Repair request submission
- Multiple repair service selections
- Automatic price estimates
- Bicycle photo uploads
- Cash or card payment preference
- Repair tracking numbers
- Repair history and status tracking
- Editing pending repair requests

### Staff Features

- Protected staff login
- Repair management dashboard
- Requested, in-progress, completed and overdue filters
- Repair search and detailed records
- Repair acceptance and rejection
- Repair status management
- Cash and card payment recording
- Earnings analytics
- Monthly revenue charts
- Revenue breakdown by repair service
- Payment method breakdown

### User Interface

- Custom forest-green and orange branding
- Original bicycle illustration
- Separate public and authenticated experiences
- Simplified role-specific navigation
- Consistent typography
- Responsive layouts

### Security

- Hashed passwords
- Role-based authorization
- CSRF protection
- Customer repair privacy
- Server-side input validation
- Protected staff operations

### Technology

- Python
- Flask
- SQLite
- HTML, CSS and Jinja
- Pillow
- pytest

## Automated Testing

Latest local verification: December 10, 2026.

**18 tests passed, 0 failed.**

Tests cover authentication, repair submission,
validation, status transitions, customer privacy,
payment recording, analytics access and CSRF protection.

Run tests:

    python3 -m pytest -q

## Run Locally

    python3 -m pip install -r requirements.txt
    python3 -m flask --app app run --port 5003

Open http://127.0.0.1:5003/

## Project Links

- [GitHub Repository](https://github.com/jec87/is218-bench-and-bolt)
- [Browser Demo](https://jec87.github.io/is218-bench-and-bolt/)

The browser demo is a separate earlier prototype.
The full Flask application includes the latest features.

## Development Progress

- [x] Initial project planning
- [x] Database implementation
- [x] Repair management workflow
- [x] Customer and staff authentication
- [x] Customer portal
- [x] Staff dashboard
- [x] Payment recording
- [x] Earnings analytics
- [x] Interface redesign
- [x] Automated testing
- [x] GitHub integration

The implemented scope also includes payment
recording and earnings analytics.
Formal approval of the expanded scope and final partner
review are not documented here.

AI assistance was used during implementation and testing.

---

## Original Project Planning Record

The following section preserves the original assignment
planning, proposed responsibilities and customer agreement.
It represents the initial project stage, not current status.


# Bench & Bolt — Repair Inquiry Queue

## IS218-003 — Group Customer Studio
Review 1: Plan

## Customer
Bench & Bolt is a fictional neighborhood
bicycle repair shop owned by Maya Chen.

The shop needs one place to organize
repair inquiries and track their statuses.

## Scope Comparison

### Option A — Staff Intake
A coordinator enters walk-in repair
inquiries and manages them in one queue.

### Option B — Rider Intake
Riders submit inquiries online.
A coordinator reviews them in the queue.

### Selected Scope: Option B
Our team chose rider intake so riders
can submit inquiries and check their
status, while staff keep one queue.

The simulated customer approved this scope.

## Four Agreed User Stories

1. Intake:
A signed-in rider can submit a valid repair inquiry.
The system generates an ID and starts
the request as Pending review.

2. Review:
Staff can view saved repair inquiries
in a queue, including their details
and current statuses.

3. Decision:
Staff can accept or decline pending
inquiries and complete accepted ones.
Invalid status changes are rejected.

4. Confirmation:
The rider can see the request ID and
Pending review status after submission.
Queue and detail views stay consistent.

## Data Rules
- Generated inquiry ID
- Synthetic rider label
- Bike type: city, road, other
- Problem description: 1-240 characters
- Optional preferred day: max 40 characters
- Status
- Creation order

## Status Workflow

Pending review -> Accepted -> Completed

Pending review -> Declined

Completed and Declined are final statuses.

A request cannot go directly from
Pending review to Completed.

## Validation Rules
- Reject blank problem descriptions
- Reject unsupported bike types
- Reject descriptions over 240 characters
- Reject preferred-day text over 40 characters
- Invalid requests must not be saved

## Persistence
All records must remain saved after
the application closes and restarts.

Queue and detail views must display
the same stored information.

## Proposed Architecture

Browser (HTML/CSS)
       |
       v
Flask Application
       |
       v
SQLite Database

The application will run locally for
trusted repair shop staff.

If deployed publicly, coordinator actions
must be protected by server-side
authentication and authorization.

## Proposed Technology
- Python
- Flask
- SQLite
- HTML/CSS
- pytest

## Planned Tests
1. Valid inquiry creates a saved record.
2. Blank problem creates no record.
3. Unsupported bike type is rejected.
4. Overlong input is rejected.
5. Pending review can become Accepted.
6. Pending review can become Declined.
7. Accepted can become Completed.
8. Pending review cannot become Completed.
9. Completed and Declined cannot change.
10. Records survive application restart.
11. Queue and detail views agree on status.

Tests have not been run.

## Design Experiment
Compare two ways to implement
status transitions:

A: Simple conditional checks

B: Centralized state-transition rules

We will compare clarity, invalid-transition
handling, and testability.

Experiment status: Planned.

## Team Responsibilities

Member 1:
- Initial repository and project plan
- Customer interview and scope notes
- Proposed intake form and validation
- Planned intake tests
- Review partner's queue/status work

Member 2:
- Review and revise the project plan
- Proposed queue and status management
- Planned persistence/status tests
- Review Member 1's intake work

Both:
- Agree on final responsibilities
- Cross-review each other's work
- Document real feedback in GitHub
- Integrate and test the full workflow

Assignments remain proposed until
both teammates confirm them.

## Customer Agreement
See [CUSTOMER-NOTES.md](customer-kit/CUSTOMER-NOTES.md).

Customer agreement: Confirmed in simulation.
Partner review of detailed plan: Pending.

## Current Checks
- Scope selected: Yes
- Customer interview: Completed in simulation
- Customer notes: Saved locally
- Partner cross-review: Pending
- Application implementation: Not started
- Automated tests: Not run

## Next
- Confirm team responsibilities
- Commit the customer notes and README
- Record real partner feedback
- Begin the first working application slice

## Updated interface and public browser demo

The Flask app now shares navigation, styling, and status displays across intake,
queue, details, and a confirmation screen that links to the saved inquiry.
Run locally for trusted staff with `python -m pip install Flask`, then
`python app.py`. Run the existing tests with `python -m pip install pytest`
and `python -m pytest -q` from this repository.

The separate demo in `docs/` follows the same intake and status rules.
It saves fictional inquiries in this browser's localStorage. It has no shared
staff database. Open it with `python -m http.server 8000 --directory docs`.
For GitHub Pages, choose **Deploy from a branch**, **main**, and **/docs** under
Settings → Pages after merging these changes. The demo's intended URL is
https://jec87.github.io/is218-bench-and-bolt/.

This UI work and browser demo were implemented with AI assistance. Human peer
review and final handoff remain pending. The existing planning record above
retains the original scope and customer agreement.
