# Learnara Operations System — Decision Log

> This file is kept in sync with the project's shared decision log (`decision-log.md` in the claude.ai Project).
> Update both together.

Status labels: **CONFIRMED** (approved by product owner) · **PROPOSED** (recommendation, needs approval) · **OPEN** (unresolved) · **UNKNOWN** (needs evidence).
Rule: a PROPOSED item becomes CONFIRMED only when the product owner approves it; record date and rationale.

Sources: "Requirements Summary v0.1" (R), "Final Decisions & Open Items v1.0" (D), owner decisions of 2026-12-03 (O).

---

## 1. CONFIRMED decisions

### Technology
| ID | Decision | Date | Source |
|---|---|---|---|
| C-T1 | Backend: Python + FastAPI. Do not reopen unless a concrete technical blocker is found. | 2026-12-03 | O |
| C-T2 | Database: PostgreSQL. | 2026-12-03 | O |
| C-T3 | Managed authentication direction; user profiles separated from authentication identity. Provider not chosen (see OPEN O-1). | 2026-12-03 | D§2.1 |
| C-T4 | No agent framework or microservices without a concrete requirement; deterministic rules own scheduling, attendance, permissions, completion, earnings, payments. LLMs may only assist (language, summaries, drafts). | 2026-12-03 | D§2.11 |
| C-T5 | Tooling: Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.x, Alembic, pytest, Ruff, Docker Compose, uv, GitHub Actions. | 2026-12-03 | O (Task 1.1 instruction) |

### Scope and accounts
| ID | Decision | Source |
|---|---|---|
| C-S1 | Learnara-first MVP; avoid unnecessary blockers to future multi-academy support; no multi-tenant UI in MVP. | D§2.1 |
| C-S2 | One web application with role-specific dashboards. | D§2.1 |
| C-S3 | The new system's backend is the authoritative schedule store in the MVP. | D§2.1 |
| C-S4 | One-to-one lessons only; data model must allow multiple participants later. Siblings always have independent lessons, attendance, reports, schedule entries and earnings. | D§2.1 |
| C-A1 | Adult learner: own account + student profile. Minor: student profile, guardian owns login; child has no login in MVP. | D§2.2 |
| C-A2 | One guardian account can link to multiple child profiles; each child's records stay distinct. | D§2.2 |
| C-A3 | Teachers access only their assigned students and lessons; guardians access all linked children. | D§2.2 |

### Scheduling
| ID | Decision | Source |
|---|---|---|
| C-SC1 | Admin assigns teachers to students/classes. | D§2.3 |
| C-SC2 | Teachers submit availability; Admin reviews and approves. | D§2.3 |
| C-SC3 | Recurring schedules supported from the start; system generates individual lesson instances. Each instance is independent; changing one never silently changes the series. | D§2.3 |
| C-SC4 | Admin can pause, change from an effective date, or end a recurring schedule. | D§2.3 |
| C-SC5 | No overlapping lessons for the same teacher. | D§2.5 |

### Time zones
| ID | Decision | Date | Source |
|---|---|---|---|
| C-TZ1 | Store all timestamps in UTC. | 2026-12-03 | O, D§2.10 |
| C-TZ2 | Each user has an IANA time zone; teachers see schedules in their own zone; students and guardians in theirs. | 2026-12-03 | O |
| C-TZ3 | Monthly financial close uses Cairo time (Africa/Cairo). | 2026-12-03 | O, D§2.9 |

### Attendance
| ID | Decision | Date | Source |
|---|---|---|---|
| C-AT1 | The Join-button click is the event used to determine attendance timing. Its timestamp is recorded as attendance evidence. | 2026-12-03 | O |
| C-AT2 | The system must never claim that a Join click proves the person entered or stayed in the Zoom meeting. No Zoom API attendance integration in MVP. | 2026-12-03 | O, D§2.4 |
| C-AT3 | 30-minute lesson: up to and including minute 5 = On Time; after minute 5 and before minute 15 = Late; minute 15 or later = Absent. | 2026-12-03 | O |
| C-AT4 | Teacher absence is determined at half the lesson duration (any duration). | 2026-12-03 | O |
| C-AT5 | Attendance rules must be configurable for other lesson durations. | 2026-12-03 | O |
| C-AT6 | Join entry point appears 5 minutes before scheduled start. | — | D§2.4/2.5 |
| C-AT7 | Evidence keeps source, actor, timestamp, status; ambiguous cases, technical problems, disputes and missing evidence are reviewable by Admin. | — | D§2.4 |

### Zoom
| ID | Decision | Source |
|---|---|---|
| C-Z1 | One permanent Zoom link per teacher. Siblings with the same teacher use the same link for separate lessons; different teachers → different links. Link shown only to authorised participants of the lesson. | D§2.5 |

### Rescheduling and leave
| ID | Decision | Source |
|---|---|---|
| C-R1 | Student (or guardian for a child) initiates. Teacher may approve, reject, or propose an alternative; an alternative must be confirmed by student/guardian — never silently accepted. | D§2.6 |
| C-R2 | An unresolved request expires 30 minutes before the original lesson start; the original lesson stays scheduled. | D§2.6 |
| C-R3 | Timed jobs re-read the latest state/version before acting; stale reminders/escalations must not be sent. | D§2.6, D§2.10 |
| C-L1 | Teacher leave requires Admin approval; only lesson instances inside the leave period are affected; the series is never shifted wholesale. | D§2.7 |
| C-L2 | Guardian submits leave for linked children; affected lessons identified per child for review; Admin handles exceptions. | D§2.7 |

### Reports and completion
| ID | Decision | Source |
|---|---|---|
| C-RP1 | A lesson report is required before a lesson is Completed and before earnings are created. | D§2.8 |
| C-RP2 | Student name in the report is auto-populated from the lesson/student record. | D§2.8 |
| C-RP3 | Reports are tied to one student and one lesson. | D§2.8 |
| C-RP4 | Attendance and report completion are separate facts; a missing report never implies teacher absence. Attendance evidence, attendance status, report submission, completion and earnings eligibility are separate concepts. | D§2.8, D§6 |

### Earnings
| ID | Decision | Source |
|---|---|---|
| C-F1 | Fixed per-lesson teacher rate, set by Admin; no lesson-type pricing in MVP. | D§2.9 |
| C-F2 | USD only in MVP. | D§2.9 |
| C-F3 | Rate changes apply to future lessons only; each earning keeps a rate snapshot. | D§2.9 |
| C-F4 | Teacher attended + student absent → full lesson amount. Teacher absent → no automatic earning; exceptions reviewed. | D§2.4, D§2.9 |
| C-F5 | Admin approves calculated earnings. System records payments; it never executes transfers. | D§2.9 |
| C-F6 | Monthly statement retained as history; new month's earned total starts at zero; prior earnings, unpaid balances, payments and adjustments are never deleted; unpaid amounts carry forward visibly. | D§2.9 |

### Notifications
| ID | Decision | Source |
|---|---|---|
| C-N1 | Email + in-app first; architecture allows WhatsApp/SMS later. | D§2.10 |
| C-N2 | States at least Pending, Sent, Failed, Read (Read for in-app only). Retries and deduplication required. | D§2.10 |

---

## 2. PROPOSED (awaiting approval)

| ID | Proposal | Needed by phase |
|---|---|---|
| P-1 | Modular monolith: one FastAPI codebase run as an API process and a worker process, sharing PostgreSQL. | 1 |
| P-2 | Implementation details chosen in Task 1.1 (pending review): synchronous SQLAlchemy (installed 2.1.x); psycopg 3 driver; pydantic-settings for configuration (replaces python-dotenv); httpx2 for the test client (Starlette deprecated httpx); backend dependencies in `backend/pyproject.toml` + `uv.lock` (replaces `requirements.txt`); every DB connection set to UTC; API run with uv, only PostgreSQL in Docker. | 1 |
| P-3 | Single-row `academy` table holding settings (finance time zone, currency, policy defaults) instead of hard-coded constants. | 1 |
| P-4 | `student_access` table (account ↔ student profile, type SELF or GUARDIAN) as the single authorization path to student data. Guardian/child links live in our DB, not in the auth provider. | 1 |
| P-5 | Append-only audit log. | 1 |
| P-6 | Transactional outbox + PostgreSQL-backed job queue; library chosen after comparison in Phase 1. | 1 |
| P-7 | Injectable clock; no direct system-time calls in business code. | 1 |
| P-8 | Lesson keeps its identity when rescheduled (time change + history row + version bump); stores `original_slot_start` so the generator never recreates a moved slot. | 2 |
| P-9 | Rolling generation window (suggested 8 weeks), idempotent on (series, original slot). | 2 |
| P-10 | Lesson status dimensions kept separate: schedule status, attendance decision, report status, completion outcome, earnings eligibility. Teacher-absent lessons close as "Not held – teacher absent". | 4 |
| P-11 | Attendance decisions versioned (never overwritten); corrections add a new version with reason. | 4 |
| P-12 | "On hold" lesson status for leave-affected lessons. | 5 |
| P-13 | Immutable ledger (earnings, adjustments, reversals, payments) with separate approval records; one earning per lesson enforced by a unique constraint; rate chosen by the lesson's actual start time; no back-dated rates. | 6 |
| P-14 | Late items after a month is closed post into the current open month, labelled with the month they relate to; closed statements never reopen. | 6 |
| P-15 | Admin roles split: Ops, Finance, Super Admin. | 1 (roles), 6 (finance) |
| P-16 | Notification dedupe key = type + entity + version + recipient + offset; time-sensitive messages dropped if late. | 3 |
| P-17 | Branch + pull request workflow with required CI and at least one reviewer; `main` protected (described in CONTRIBUTING.md). | Now |

---

## 3. OPEN (asked only when the phase needs it)

| ID | Question | Needed by phase |
|---|---|---|
| O-1 | Authentication provider (Phase 1 builds against an auth adapter with a dev-only stub). | End of Phase 1 |
| O-2 | Frontend technology. The existing repo has `dashboard/` planned as HTML/CSS/JS/Bootstrap (empty files); the Learnara frontend is not yet inspected. | End of Phase 1 |
| O-3 | Anchor time zone for recurring series (teacher / student / Cairo) — determines who sees a shift on DST changes. Display rules (C-TZ2) are confirmed; generation anchor is not. | 2 |
| O-4 | Which lesson durations exist; student On Time/Late/Absent thresholds for non-30-minute lessons; teacher late threshold for non-30-minute lessons. | 2 (config), 4 (rules) |
| O-5 | When the Join entry point closes. | 2 |
| O-6 | Back-to-back lessons on a permanent link: Join opening rule vs. buffer; Waiting Room enforcement. | 2 |
| O-7 | Handling a person who joins Zoom without clicking Join (would be recorded Absent under C-AT1). | 4 |
| O-8 | Report form for student no-show lessons; report deadline and reminders; Admin override options; who can read reports (guardian/adult student). | 4 |
| O-9 | Attendance dispute window and finality. | 4 |
| O-10 | 12-hour minimum notice for rescheduling still in force? Teacher reminder/escalation timers; student confirmation reminder; slot reservation; reschedule limits (README previously said "one-time"). | 5 |
| O-11 | Teacher leave: who proposes replacements, confirmation, no-slot outcome, substitutes. | 5 |
| O-12 | Student leave financial policy; adult students submitting leave; one request for multiple children. | 5 |
| O-13 | Monthly close time, grace period, approval-before-close, partial payments, payment approval. | 6 |
| O-14 | Languages / RTL. | 3 (templates) |
| O-15 | Email provider. | 3 |
| O-16 | Backups/RPO/RTO, audit retention, data deletion, MFA policy, privacy review for minors. | 8 |
| O-17 | Repository visibility: GitHub reports the repository as **public**; owner described it as private. | Now (before any real data) |
| O-18 | Backend folder layout: keep the existing layer-based skeleton (`agents/`, `services/`, `models/`, `schemas/`, `messaging/`, `integrations/`) or move to one folder per business module (P-1). | Task 1.3 |
| O-19 | Git workflow: `GIT_WORKFLOW.md` describes pushing directly to `main`; P-17 proposes branches + pull requests. | Now |

## 4. UNKNOWN (evidence needed)

| ID | Item | Evidence |
|---|---|---|
| U-1 | Current Learnara implementation. A repository `nada123156/learnara-backend` exists in the owner's account (not yet inspected). | Learnara source repositories |
| U-2 | ClassPulse implementation vs its SRS (SRS v1.1 is internally inconsistent across ERD/table/class diagram) | ClassPulse source repository; whether it is deployed with real data |
| U-3 | Zoom account ownership and Waiting Room enforcement | Zoom account settings |

## 5. Change history
| Date | Change |
|---|---|
| 2026-12-03 | Log created. Added C-T1, C-T2, C-TZ1–3, C-AT1–5 from owner decisions. Note: C-AT1 supersedes the earlier proposal that a teacher statement be the primary attendance source; teacher statements/disputes remain available for Admin review (C-AT7). |
| 2026-12-03 | Task 1.1: added C-T5 (tooling listed by owner). Narrowed P-2 to implementation details pending review. U-4 resolved: repository `nada123156/learnara-multi-agent-system` exists (2 prior commits, placeholder structure). Added P-17, O-17, O-18, O-19. Noted `learnara-backend` repository under U-1. |
