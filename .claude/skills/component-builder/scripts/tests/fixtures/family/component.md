# Component spec: receipts and warranties

## The parts and their seeds

**1. receipt-filer** files a dropped receipt. Spec: `receipt-filer.md`.
Its seed (copied into its spec):
- **What it is:** the skill that reads a dropped receipt and files it.
- **Who it is for:** anyone who keeps losing receipts.
- **What goes in:** a receipt the person drops in.
- **What comes out:** a filed copy, read back to the person.
- **What it must never do:** delete a receipt.
- **Done when:** the receipt can be found again in under a minute.

**2. warranty-watch** warns before a warranty ends. Spec: `warranty-watch.md`.
Its seed (copied into its spec):
- **What it is:** the skill that watches warranty dates.
- **Who it is for:** anyone who has missed a warranty date.
- **What goes in:** the filed receipts.
- **What comes out:** a warning a month before a warranty ends.
- **What it must never do:** send anything off the computer.
- **Done when:** every dated warranty has its warning.

**3. spend-summary** shows where the money went. Spec: `spend-summary.md`.
Its seed (copied into its spec):
- **What it is:** the skill that writes a monthly spending page.
- **Who it is for:** anyone who wants to see the month at a glance.
- **What goes in:** the filed receipts.
- **What comes out:** one page a month.
- **What it must never do:** give advice on what to buy.
- **Done when:** the month's total matches the filed receipts.
