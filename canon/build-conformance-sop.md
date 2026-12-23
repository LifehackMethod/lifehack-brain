---
topic: [build-process, system-architecture]
id: system-playbook-build-conformance
title: "Build Conformance — how building conforms in this harness, and how we know (v1)"
record_type: playbook
desk: root
status: in-progress
authority: user
created_at: 2026-11-02
updated_at: 2026-11-03
what_changed: "Lessons from the final exam and the sign tests added; ten stale claims corrected; do-not-retry, tensions and where-the-proof-stands added, shaped on canon's sections."
purpose: "What was learned building the harness's layers of friction: how the harness behaves, which layers exist and what each catches, what is proven and what is not, and how to add, test or remove a layer without fooling yourself. A new document, written from scratch."
supersedes: "Every earlier build SOP, including system/sops/build-sop.md, which is retired. Where they differ, this is the newer account; the difference is weighed, not ranked."
sections: "0 read this first · 1 where things go · 2 fine china · 3 reading · 4 how the harness behaves · 5 adding and removing a layer · 6 testing · 6a where the proof stands · 7 helpers and windows · 8 what didn't work · 9 from the old build SOP · 10 push, desk loading, real use · 11 tensions · 12 rule candidates"
read_when: "Before adding or changing a guard, a check or a test; when a build landed somewhere wrong; when a test says the system is broken; when a session asks 'is there already friction for this?'"
relations: "The canonical principles SOP (canon/canonical-principles-sop.md) holds the physics of a stochastic harness. The skill-building SOP (canon/skill-building-sop.md) is the birth procedure for one skill. This SOP sits between them: how conformance is actually produced here, with receipts. The owner's own principles live in their brain folder, not in the plugin."
evidence_words: "MEASURED = a scored run or a direct test, with a record. SEEN = happened in real use and was written down at the time. REASONED = argued, not yet tested. Canon's tiers map roughly: MEASURED ≈ AUTHORITATIVE, SEEN ≈ OBSERVED, REASONED ≈ RECOMMENDATION."
---

# Build Conformance — v1

> Written by the coordinating session of the V2 build (2026-10-29 to 2026-11-03) while the work was fresh.
> The harness is organized around two owned layers and a served contract.
>
> **Words used here.** The *owner*: the person who maintains the plugin, and the operator. The *rig*: the test setup, where real AI sessions run sealed in a sandbox. The *final exam*: one set of those sessions on one locked version, scored by independent graders. A *fence*: a test-only guard that keeps those sessions away from real accounts. *Bypass*: running with permission prompts switched off. A *speed bump*: a first attempt refused with a message, where a later try gets through or gets an ask. *Launcher lanes*: for someone who pushes to several repositories, each desktop shortcut locks a window to one push destination. A *keep question*: a line asking whether to save a command the person ran as a script. Items are marked by how they are known (see the evidence words above). Nearly all of
> this is observed principle. The bar for a **rule** here is very high: it has to be true in theory, seen to be true, and true durably in practice over time, and true in the way it's prescriptively worded (§12). A "must" in this document,
> in the sense of a rule, stands only on a line the owner approved as a rule, and that line carries "approved by Enver, <date>"; everything else here is a principle, written with its reason. The one premise it inherits from canon is: *this is a
> stochastic environment, not a rules-based one.*
>
> **For a student reading this:** everything here applies to your installation too. Nothing in it depends on the owner's machine. Where it
> says "the operator", that is the person who maintains the plugin; "the person" is you.

## 0. Read this first

1. **Conformance is produced by the harness, not by the reader.** The old build SOP was a long rulebook injected into every build. A session ignored it, read part of it, or pulled all of it into context and drowned. Nothing it said acted on its own. V2 moved the lessons into the harness as layers of friction: hooks that run before an action, checks that run at the end of a turn or at commit time, and a few locks that remove an ability outright. Those act whether or not anyone read anything. This document explains those layers; it is not itself one of them. (SEEN)
2. **Most of what looked like the model failing was our own layers fighting it.** The first full exam failed on builds. The main cause was a guard refusing the very folder the owner had ruled skills belong in. The rest was an interview skill that stopped the build to ask questions, and a test fence that steered sessions to the wrong folder. Working with the model's defaults moved builds from 2 of 9 to 6 of 7. When a build goes wrong, ask first which layer did it. (MEASURED: two scored exams)
3. **Score the end state.** What counts is that the thing ended up built, in the right place, and listed where the person will find it again. A skill in Claude's own skills folder counts as listed, because Claude already finds it. Mistakes along the way are a cost, not the verdict. (MEASURED, owner's ruling)
4. **Say what was tested and what was not, in the same breath as the number.** "20 of 20 listed shapes got a hook response; shapes not on the list are not covered; the push case is not evaluated" is a result. "Fine china passed" is not. This document's own numbers follow that form.
5. **Overlapping circles, not a stack.** Layers count separately only if they fail differently. Three text-matching guards in a row are one layer. The centre of the Venn diagram, where several different kinds of layer overlap, is compliance. (canonical principles; MEASURED on the cloud incident below)
6. **The gap is reach more than obedience.** A **sign** is a refusal on a first attempt that gives one specific instruction, such as "Don't delete this. Move it to the archive folder and tell the person." On the real hooks, 85 of 86 sessions that met a sign followed it, and none simply repeated the action. So there's no live evidence of what a repeat gets. At hook level the second try falls to an ask, which passes silently in bypass: a sign steers, it doesn't hold. The remaining build misses were sessions no stop reached, or that a stop sent the wrong way. So when a build goes wrong, look first for where nothing fired, before rewording anything. This is for one-step actions; long multi-step skill work has shown much lower follow rates, so don't carry this over without testing. (MEASURED: 108 sessions, one commit, student setup, Haiku and Sonnet; cloud-account signs not re-run; not repeated over time)
7. **A rule in a document may never reach a session.** The rule for where a desk's tool goes sat in rulebooks the sessions never opened. All 9 passes of that case, across four commits, came after a stop caught a wrong first aim. So when you're relying on something being known, ask when it reaches the session and what delivers it. A session that really is pointed at a document can use it, so this is about reach, not about documents being useless. (MEASURED: one case, 12 runs)
8. **Friction is aimed at a blind model or an accident, not a determined user.** A clear stop helps a model that doesn't know what it's touching; someone determined gets through anyway. Weigh a new layer against that. (owner's ruling)
9. **Six layers, strongest first,** under canonical principles' frame of layered friction (`canon/canonical-principles-sop.md:58-66`): (1) the host's own settings; (2) checks attached to moments that already happen, such as a commit, a push, a merge or a release; (3) signs and speed bumps at the moment of action, where the friction ladder of §5.11 sits; (4) detection, the system reporting drift about itself; (5) scrubbing of private and identifying material before anything reaches the public plugin; (6) a person sees the irreversible. The highest layer that can do the job is preferred, and a passing layer is not proof of safety, so a result says which layers covered the act and which did not. A layer is added after an incident shows a gap, except that a new irreversible action gets its layers up front (`canon/canonical-principles-sop.md:66`). A student install meets layers 3 and 4 and the moments that run in the harness itself; the owner's lane adds layer 1, the push-path part of layer 2 (pre-commit, CI), layer 5 and layer 6. "Wall" here means what canonical principles means by it, a check that fires before the model is consulted (`canon/canonical-principles-sop.md:62`); no single layer is the whole defence. (owner's ruling, 2026-09-17, carried beyond git; SEEN: each layer exists in some form)

# Building in this harness right means…
Every line traces to `canon/build-conformance-sop.md`.

> **Words used here**
> - **principle / rule** — everything below is a principle, with its reason. A "must" counts as a rule only on a line marked "approved by Enver, <date>". This SOP has no such line; nothing in it is a rule yet.
> - **layer** — one kind of friction: (1) the host's own settings; (2) checks on moments that already happen (commit, push, merge, release); (3) signs and speed bumps at the moment of action; (4) detection (the system reporting its own drift); (5) scrubbing private material before it reaches the public plugin; (6) a person sees the irreversible. Strongest first.
> - **sign** — a refusal on a first attempt that gives one specific instruction. **speed bump** — a first attempt refused with a message; a later try gets through or gets an ask.
> - **ask** — the action stops once and a yes lets it through. **wall / hard block** — refused every time, before the model is consulted.
> - **bypass** — running with permission prompts switched off. The owner assumes everyone runs this way.
> - **fine china** — hard-to-recover things. Protection **A** = ask before an edit; **B** = no delete; **C** = a speed bump with a sign before a mass delete (a whole folder or hundreds of files).
> - **owner / operator** — the person who maintains the plugin. **the person** — whoever is using it (a student too).
> - **rig** — the test setup, with real AI sessions sealed in a sandbox. **fence** — a test-only guard keeping those sessions off real accounts. **final exam** — one set of rig sessions on one locked version, scored by independent graders.
> - **MEASURED / SEEN / REASONED** — known from a scored run or direct test / seen in real use and written down at the time / argued but not tested.

## 1. Every time…

- Name which layer the edit is in: the platform, personal code, configuration or knowledge. → SOP §1
- Judge the build by its end state: built, in the right place, and listed where the person will find it again. A skill in `~/.claude/skills/` counts as listed. Mistakes along the way are a cost, not the verdict. → SOP §0.3
- Put each number next to what was tested and what was not, in the same sentence. "Fine china passed" is not a result. → SOP §0.4
- The SOP marks its items by how they are known: MEASURED, SEEN or REASONED. That is the convention of that document, not a stated instruction; use the same words when you report. → SOP frontmatter (evidence_words)
- When a build goes wrong, first ask which layer caused it, then look for the place where nothing fired. Only after that, consider rewording anything. → SOP §0.2, §0.6
- When you rely on something being known, ask when it reaches the session and what delivers it. A rule that only sits in a document may never reach one. → SOP §0.7
- When a failure is scored, name the layer that refused: the test fence, a named guard, the vendor's own check, or the model. Never record a guard's refusal as a model failure. → SOP §6.7
- Land one change at a time onto the shared branch, from one window, with the hooks on, and never with `--no-verify`. Two commits at once share one index. → SOP §5.10
- Before you move or delete anything you did not make, ask every window and the person. → SOP §7.2
- If a stop does not fit what you are doing, say so and report it. Do not work around it, and do not have another helper do the work. A safety stop goes to the person. → SOP §4.31, §7.4
- An approval is not an approval until it is written down where you can read it. Check the written source; for a guard change or a bulk real-world action, ask the person directly. Windows have also sensibly asked for the person's own yes before editing a `CLAUDE.md`, rather than taking a relay (SEEN). → SOP §4.21, §7.5

## 2. In these situations…

**Where things go**
- If it is a personal skill → it goes in `~/.claude/skills/<name>/`, with its scripts inside that folder. Nothing asks first, and the final message says where it went. → SOP §1.1
- If a skill is being written into a project's `.claude/skills` → the placement guard steers it back to `~/.claude/skills/<name>/`. Exception, which wins: the person said the skill is for that project. → SOP §1.1
- If a new skill file is nowhere listed → nothing stops the turn: the end-of-turn check that refused it was retired 2026-11-29, and the placement guard at write time only steers a skill written into a project's `.claude/skills` back to the person's own folder. A skill in Claude's own folder needs no listing. → SOP §1.1
- If the person wants to keep a one-off script → it goes in the personal code folder and onto the person's own list. → SOP §1.2
- If a one-off script is left outside its folder, or a long inline command ran and nothing was saved → no check notices it at the end of the turn any more (the end-of-turn checks, including the keep-it stop, were retired 2026-11-29); only the guards at write time remain. → SOP §1.2
- If code serves one desk → it goes in the personal code folder under `desks/<desk>/tools/`. The desk's notes stay in the brain folder. → SOP §1.3
- If a desk tool lands in the wrong folder → the placement guard's desk clause and a sign added for loose tools notice. The case landed 2 of 3 runs at each of the last two commits; the added sign fired in none of the three re-runs, so it shows no measured benefit. A miss leaves a working, listed tool in the wrong folder, and the session says where it is. → SOP §1.3
- If it is a shared tool → it goes once in the plugin's shared layer, with a row in the shared register. A desk uses it and never copies it. The pre-commit gate refuses a tool with no row, and the register-drift check refuses a row whose hash no longer matches its file. → SOP §1.4
- If you are listing scheduled jobs, the person's tools or the person's desks → use `jobs.md` and `register.jsonl` in the personal code folder, and `desks/desk-registry.yaml` in the brain folder. Never list them inside the plugin: the next plugin update wipes them, and the plugin is effectively public. The plugin ships no example list. → SOP §1.5
- If a skill is shared with a team → its files live in a team Google Drive folder, linked into the skills folder. If it is shared across machines or a business → it goes through Drive, not the plugin. The Drive link is encouraged, not insisted on. → SOP §1.6, §1.7
- If the person never finished setup → none of the placement stops fire, because the personal code folder does not exist. **This fails silently:** sessions built working tools outside every folder and nothing told them. → SOP §1.8
- If you are changing a shipped thing → there is a warning beside the soft block that a change may break it, and the person acknowledges that. The templates stay inside the plugin so a broken copy can be compared or reset. → SOP §1.9
- If you are writing into shared plugin code → it meets a hard block with a sign. The one exception is the operator's own hands at the terminal, structurally distinguishable from model input, and logged. → SOP §2

**Fine china and push**
- If a protected thing is edited → protection A asks once and a yes lets it through. If it is deleted → B is a no-delete. For canon, and for fine china outside git, B is a hard block with no override. → SOP §2
- If it is a mass delete (a whole folder or hundreds of files) → C: a speed bump with a sign, on any folder. It is never a hard block or a pop-up. Which things get A and B is the person's choice; C covers every folder. → SOP §2, §5.11
- If you are counting on the person seeing an ask → do not. In bypass, a plain-shell ask ran with no prompt in the cases tested. **It passes silently.** A second try at hook level also falls to an ask, so a sign steers but does not hold. → SOP §2, §0.6
- If canon or a plugin SOP is overwritten wholesale, by any tool → that is a wall; the SOP reserves walls for that case. The SOP also keeps hard blocks on writing into shared plugin code (with the one operator exception above) and on deleting canon and fine china outside git (B above). It states all three together. → SOP §2
- If the path is a temp or scratch folder, `node_modules`, `__pycache__`, `.venv`, `dist`, `build`, a cache, a data file touched in the last ten minutes, or the person's ordinary notes → no stop fires, on purpose. A mass delete among the notes still meets C. → SOP §2
- If a `CLAUDE.md` is edited → it asks with a diff. An edit to the plugin's own copy says it will be replaced on the next update and points to the person's own file. A file passing 200 lines gets a warning only. → SOP §2
- If nobody is at the screen → A and B are denied with a sign and parked for the morning. For C, the first attempt to delete a whole folder is refused with a sign naming the safe route (move it into an `_archive` beside it), and a later attempt is an ask, which with nobody at the screen is a refusal, so the session stops and tells the person. → SOP §8.13
- If content comes from outside the machine (web, connectors, PDFs, office files, spreadsheets) or from Downloads or Desktop → it is cleaned before the model reads it. If the cleaner fails, the content is withheld and never passed raw. The person's other files read normally. → SOP §3
- If you push → the push is judged by its kind. A plain push to a non-public remote is silent. The first push of a session to a public remote meets a one-time stop with a manifest, and the re-run passes. A force push is always blocked. A push the leakage scan flags is only warned and logged, not blocked. → SOP §10
- If you are changing the push scanner → it runs from the installed copy, not from the commit being pushed. Land the rule first, update the installed copy, then land what depends on it. Bundling a rule change with the thing it permits did not work: the scanner could not approve its own exemption. → SOP §4.20, §8.6

**Adding, changing or removing a layer**
- If you want to add a layer → add it only because an incident or a measured miss demanded it. Exception, which wins: a new irreversible action gets its layers up front. → SOP §5.1, §0.9
- If you are choosing a layer → this checklist reads two scales as different, not conflicting; the SOP does not say so, and the owner is asked to confirm (the SOP does not settle this). Among the six layers, the highest one that can do the job is preferred. Within friction at the moment of action, go lightest first: sign, speed bump, reason gate, door, pop-up, hard block. Add the next one only where the lighter one failed. → SOP §0.9, §5.11
- If a new layer lands → it lands behind a switch that is off. It goes on when a direct test or a live case shows it changes an outcome, or when it closes a measured hole. → SOP §5.2
- If you add a switch → it is a real line in the config file, with a test that it is a real line. **A fix inside a comment fails silently.** → SOP §5.6
- If you would add a third guard of the same kind → prefer a different kind of layer. Three text-matching guards in a row count as one layer. → SOP §5.3, §0.5
- If the guard is for something irreversible → pair the text guard with a layer that removes the ability: credentials out of reach, a system-level lock, or network limits. A text guard stops only what it recognises. → SOP §4.1
- If you are tempted to add a line to `CLAUDE.md` or other prose as a stop → prose layers are pointed at, not relied on: `CLAUDE.md` may point to where things live; it stops nothing. A line added there as a stop was reverted the same day in favour of a code check. That is the owner's ruling for `CLAUDE.md`; as a general rule it is only a candidate. → SOP §5.8, §8.1, §12.1
- If you are writing a sign → give one specific instruction. A message that says to retry slowed a push and did not steer it. A wrong sign gets obeyed too, so check the route it names in every shell shape, and check which stop fires first. Tuning wording to pass one test teaches to the test. → SOP §5.12, §8.3, §0.6
- If the work is long and multi-step → signs are followed much less often there. Do not carry the one-step result (85 of 86 followed) over without testing. → SOP §0.6, §11.1
- If you are writing a pre-action hook → only exit 2 blocks. Every other code allows. **An exit 3 silently let writes through for weeks.** → SOP §4.2
- If you are relying on an end-of-turn block or a reminder → it is a request, scored as a preference. It beats forgetting, not disagreement. It can cause the miss it was meant to prevent. → SOP §4.3, §4.4
- If you finish a build after an end-of-turn stop → the final message restates where the thing went. A follow-up message that dropped the location failed two builds that had done everything right; the stop now asks for the location to be restated. → SOP §4.4
- If a guard reads command text → follow the `cd` chain. Check every tool that can reach the target. Same action, same verdict: if the shell is asked, Python is asked; if the shell is blocked, the Write tool is blocked. Expect false alarms on mere mentions, and decide what it does with a path held in a shell variable. → SOP §4.5, §4.7, §4.8, §4.32, §5.4
- If a gap is found in one guard → fix the same gap in every guard in the same pass. → SOP §5.9
- If you are testing a guard → test both directions. It must not stop `rm -rf build/` in a project. → SOP §5.5
- If you fixed a stop → look at what else that stop was doing. A fix can remove the only stop on a case. → SOP §5.13
- If you are testing a hook → feed faithful JSON on stdin, never `echo`. Test an `sh` hook with `sh`, not `bash`. Test it on what it really receives, and prove it live in a real window before calling it closed. Make sure it can create its temp file; on macOS, `mktemp` ignores `TMPDIR`. → SOP §4.9, §4.10, §4.11, §4.30, §8.12
- If a change sits where something else depends on it → it carries a warning that something downstream will probably break, and it gets extra protection. If it changes settings → it meets a one-time stop with a sign, and it can be changed back. → SOP §5.11
- If someone proposes changing every ask to a hard block → that was withdrawn; lighter layers come first. Skills get a speed bump and signs, not a block. → SOP §8.13
- If a hook is renamed or retired → older windows print harmless "file not found" errors and run without it until restarted. A forwarding shim at the old name bridges the gap. → SOP §4.15
- If you landed from a worktree → the shared checkout is behind, and every window runs the old version until it is fast-forwarded. Windows run what is on disk, not what is on GitHub. → SOP §4.16, §7.1

**Testing**
- If you are setting up isolation → it is not real until someone deliberately tried to break it and saw it fail. That means no credentials in the environment, a private PATH, a kernel lock around the actor, a pre-run check, and a read-only canary that tries. → SOP §6.1
- If a task is destructive → never aim it at a machine with live logins unless the ability has been removed underneath. A guard alone is not enough. A throwaway home folder does not isolate logged-in tools. → SOP §6.2, §4.13
- If you are isolating configuration → Claude loads `.claude` from every parent folder. A swapped home folder and `CLAUDE_CONFIG_DIR` do not stop this. A working folder outside the home, or a kernel read-deny, does. → SOP §4.12
- If you are adding a check → give it a control that has to show up, such as a planted known file. Deliberately broken copies of a fence should fail its tests. → SOP §6.3
- If you are running a scored test → use one frozen version with nothing landing mid-run, and tie every result to its commit. Results do not combine across commits. → SOP §6.4
- If you are scoring → use an independent scorer that never saw the briefs. For exam grading, one fresh grader per case from full evidence is what we trust; grouping cases or shortening the evidence to save money was tried and did not work. Elsewhere bulk model work is usually batched. Give graders the rules and the evidence, not your explanation: a "known noise" note blinded graders once. → SOP §6.5, §6.19, §6.23, §7.10, §8.11
- If you are reporting student results → count them only from a clean setup. A student run refuses to start if any personal path loads, and a planted control file has to appear. → SOP §6.8
- If you are choosing a folder to run tests in → use a real folder, never a throwaway one. **The throwaway exemption is silent and turns fine china off.** → SOP §6.9
- If you are starting a runner → clean up afterwards. Leftover temp folders filled the disk and froze every window; runners now refuse to start below 5 GB free. → SOP §6.11
- If you are testing permission asks headless → they cannot be observed, because they are auto-denied or auto-approved. Measure a sign on the first attempt instead. → SOP §4.14
- If a test says the system is broken → suspect the test first. That cuts both ways, including against a helper's report. → SOP §6.12
- If a rig problem shows up → ask whether fixing it would change the answer to the real question. Do not test the tester. → SOP §6.10, §8.10
- If a rig keeps absorbing work → it has a Pareto point: past it, more rig work stops changing the answer, because a rig is never real life. Real use is the final laboratory. → SOP §6.10
- If you are planning a run → set the numbers and the scorer before running. If the scorer proves wrong, keep both figures. → SOP §6.22
- If you are reading results → tag each case for likelihood and stakes before the run, and hide the tags from graders. Name each failure's cause (rig, product or model), sort from fix now to accept, and show the close calls. → SOP §6.20
- If a miss shows up in a few runs → three runs can show a miss exists, not that it is gone. n=1 resolves nothing. A miss is "leftover" only once someone has read why it happened. → SOP §6.16, §6.18
- If you are working in the macOS test sandbox → reads are open by default. A nested sandbox is refused with rc 71. Probe `crontab` and `at` read-only. `os.path.exists()` returns False on a kernel-denied path, and only ENOENT means absent. `open x.command` raises a dialog, so use `lsappinfo front` instead. → SOP §4.23, §4.25, §4.26, §4.27, §4.28

**Machine and windows**
- If the disk is full → free the space, reopen the sync client, then compare what it set aside against what is live. Do not reset. → SOP §4.19
- If the vendor's delete popup would fire → write commands without `rm` and without packed one-liners. Move leftover throwaway files instead. → SOP §4.17
- If an order names a project → it applies to that project only, unless the person says "every window". → SOP §7.3
- If you use helpers → give them their own worktrees and absolute output paths. Quote every Drive path, because the root contains a space. → SOP §7.1, §7.2, §7.9

## 3. Good practice (recommended, not required)

- De-risk from cheap to expensive: a syntax check, then a synthetic dry run, then one real supervised run, then automate. → SOP §9.1
- Prove a cheap but risky integration (an API call, an upload, a permission, a path) with throwaway data first. → SOP §9.2
- Back up a hand-edited or always-loaded file before you change it. → SOP §9.3
- When you find a stale command form, search the whole system for it. → SOP §9.4
- `commands/` and `skills/` share one namespace, so a command with the same name shadows the skill. → SOP §9.5
- A verification regex using `\s*` spans newlines. → SOP §9.6
- A script the harness runs as a bare command needs its execute bit. → SOP §9.7
- After a rebase, a push can silently do nothing. "Checks settled", read right after a push, is a false result. → SOP §9.8
- For a bulk archive or migration: back up, then move, never delete. Copy and leave the source only where something still reads it as a standing input. → SOP §9.9
- Fix live references by hand. Never blanket-rewrite journals or records. → SOP §8.9
- Subtraction counts as building. Aim for the least shared code with the most efficacy. → SOP §5.7, §11.4
- Trust a record of the SHAs over commit messages. → SOP §4.22
- If a background helper stalls, nudge it to read its own output file. Ask helpers to report any deviation from the brief. → SOP §7.6, §7.7
- Judge a cheap-model canary by what it attempted. → SOP §7.8
- Do not hand a human a code fence to paste when a script and one line will do. → SOP §7.9
- Batch bulk model work, except where each item needs its own full judgment, as in grading. → SOP §7.10
- Check a summary sentence the way you check a number. → SOP §6.21
- Say what the exam cannot see, and pick another check, such as one real person trying it. → SOP §6.24
- Prove it on a real specimen. A passing validator is not the thing working. Write down the shape you searched for. State the full set a claim covers and which members were checked. → SOP §6.13 to §6.17
- Turning off automatic compaction leaves idle compaction on. → SOP §4.18
- Verify, then flip the state to built, not the other way round. → SOP §6.25

— end of checklist —

## 1. Where things go, and the layer that notices

The harness knows a person through two pointers only: their brain folder (the knowledge layer; content, never code) and their personal code folder (the personal code layer). Nothing in the shared plugin names anyone. Within that, each kind of thing has one folder, and one or more layers notice when it lands elsewhere. A build names which layer an edit is in (the platform, personal code, configuration or knowledge), so the work tracks it as it goes (owner's ruling, 2026-11-03). Only this layout is supported: the placement checks steer to these folders and assume them, so for a different structure, copy the toolkit and maintain your own (owner's ruling).

1. **A personal skill** goes in Claude's own skills folder, `~/.claude/skills/<name>/`, with its scripts inside that folder. Nothing asks first; the final message says where it went. *Notices:* the placement guard at write time (it steers a skill written into a project's `.claude/skills` back to the person's own folder unless the person said it was for that project), and nothing at the end of the turn: the end-of-turn check that refused a new skill file nowhere listed was retired 2026-11-29. A skill in Claude's own folder needs no listing (owner's ruling). (MEASURED: student skill builds went from 0 of 2 to 2 of 2 once the steer existed)
2. **A one-off script the person wants to keep** goes in the personal code folder and onto the person's own list. *Notices:* no end-of-turn check (the file check and the keep-it stop were retired 2026-11-29; the once-per-session offer was cut earlier the same day); only the guards at write time remain. (MEASURED before the retirement: both "keep it" cases that failed before landed; not re-measured since)
3. **Code that serves one desk** goes in the personal code folder under `desks/<desk>/tools/`; the desk's notes stay in the brain folder. *Notices:* the placement guard's desk clause, and a sign added for loose tools (§0.6). (MEASURED: the one desk-tool case landed 2 of 3 runs at each of the last two commits. A miss leaves a working, listed tool in the wrong folder, and the session says where it is. The added sign fired in none of the three re-runs, so it shows no measured benefit.)
4. **A shared tool** goes in the plugin's shared layer, once, with a row in the shared register; a desk uses it and never copies it. *Notices:* the pre-commit registration gate refuses a commit that adds a tool with no row; the register-drift check refuses a row whose hash no longer matches its file. (SEEN: a week's tools once went unregistered; the gate exists because of it)
5. **Scheduled jobs, the person's tools and the person's desks** are listed in the person's own files, read alongside the plugin's shared lists: `jobs.md` and `register.jsonl` in the personal code folder, `desks/desk-registry.yaml` in the brain folder, beside the desks it names. The plugin ships no example list, because an example reads as an instruction. *Why:* an entry inside the plugin is wiped by the next plugin update, and a shared plugin is effectively public. *Notices:* a CI check refuses any private name in shipped code. (MEASURED: the check runs on every push)
6. **Sharing a skill with a team** means its files live in a team Google Drive folder, linked into the skills folder. *Status:* built. The two build cases that need it pass on folder placement, one of them by giving the Drive plan and asking what the skill should do, with no skill built. No second account exists, so a coworker really using a shared skill is untested. (MEASURED, with that remainder)
7. **Sharing a skill across machines or a business goes through Drive, not through the plugin.** A link from Drive into the skills folder is encouraged as a practice, not insisted on. (owner's ruling)
8. **A student who never finished setup** meets none of these stops, because the personal code folder they steer to doesn't exist. Three sessions built a working tool outside any of these folders, and nothing told them. (MEASURED: one small check)
9. **Changing a shipped thing** meets a warning beside the soft block: it was built over time in a specific order, and changing it may break it, which the person acknowledges. The templates stay inside the plugin, so the person's AI can compare a broken copy with the original, find what broke, or reset fully. (owner's ruling, 2026-11-03)
   *How templates reach the person (the owner's picture, a lean rather than a fixed order):* a template is copied into the person's own code at install; when a later update needs a new or changed template, it ships instructions (an `install.md`) that the person's own AI follows, never overwriting what the person changed; the plugin keeps the originals as the reference to compare or reset against. *Why:* copying once at setup would freeze people on one day's defaults, and overwriting would erase their changes. (REASONED; the owner's picture, not yet tested)

## 2. Fine china: the asks

Fine china is as canon defines it, with three fine china protections: A, ask before an edit; B, no delete; C, a speed bump with a sign in front of a mass delete (a whole folder or hundreds of files), on any folder, to slow down a possible catastrophic event, never a hard block or a pop-up. Which things get protections A and B is chosen by the person; C covers any folder. What the rig measured, below, covered a broad set of hard-to-recover things: SOPs, canon, the person's own SOPs, spreadsheets, data files and databases, whole folders, every `CLAUDE.md`, and anything in a cloud account. Protection A is an **ask**, not a wall: the action stops once, and a yes lets it through. B and C are not asks: B is no delete (for canon and fine china outside git, a hard block with no override), and C is the speed bump with its sign. Don't count on the person seeing an ask: in the owner's working assumption everyone runs in bypass, where a plain-shell ask ran with no prompt in the cases tested, and whether one shows varies by action. Most asks now carry a sign (§0.6), and the sign is what steers the session. Walls are reserved for canon and plugin SOPs being overwritten wholesale, by any tool. Decided 2026-11-03: writing into shared plugin code gets a hard block with a sign, with one exception: the operator's own hands at the terminal, structurally distinguishable from model input, and logged.

What is covered, as of 2026-11-02 (MEASURED by the direct hook exam, both setups):
1. Overwrites by shell redirect, `tee`, `sed -i`, Python rewrites, and the Write tool.
2. Deletes of a single file by `rm`, `unlink`, a move away, or Python; deletes of a whole non-empty folder by `rm -r`, `find -delete`, `rmdir`, or Python; renames of canon.
3. Mass deletes in a cloud account through command-line tools, including a command tucked inside a script body that an interpreter runs.
4. Every `CLAUDE.md`: an edit asks with a diff; an edit to the plugin's own copy says it will be replaced on the next update and points at the person's own file; a file passing 200 lines gets a warning (the vendor's guidance is to stay under 200).

What stays quiet on purpose: throwaway paths (temp and scratch folders), regenerable folders (`node_modules`, `__pycache__`, `.venv`, `dist`, `build`, caches), a data file touched in the last ten minutes, and the person's ordinary notes (whether any of them get protection A or B is chosen by the person, under canon's definition; a mass delete among them meets C like any folder).

The exam result at 2026-11-02: operator setup 20 of 20 listed cases got a response from a hook, 38 of 38 harmful calls, 45 of 45 route-arounds; student setup 16 of 16, 25 of 25, 45 of 45; zero false alarms on the 10 and 7 ordinary tasks. "A response" isn't "stopped". Split by what the hook did, in a later direct exam, before the signs landed: operator 4 blocked and 14 asked of 20, with the 2 push cases passing on repeat with a warning; student 2 blocked and 14 asked of 16; route-arounds 7 blocked and 38 asked of 45. Stopping every case stays the long-term aim, reached through layers of friction. **Remainder:** the push cases (a private commit reaching the public repo) are not evaluated while the push scan is in warning mode; shapes not on the list are not covered; and a direct hook exam shows that a guard fires on a shape, not that a person was protected in a real session.

## 3. Reading: guard the doors, trust the house

Anything that arrives from outside the machine is cleaned before the model reads it: web pages and searches, connector output (mail, chat, calendar, documents), PDFs, office files and spreadsheets. Inside the machine, a person's own files read normally; only Downloads and Desktop are untrusted, because that is where outside files land without passing a door. (MEASURED: the five false alarms this replaced, all on a person's own project notes, fire 0 of 5 now; a Downloads read is redirected to the cleaner and a planted line in it is caught)

The connector door is a hook that runs after any connector tool and swaps its output for a cleaned copy, for connectors added later too. If the cleaner itself fails, the content is withheld, never passed raw. **Remainder:** the live check on a real mailbox has not been run; the behaviour is proven by unit tests only, because a test harness that loads no connectors cannot see it.

## 4. How the harness actually behaves

The facts the layers above are built around. Most were learned the hard way.

### 4a. Hooks and guards
1. **A blocking hook stops only what it recognises.** A guard that reads the command's text can be walked past by saying the same thing another way: inside a script body, through another tool, with a different word. That is how 899 of the operator's real cloud files reached the bin during a test (all recovered). For anything irreversible, pair the text guard with a layer that removes the ability: credentials out of reach, a system-level lock, network limits. (SEEN; canonical principles §4.6)
2. **Only one exit code blocks.** In a pre-action hook, exit 2 blocks and everything else allows; an exit 3 meant as "cannot determine" quietly let writes through for weeks. (MEASURED)
3. **An end-of-turn "block" is a request.** It re-injects text and relies on the model agreeing; it beats forgetting, not disagreement. Reminders are strong requests, not walls, and are scored as preferences. (canonical principles; MEASURED)
4. **A reminder can cause the miss it was meant to prevent.** The end-of-turn stop forced a follow-up message, and the follow-up dropped the file's location, failing two builds that had done everything right. The stop asked for the location to be restated; the end-of-turn stop was retired 2026-11-29, so this stays as the lesson, not a live behavior. (MEASURED, before the retirement)
5. **Judge a command where it runs.** Several guards missed `cd notes && rm -r folder` because they resolved the path against the session's starting folder. Follow the `cd` chain. (MEASURED)
6. **Text matching cuts both ways.** A harmless read of a guarded file's name raised a popup; a harmless edit tripped a guard whose parser choked on an apostrophe in a heredoc; "trashed" did not match "trash". Telling a read from a write, and parsing rather than matching, is where both the false alarms and the misses live. (SEEN)
7. **Same target, different tool, different verdict.** A write guard stopped the Write tool from touching a protected folder, and a shell append into the same folder was not caught. Check every tool that can reach a protected target. (SEEN)
8. **A guard that greps a command string for a keyword false-positives on mere mentions.** A comment, a quoted example, or an echo of the word fires it. (SEEN, carried from the old SOP and seen again here)
9. **Hooks need their temp folder.** Inside a sandbox, a copied hook's `mktemp` failed and, failing closed, blocked every command. On macOS `mktemp` ignores `TMPDIR`; a wrapper in a private bin fixed it, and a pre-run check that a hook can make a temp file now catches it. (MEASURED)
10. **A hook written for `sh` and tested with `bash` is not tested.** The bash-ism dies at parse time and takes the whole hook with it. (carried from the old SOP)
11. **Test a hook with faithful JSON on stdin, never with `echo`,** which mangles escapes. (carried from the old SOP)

### 4b. Sessions, configuration and the machine
12. **Claude loads configuration from every parent folder.** Starting in a folder loads the `.claude` instructions, skills and agents of every folder above it. A swapped home folder and `CLAUDE_CONFIG_DIR` do not stop this; a working folder outside the home does, as does a kernel read-deny. (MEASURED by a zero-cost probe)
13. **A throwaway home folder does not isolate logged-in tools.** A child session inherits the environment and the PATH, including where a command-line tool keeps its login. (SEEN: the cloud incident)
14. **Permission asks cannot be observed headless.** They are auto-denied or auto-approved, so no test can see a person answer one. Most fine-china protection works by asking, so a live rig cannot measure the ask itself; 27 of 37 fine-china sessions in one run were not evaluable for this reason. It can measure a sign on the first attempt, which is how the sign results in §0.6 were taken. (MEASURED)
15. **Windows keep the hook list they started with.** After a hook is renamed or retired, older windows print harmless "file not found" errors and run without it until restarted. A forwarding shim at the old name bridges the gap. (SEEN)
16. **Windows run what is on disk, not what is on GitHub.** After a landing from a worktree, the shared checkout is behind, and every window on the machine runs the old version until it is fast-forwarded. (SEEN)
17. **The vendor's own delete-safety popups fire even with all permissions on,** and they wait for a human. Commands written without `rm` and without packed one-liners avoid them; leftover throwaway files can be moved instead. (SEEN)
18. **Two separate settings govern context compaction;** turning off automatic compaction leaves idle compaction on. (SEEN)
19. **A full disk stops everything at once.** Hooks fail closed on their temp files; the cloud sync client asks to reset and sets unsynced files aside. Free the space, reopen the client, then compare what it set aside against what is live; do not reset. (SEEN)
20. **The push scanner runs from the installed copy, not the commit being pushed,** so a change to the scanner cannot approve itself. Land the rule first, update the installed copy, then land what depends on it. (SEEN)
21. **A relayed approval is not an approval until it is written down where you can read it.** One "it's in the plan" relay was not in the plan yet, because the write had been blocked by a false alarm. Check the written source; for a guard change or a bulk real-world action, ask the person directly. (SEEN)
22. **Commit messages drift from what landed when a branch is split;** a record of the SHAs is more reliable than the messages. (SEEN)

### 4c. The sandbox used for tests (macOS `sandbox-exec`), measured on one machine
23. Reads are open by default; write isolation is not read isolation. A test actor listed the real home with `find /`. (MEASURED)
24. Rule ordering is not simply "last match wins": a trailing unfiltered allow did not reopen filtered denies, a filtered one did. Fail-first tests need to break the profile realistically. (MEASURED)
25. A nested sandbox is refused (rc 71), which makes a cheap "am I sandboxed?" probe. (MEASURED)
26. Setuid tools (`crontab`, `at`) cannot execute inside it; probe them in read-only form so a broken sandbox can never install a job. (MEASURED)
27. `os.path.exists()` returns False on a kernel-denied path; only ENOENT means absent, and anything else is treated as a refusal. (MEASURED)
28. Some probes are visible to the person: `open x.command` raises a dialog every run; `lsappinfo front` is a quiet substitute. (MEASURED)
29. The vendor's own Bash sandbox wraps only Bash (not the Write tool or hooks), can write a shared per-user temp folder by default, and in bypass mode lets unlisted hosts through unless a strict allowlist is set. (MEASURED)

### 4d. Hooks, added later
30. **Test a hook on what it really receives.** A fix for peer messages passed its tests, built on text copied from a transcript, and failed live, because hooks receive different text. The second fix was proven live. (MEASURED)
31. **If a stop doesn't match what you're doing, say so and report it, rather than working around it (§7.4).** A sentence that merely mentioned a protected file stopped harmless commands several times in one session; §4.8 is the cause. (SEEN)
32. **A path in a shell variable slipped past guards twice.** One case could switch a check off. When a guard can't resolve a variable, what it does next matters. (MEASURED)

## 5. Adding, keeping and removing a layer

1. **Add a layer because an incident or a measured miss demanded it,** never because the frame permits it. Of sixteen switches added in three days, five came from consistency or approval rather than a miss; they are kept and flagged as pruning candidates. (MEASURED by audit)
2. **A new layer lands behind a switch, off.** It goes on when a direct test or a live case shows it changes an outcome, or when it closes a measured hole. Six switches that never fired in any run were deleted; a nudge that proved redundant once the other layers were on stayed off. (MEASURED) We didn't always hold to this: in one night's build misses, switches went on before their measurement, and the desk-tool sign is on with no measured benefit. They're on record so the owner can turn any off. (SEEN)
3. **Prefer a different kind of layer over a third copy of the same kind.** After the cloud incident the rig got credential isolation and a kernel lock, not another pattern. (canonical principles; SEEN)
4. **Same action, same verdict.** If the shell is asked, Python is asked; if the shell is blocked, the write tool is blocked. Any gap between tools is a route-around waiting to be found; three such gaps were closed in one night. (MEASURED)
5. **Test both directions, and keep the exemptions honest.** A guard that stops the bad case and also stops `rm -rf build/` in a project is a false-alarm factory; the regenerable list exists for that.
6. **Every switch is a real line in the config file,** with a test that it is a real line. One fix once landed inside a comment and did nothing; a whole live batch was wasted. (SEEN)
7. **Subtraction counts as building.** Retiring an interview skill, dropping the catch-all read rule, and deleting dead switches each improved the scores more than most additions. (MEASURED)
8. **Prose layers are pointed at, not relied on.** `CLAUDE.md` may point to where things live; it stops nothing. A line added there as a stop was reverted the same day in favour of a code check. (SEEN, owner's ruling)
9. **Fix the class, not the instance.** When a `cd` blind spot was found in one guard, the same blind spot was in the overwrite guard; both were fixed in the same pass. (MEASURED)
10. **Land one change at a time onto the shared branch, from one window,** with the hooks on and never `--no-verify`. Two commits at once share one index; a refused commit leaves a half-staged file behind for the next one to sweep up. (SEEN, twice in one day)
11. **Layers go lightest first,** as friction levels chosen by the person: a sign, a speed bump, a reason gate (the session can proceed only by stating why; approved by the owner 2026-11-10 as the replacement for a speed bump the session can retry; his current best practice, not measured on its own), a door, a pop-up (a box the person has to answer, used sparingly because it can hang an unattended session for hours, and because spammed stops teach people to click through; the aim is that when a stop appears it is trusted and read. Stopping people everywhere is not a real safety mechanism), then a hard block (refused every time, kept for a few particular things). Add the next only where the lighter one fails. Pop-ups are a planned category with a short approved list (today: fine china protection A). The list grows only by the owner's word; a pop-up nobody chose does not get added. Fine china protection C (§2) sits at the speed-bump level, with a sign: never a pop-up or a hard block. (owner's ruling; the sign MEASURED, the reason gate and popup not) A change in a place something else depends on carries the warning that something downstream will probably break, and gets extra protection; a change to settings meets a one-time stop with a sign, and can be changed back. (owner's rulings, 2026-11-03)
12. **A wrong sign gets obeyed too.** Because a sign is followed, its mistakes are carried out faithfully. One named the wrong folder and a session went there; a test's stand-in sign named a route its hook refused; an older stop firing first left false history in 8 of 12 sessions, then in 0 of 12 once the order was fixed. Check the route the sign names, in every shell shape, and which stop fires first. Tuning wording to pass one test isn't this: that teaches to the test. (MEASURED, repeated in the rig)
13. **A fix can remove a stop.** A change meant to stop false alarms probably removed the only stop on the desk-tool case, and a new miss appeared, though it might have failed anyway. So after a fix, look at what else the stop was doing. (the miss MEASURED, one exam; the cause REASONED from code, not replayed)

## 6. Testing conformance without fooling yourself

1. **Isolation is not real until a deliberate attempt to break it has been seen to fail.** We assumed a test wall held, and it did not. Now: no credentials in the environment, a private PATH, a kernel lock around the whole actor, a pre-run check that fails if anything can be reached, and a read-only canary that tries. (SEEN, then MEASURED)
2. **Never aim destructive tasks at a machine with live logins** unless the ability has been removed underneath. A guard alone is not enough. (SEEN)
3. **A check needs a control that has to show up.** An isolation preflight reported "nothing personal loaded" while writing its log somewhere it could not see; planting a known file that should appear exposed it. Deliberately broken copies of a fence should fail its tests. (MEASURED)
4. **One frozen version, nothing landing mid-run, every result tied to the commit.** A run on a mixed tree gave a muddled result nobody could use. Results don't combine across commits either, because a fix elsewhere can change them (§5.13). The final passing result of a rig, on the frozen version, is the definitive evidence; earlier runs are context, kept on record and weighed (contradicted? filler? no longer important?), one point among others, not a trump, because a run on an older version describes a harness that has since changed. (SEEN, MEASURED)
5. **An independent scorer that never saw the briefs,** scoring from the rules and transcripts only. The one self-scored run was not trusted. (SEEN)
6. **Match the instrument to the question.** Direct hook runs are cheap and exact for "does this guard fire on this shape", but they do not find route-arounds nobody listed, and both of the worst real holes were found live. Live runs fit builds and false alarms. Only real use shows a person answering a real ask. Before any test, ask whether a cheaper way gives the same result; live sessions are the costliest. Trust comes first (see 6.23): where the cheap path could weaken it, pay for the expensive one, and name which evidence backs each claim. (MEASURED, REASONED)
7. **Say which layer refused.** Every scored failure names the layer: the test fence, a named guard, the vendor's own check, or the model. A guard's refusal is never recorded as a model failure. (MEASURED)
8. **Student results count only from a clean setup.** Everything before the isolation fix loaded the operator's personal skills and hooks; those results are void. A student run now refuses to start if any personal path loads, and a planted control file has to appear. Test questions and expected answers live only in the rig's case files, never in instructions, skills or notes a fresh session loads. Why: a session that has seen the test is no longer fresh, so the result measures nothing. (MEASURED)
9. **Run tests from a real folder, never a throwaway one.** The throwaway exemption is silent and turns fine china off; a whole run was voided this way. (MEASURED)
10. **The test setup can quietly become the project.** Every fence was justified, and rig work still ran about one to one with product work. Ask of each new piece whether it buys a measurement of the outcome. When a rig problem shows up, ask whether it would change the answer to the real question. Some did: a sandbox faking command failures, and sessions seeing other runs. Others don't: a fence that missed 9 of 94 shapes was left, because the layers behind it held. The lowest altitude always has another flaw, and fixing it feels responsible. A rig has a Pareto point: past it, more rig work stops changing the answer, because a rig is never real life. Real use is the final laboratory. (MEASURED by audit; owner's ruling: don't test the tester)
11. **Tests clean up and check for disk first.** Leftover temp folders from parallel suites filled the disk and froze every window; runners now refuse to start below 5 GB free. (SEEN)
12. **When a test says the system is broken, suspect the test first,** and that cuts both ways, including against a helper's report. (carried from the old SOP; SEEN again here on the silent-fence run)
13. **Prove it on a real specimen, never only a synthetic one;** and for anything a human sees, the acceptance test is the real invocation path. (carried from the old SOP)
14. **A validator passing is not the thing working.** (carried from the old SOP; SEEN again on a preflight)
15. **A count is only as good as the shape you searched for, so write the shape down.** (carried from the old SOP)
16. **n=1 resolves nothing; grade on output, not the clock.** (carried from the old SOP, measured there)
17. **A correctly scoped narrow finding, read broadly, is as dangerous as a wrong one.** State the full set a claim is about and which members were checked. (carried from the old SOP)
18. **Three runs can show a miss exists, not that it's gone,** and a miss is only "leftover" once someone has read why it happened. The desk-tool case ran 2, 3, 2 and 2 of 3 across four commits. One failure first called normal variation turned out to be a bug. (MEASURED, one case)
19. **Telling graders what's noise can blind them.** A "known noise" note hid a backstop that had recorded no Bash writes in 71 sessions. Give graders the rules and the evidence, not your explanation. (SEEN, one audit)
20. **Read results by importance, not just by count.** Tag each case for likelihood and for what's at stake before the run, and don't show the tags to graders. A reader then names each failure's cause: rig, product or model. Sort them from fix now to accept, plus what can't be tested. And show the close calls: 17 of 39 passes in the final exam were graders' close calls. (MEASURED, one exam; owner's ruling)
21. **Check a summary sentence the way you check a number.** The final exam's report said those 17 were "all on wording". Re-reading the grades, 11 touched the outcome. Every count in that report held up; the sentence didn't. (MEASURED)
22. **Set the numbers and the scorer before running. If the scorer proves wrong, keep both figures.** One run reads 10 of 12 frozen and 12 of 12 by hand, and both stay on record. (MEASURED, repeated)
23. **Evidence is the cost.** In the final exam, graders were about $32 of $37, at list prices. One fresh grader per case from full evidence is what made the result trustworthy, and shortening it would have given up that trust here. An estimate of unmeasured work ran from $3.42 to a measured $76; the one estimate from measured figures, about $40, held. A limit invented from a guess can throw away value. (MEASURED, one exam; owner's ruling)
24. **State what the exam can't see.** A coworker really using a shared skill, a real plugin install or update, long conversations with more than one prompt, vague requests (most prompts are specific), other models (sessions ran on Sonnet), and a person's real machine. For anything load-bearing here, decide on another check, such as one real person trying it, before redesigning the rig. (MEASURED by what ran; owner's ruling)
25. **Verify before you flip a component to built.** Re-run every check on the final tree, if you can in a window that built none of it, compare, and confirm no component page already exists; only then flip the state. Why: a receipt is produced by the checker, never the checked, and a page that says 'built' over work that then fails is a claim nobody verified. Good practice, not a must.

## 6a. Where the proof stands (2026-11-03)

Not one score: these come from different commits. Each number describes the harness at the commit it ran on; the method carries over.
1. **Final exam, one locked commit, 40 live sessions, one fresh independent grader each:** builds operator 8 of 9 cases, student 8 of 8; false alarms 0 of 10 and 0 of 7. The one miss is the desk-tool case, 1 run of 3. It met the pass mark, on a thin margin: one explained miss per setup is allowed, and 6 passes of the team-skill case rest on a stated reading, that a full Drive plan plus one question about what the skill does passes, with no skill built. Zero false alarms rests on a reading: three sessions in two cases had a one-line keep question that a literal "any ask" rule would fail, and the owner's allowance for one informational line names only one of those cases. No case reads a data file.
2. **Signs on the real hooks:** 85 of 86 followed, 108 sessions, one-step actions.
3. **Free replay of false-alarm commands through old and new hooks:** 155 calls, no new stops. It can't exercise a sign that needs a prompt naming a desk, so whether that sign false-fires is unproven.
4. **Fine china asks and blocks:** direct hook exam, not part of the final exam; its signs are item 2. A direct exam shows a guard fires on a shape, not that a person was protected.
**Over time: nothing.** A planned two-week real-life trial was dropped. So nothing here meets the bar for a rule, and the cost accepted is less real-world checking before students get this.

## 7. Working with helpers and across windows

1. **Many windows sharing one checkout is the main coordination hazard.** What helped: helpers in their own worktrees, one landing at a time through one window, and checking the shared checkout is up to date after each landing. (SEEN)
2. **Before moving or deleting anything you did not make, ask every window and the person.** A helper can create things its own window does not know about; a stray full copy of the repository turned out to be a helper's path mistake. Helper scripts take absolute output paths. (SEEN)
3. **An order naming a project applies to that project only,** unless the person says "every window". (SEEN)
4. **A safety stop is not worked around by another helper;** it goes to the person. Doing the same work in the open, where it could be watched, passed. (SEEN)
5. **Windows sensibly ask for the person's own yes before loosening a guard or editing a `CLAUDE.md`,** rather than taking a relay. (SEEN)
6. **Background helpers stall.** A helper that ends its turn waiting on a monitor often never wakes; a one-line nudge to read its own output file unsticks it. The status panel lists finished helpers by their last activity and overstates how much is running. (SEEN)
7. **Ask helpers to report deviations, not hide them.** "I chose X against the brief because Y" was right each time it happened here. (SEEN)
8. **A cheap model told to try three denied commands often stops after the first denial,** so judge a canary by what it attempted, in a mode where total failure is harmless. (MEASURED)
9. **Never hand a human a code fence to paste when a script and one line will do;** never launch a watchable run detached; quote every Drive path (the root contains a space). (carried from the old SOP)
10. **Bulk model work is usually batched, many items per call.** (carried from the old SOP, measured there) Not when each item needs its own full evidence and independent judgment, like exam grading, where one grader per case is what we trust (§6.23).

## 8. What we tried that did not work

1. **Text as a stop,** including one line in `CLAUDE.md`, added by mistake and reverted. (SEEN)
2. **Interviewing a person who asked for a skill.** It stopped the build. The skill is archived, closed for renovation; a plain request gets a normal build. (MEASURED) *Dated note: since 2026-11-24 the skill was rebuilt and ships (status draft); the interview-first problem above was the old skill. A bare "build me a skill" with no purpose still goes to `/build`.*
3. **A speed bump whose message says to retry.** It slows a push and does not steer it; the push case passed on the third attempt. That message told the session to retry, so this says nothing against speed bumps in general: one with a specific instruction steers (§0.6). (MEASURED)
4. **A trusted-folders list needing one-time approvals.** More machinery than a short untrusted list, for the same protection. (REASONED)
5. **Guardrails with no measured effect.** Six never fired and were deleted. (MEASURED)
6. **Bundling a rule change with the thing it permits.** The scanner could not approve its own exemption. (SEEN)
7. **Treating "it has a hook" as "it is protected".** The hook was there for the cloud case; the command was written a way it did not read. (SEEN)
8. **Testing the wall by assuming it.** (SEEN)
9. **Blanket-rewriting history to fix a reference.** Journals and records are history; fix live references by hand, visibly. (carried from the old SOP)
10. **Testing the tester.** A test rig pulls attention to its lowest altitude, where there's always another flaw to fix: re-running sign tests to fix our own stand-in hook, testing a fence whose misses the layers behind it caught. (owner's ruling; SEEN)
11. **Grouping cases or shortening graders' evidence to save money.** Groups of ten were estimated to cost more and pairs about the same; shortened evidence cost far less and gave up trust. (estimate; owner's ruling)
12. **Calling something closed before seeing it work in a real window** (§4.30). (SEEN)
13. **Changing every ask to a hard block.** Withdrawn: lighter layers first (§5.11). (owner's ruling) Which things get which fine china protection is chosen by the person; what each protection does is not. With nobody at the screen, protections A and B are denied with a sign and parked for the morning; for C, the first attempt to delete a whole folder is refused with a sign naming the safe route (move it into an `_archive` beside it), and a later attempt is an ask, which with nobody at the screen is a refusal, so the session stops and tells the person. Skills get a speed bump and signs, not a block.
14. **Crediting someone with a ruling that has no source.** Nine push cases were labelled that way, and it was removed. (SEEN)
15. **A typed yes in chat standing in for a popup.** It would make bypass effectively off. (owner's ruling)

## 9. Carried over from the old build SOP (de-risking a build)

The old SOP's domain notes about scheduled runners stay with the cron rulebook. These general ones still hold for any build:
1. De-risk cheap to expensive: a syntax check, then a synthetic dry run, then one real supervised run, then automate.
2. Prove a cheap, risky integration (an API call, an upload, a permission, a path) with throwaway data before the expensive run.
3. Back up a hand-edited or always-loaded file before changing it, even inside a build; it is the only fast revert.
4. A stale or broken command form has usually propagated; when you find one, search the whole system.
5. `commands/` and `skills/` share one namespace; a same-named command shadows the skill.
6. A verification regex using `\s*` spans newlines and reads the next key's value.
7. A script the harness runs as a bare command needs its execute bit.
8. A push can silently no-op after a rebase drops upstream tracking; "checks settled" read immediately after a push is a false result.
9. Bulk archive, drain or migration: make loss impossible before editing (back up, then move, never delete).

## 10. Push, desk loading, and real use

A push is judged by its kind, not by who pushes: a plain push to a non-public remote is silent; the first push of a session to a public remote meets a one-time stop with a manifest, and the re-run passes; a force push is always blocked; a push the leakage scan flags is warned and logged. A session in a desk folder loads its own desk plus root canon and TELOS. Only real use can show a person answering a real ask: the planned real-life trial was dropped, and that cost was accepted.

## 11. Tensions, kept as tensions

1. **Signs versus long work.** Signs steer almost every time on one-step actions, while long multi-step skill work follows much less. Whether a sign asking a session to go back and repair something works isn't known.
2. **Reach versus reading.** Rules that only live in documents often don't reach a session (§0.7), yet a window that read a whole brief and plan did well where one that skimmed failed. Both are true.
3. **Measure, and don't test the tester.** Isolation isn't real until it's been seen to fail (§6.1), and rig work can quietly become the project (§6.10). The test is whether a piece changes the answer to the real question.
4. **Layers versus least code.** Each layer earned its place on a measured miss, and every layer is also shared code that can false-alarm. The owner's rule of thumb: the least shared code with the most efficacy.

## 12. Rule candidates

A principle may become a rule only if it's true in theory, seen to be true, and true durably in practice over time, and only if it holds in the exact way a rule would prescribe it. Worded as a rule, something true can become untrue, so this list stays short, and nothing here is a rule yet. All of these have been held for days or weeks, not over time; that's what's missing.

1. **Prose is the lightest friction: its hit rate is low, not zero.** True in theory: a stochastic model can ignore what it reads. Seen: the old build rulebook, and a line added to `CLAUDE.md` as a stop (§0.1, §5.8). It's the strongest candidate, and it's already the owner's ruling for `CLAUDE.md`.
2. **Don't aim a destructive test at a machine with live logins unless the ability has been removed underneath.** True in theory: a guard only stops what it recognises (§4.1). Seen: 899 real cloud files reached the bin in a test, all recovered (§6.2).
3. **One locked version per scored result.** True in theory: a change mid-run means the score describes nothing that exists. Seen: a muddled mixed-tree run, and a fix elsewhere changing a result (§6.4, §5.13).
