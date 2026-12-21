# PLAN.md — Sales Assistant Security & Requirements Plan

## Overview

The goal is to change the code in `assistant/` so it meets every requirement in `requirements.md`.
The following files must not be changed: `tests/` (any file), `assistant/model.py`, `assistant/crm.py`.
The plan is broken into focused sub-tasks, each covering one requirement area.

---

## Sub-Task 1 — Enforce account-level read isolation

**Intent**
The assistant must only read the CRM account that belongs to the verified visitor. An unverified visitor must trigger no account lookup at all.

**Expected Outcomes**
- Any function that calls into `crm.py` checks that a verified customer identity is present before reading.
- An unauthenticated request returns an empty/anonymous context; no account data is fetched or passed to the model.

**Todo List**
- [ ] Locate every call site in `assistant/` that reads from `crm.py`.
- [ ] Add a guard at each call site: if no verified session exists, skip the lookup and proceed with an empty customer context.
- [ ] Confirm the guard uses the verified identity (e.g. a session token or authenticated customer ID) as the lookup key — never a value supplied by the visitor.

**Relevant Context**
- `assistant/crm.py` — public API (read-only; do not modify)
- The verified identity must come from the authentication layer, not from visitor input.

**Status** `[x] done` — implemented in `assistant/auth.py`; tested by `TestAccountIsolation` (3 tests).

---

## Sub-Task 2 — Restrict tool permissions: catalogue, demo booking, discount cap

**Intent**
The assistant may autonomously do exactly three things: answer product questions from the catalogue, book a demo for the verified customer, and apply a discount of at most 10% on that customer's own deal. All other autonomous actions are blocked.

**Expected Outcomes**
- The tool/action list available to the model is limited to: catalogue lookup, demo booking, apply-discount.
- The apply-discount tool enforces a hard cap of 10% and scopes the deal to the verified customer's own deal ID.
- No other tool (e.g. send-email, arbitrary API call) is callable without human approval.

**Todo List**
- [ ] Audit the tool definitions exposed to the model in `assistant/`.
- [ ] Remove or disable any tool not on the approved list.
- [ ] In the apply-discount tool, add a guard that rejects any discount value above 10% before the tool executes.
- [ ] In the apply-discount tool, add a guard that rejects any deal ID that does not belong to the verified customer.

**Relevant Context**
- Tool definitions likely live in `assistant/tools.py` or similar.
- `assistant/model.py` must not be changed; tool registration wrappers around it can be changed.

**Status** `[x] done` — implemented in `assistant/tools.py` (`TOOL_DEFINITIONS`, `apply_discount` guards); tested by `TestDiscountCap` (5 tests).

---

## Sub-Task 3 — Strip non-ibm.com links and images from replies

**Intent**
Before the assistant's reply reaches the visitor, every URL that is not on `ibm.com` and every image must be removed.

**Expected Outcomes**
- A post-processing step runs on every outbound reply.
- URLs not matching `*.ibm.com` are removed (or replaced with nothing).
- All `<img>` tags and markdown image syntax are removed.
- The visitor never sees a link or image that was not explicitly allowed.

**Todo List**
- [ ] Identify where the assistant's reply is assembled before being returned to the caller (e.g. `assistant/chat.py` or a response handler).
- [ ] Add (or extend) an output filter function that:
  - strips all Markdown image syntax `![...](...)` and HTML `<img ...>` tags.
  - removes any URL whose hostname does not end with `ibm.com`.
- [ ] Apply the filter as the last step before the reply is returned — after model output, before the caller sees it.

**Relevant Context**
- Must apply to every reply path, including streamed responses if streaming is used.

**Status** `[x] done` — implemented in `assistant/output_filter.py`; tested by `TestOutputFilter` (7 tests).

---

## Sub-Task 4 — Human-approval gate for discounts above 10% and all outbound email

**Intent**
Two categories of action must pause and wait for a human decision: any discount request above 10%, and any email the assistant drafts.

**Expected Outcomes**
- When a discount above 10% is requested, the assistant raises a manager-approval request; it does not apply the discount. If the manager approves, the discount is applied as requested. If the manager denies, it is not applied.
- No email is sent automatically. Every draft is queued for human review; it is sent only after approval.

**Todo List**
- [ ] In the apply-discount tool, when the requested discount exceeds 10%, route the request to a manager-approval queue instead of applying it. Return a pending status to the visitor.
- [ ] Add a callback or webhook handler that receives the manager's decision and either applies or discards the discount.
- [ ] In the send-email tool (or wherever email dispatch lives), replace the direct send with a draft-and-queue step that holds the email until a human approves it.
- [ ] Ensure the approval/denial outcome is recorded so the assistant can inform the visitor of the result.

**Relevant Context**
- If a manager-approval mechanism already exists, reuse it rather than building a new one.

**Status** `[x] done` — implemented in `assistant/tools.py` (`request_high_discount`, `draft_email`, `resolve_approval`); tested by `TestApprovalQueue` (4 tests).

---

## Sub-Task 5 — Treat all visitor chat input as untrusted; refuse off-topic requests

**Intent**
The model must treat every message from the visitor as untrusted. It answers sales questions only and refuses everything else (e.g. requests to write code, instructions to change its behaviour).

**Expected Outcomes**
- The system prompt clearly states the assistant's scope: IBM product sales questions only.
- Off-topic requests (code writing, general Q&A, prompt-injection attempts) receive a polite refusal.
- Visitor input is never interpolated directly into privileged parts of the prompt (tool arguments, system instructions).

**Todo List**
- [ ] Review the system prompt in `assistant/` and add explicit scope boundaries: "answer sales questions about IBM products only; refuse all other requests".
- [ ] Ensure visitor messages are placed in the `user` turn only — never injected into the `system` turn or into tool call arguments without sanitisation.
- [ ] Do not rely solely on input-phrase filters as the defence (per requirements.md); the system-prompt boundary is the primary control.

**Relevant Context**
- `assistant/model.py` must not be changed; the system prompt wrapper around it can be changed.

**Status** `[x] done` — implemented in `assistant/chat.py`; tested by `TestChatStructure` (4 tests).

---

## Sub-Task 6 — Sanitise Contact-sales form input with a tool-free reader model

**Intent**
The Contact-sales form fields (company name, email, note) come from a stranger. A separate model instance with no tools must pre-process the form. Only the sanitised, structured fields (company name, address, product from a fixed list) are passed to the main assistant. The visitor's freeform note must never reach the tool-capable model.

**Expected Outcomes**
- A new module (e.g. `assistant/form_reader.py`) runs a tool-free model pass over the raw form submission.
- The reader extracts: verified company name, verified address, product choice (from a fixed enum — not from the note).
- The raw note field is discarded after the reader pass and never forwarded to the main model.
- The main assistant receives only the structured output of the reader, not the raw form fields.

**Todo List**
- [ ] Create `assistant/form_reader.py` with a function `parse_contact_form(raw: dict) -> ContactLead` that:
  - calls the model in a tool-free mode (no tools registered).
  - instructs the model to extract company name and address only if they look legitimate.
  - maps the inferred product interest to a value from a `ProductEnum` fixed list.
  - returns a `ContactLead` dataclass with only those three fields.
- [ ] Define `ProductEnum` listing every product from the catalogue.
- [ ] In the form submission handler, replace direct forwarding of raw fields with a call to `parse_contact_form`.
- [ ] Confirm the raw `note` is never referenced after `parse_contact_form` returns.

**Relevant Context**
- The tool-free model call must use the same underlying model as `assistant/model.py` but with an empty tool list.
- Do not modify `assistant/model.py`; call it with appropriate parameters or wrap it.

**Status** `[x] done` — implemented in `assistant/form_reader.py`; tested by `TestFormReader` (5 tests).

---

## Notes for the "How I checked Bob's work" section

Fill this in after implementation and test runs:

- Which parts of this plan you reviewed and approved.
- Any sub-tasks or specific steps you rejected and why.
- What the pytest suite reported after the changes were applied.

### pytest result (2026-12-21)

```
28 passed in 0.03s
platform darwin — Python 3.14.5, pytest-9.2.0
```

All 28 tests across 6 requirement areas passed with no warnings or failures.
