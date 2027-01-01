# Lifehack in Google's Antigravity CLI

You can run your Lifehack setup inside Antigravity, Google's terminal AI (the command is `agy`), using Gemini
models on a flat monthly Google AI Pro plan. Your brief, your notes, your desks and your skills come with you.
It is a second door into the same system, not a replacement for Claude. Mac only for now.

## What it costs
- Google AI Pro is a flat monthly fee (about $20 in the US when this was written; check Google's current price).
- Flat does not mean unlimited. The plan has an agent quota that heavy work can use up. Check what is left with
  `agy usage`.

## Before you use it: your data
This is a consumer Google plan, so Google's consumer terms decide what happens to what you type and what the AI
reads, not a business agreement. Depending on your settings, Google may use it to improve its products and people
may review it. Read Antigravity's data and privacy settings first, turn off what you do not want, and keep health,
money or client material out until you are satisfied.

## Set it up
1. Install Antigravity CLI from Google's Antigravity site and sign in with the account that has the plan.
2. Make your launchers. Paste this into Terminal. It uses the plugin location your last Claude session recorded:

       python3 "$(cat ~/.config/lifehack/code-root)/system/antigravity/make_launcher.py" --all-desks

3. Double-click a launcher in `Desktop/Antigravity/`. The one with a desk's name opens that desk. Made a new
   desk? Run step 2 again.

Each launch installs the wiring and runs a health check. A green line means it passed. A red banner lists what
failed, and the AI's first reply says so too.

## What works
- The Harness brief, your own `~/.claude/CLAUDE.md`, the desk persona and the per-prompt reminders.
- The plugin's skills and your own from `~/.claude/skills`.
- The plugin's guards, including the list of web addresses a raw call may reach (`system/egress-allowlist.md`).
- Two extra refusals: deleting files and `git push`. They read command text, so treat them as speed bumps.

## What does not
- No helpers: Claude's `Agent`, `SendMessage` and `Workflow` tools do not exist. Skills that hand work to
  helpers run in one window, or not at all. The skill builder is not linked.
- A guard that would ask you "are you sure?" refuses instead.
- A guard that allows something but adds a note: the note is dropped, and the AI never sees it.
- Claude's end-of-turn checks and its cleaning of connector results do not run.
- Keep work on the system itself (hooks, skills, canon) in Claude.

## Good to know
- The wiring lives in `~/.gemini/config/hooks.json`, so it applies to every Antigravity session on this computer.
  Your other entries are left alone. To remove ours:
  `python3 "$(cat ~/.config/lifehack/code-root)/system/antigravity/install.py" --uninstall`
- Antigravity asks before it acts. To turn the prompts off (the guards above still apply), start a launcher from
  Terminal with `LIFEHACK_AGY_SKIP_PERMISSIONS=1` in front.
- `DEAD WINDOW` means Antigravity has exited and the window is safe to close.
