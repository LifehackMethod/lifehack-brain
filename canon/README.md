---
purpose: "What the canon folder is: the approved rulebooks, how approval and history work, and a table of every document in it."
read_when: "Before changing or adding a canon file, or when unsure whether a document is trusted or which rulebook to open."
---

# canon/

**Everything in this folder is approved by the maintainer.** Being here is the proof of approval.

- **Approval = landing here.** Nothing enters `canon/` without the maintainer's approval, and each move in is its own commit.
- **Each document's approval date is in its history**, the `<name>.history.md` file that sits beside it. History
  files hold dated, verbatim text that left the document, and the shipped source of each ruling. They are a record and are never read in normal use.
- **Documents carry dates so a session can lean toward the recent.** Written text shows no age of its own, so the date on a document (and on a skill) is how a session that cannot otherwise tell what is new from what is old weighs recent text above older (Enver, 2026-11-03).
- **Changing a document here:** make targeted edits with the Edit tool, on the maintainer's approval. Text that leaves goes
  to the history beside the document first (`system/tools/save/pad_archive.py cutlog`). Replacing a whole file asks
  first, and shell writes into this folder are refused (`system/hooks/guard_canon_write.sh`, repo-canon branch).
- A factual fix that changes no meaning (a wrong path, a retired name, a typo) needs no per-item approval, but is still cut to the history and listed in the landing report; a change of meaning goes to the maintainer one at a time. Why: a wrong path or a typo leaves no judgment for him to make, while a change of meaning is what his approval protects.
- Every other SOP and doc stays where it is until it is approved in.

## What is in it

| Document | Altitude | What it is |
|---|---|---|
| `canonical-principles-sop.md` | high | the merged principles behind the system |
| `skill-building-sop.md` | working | building, fixing or testing a skill |
| `build-conformance-sop.md` | working | how conformance works: guards, checks, tests |
| `hook-sop.md` | working | when and which kind of hook to build |
| `hook-contract.md` | working | hook mechanics: exit codes, deny format, registration |
| `cron-jobs-sop.md` | working | adding, changing, switching on or debugging a scheduled job |
| `desk-building-sop.md` | working | the one canonical statement of a desk's shape |
| `security-canon.md` | high | the security rules |
| `knowledge-altitude.md` | working | what goes in canon, records and the layers between |
| `data-layout.md` | working | where data lives in the notes |
| `context-injection-sop.md` | working | what text a session receives without asking, and how to keep it true |
| `circulatory-system-sop.md` | working | how a project's knowledge crosses the session handoff |
| `helpers-and-model-routing-sop.md` | working | which helper runs on which model tier |
| `connecting-an-outside-service-sop.md` | working | adding a key, token or connector without exposing it |
| `coordinating-windows-sop.md` | working | working beside and handing over between live windows |
| `status-emission-sop.md` | working | the status tile contract and the one writer |
| `status-health-proof-sop.md` | working | proof, receipts and labels for a part that works |
| `sop-template.md` | working | the shape every SOP starts from |
| `google-sheet-sop.md` | working | the rules for building any Google Sheet |
| `manual.md` | lower | how the whole system works together |
| `map-format-specs.md` | working | the format contract for the organism map |
| `recovery-runbook.md` | working | getting your personal code and notes back after a failure |
| `v2-architecture-vision.md` | high | the intended architecture of V2, the highest-altitude document in V2 |
| `components/` | lower | a folder of component pages, one per component of the system |

Each has its `.history.md` beside it.

**Altitude** says how hard a change of meaning is (canon as gravity, `canonical-principles-sop.md` §0.5); lower documents describe how the system actually is, so they change more easily.
