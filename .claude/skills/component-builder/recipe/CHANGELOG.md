# Recipe changelog

One line per value: the value | the spec line it comes from | the matching loop-recipe parameter, or "no match".

"helpers + change_model" is the optimization loop's parameter that changes the model of all helpers at once. The loop has no parameter for one role's tier.

## v0

- agent types of judging readers = Explore, never a Haiku-pinned type | Haiku is not used for judgment, and the worker agent is Haiku-pinned and for retrieval only; Explore is built in and has no Edit or Write tool | no match
- haiku_pinned_types = worker, ingest-reader, ingest-tagger | the model line of each shipped agent file | no match
- roles.reuse-searcher.tier = medium | SK1 1.2, 2.1 (prompt table) | helpers + change_model (all helpers at once)
- roles.reuse-searcher.agent_type = lifehack-brain:worker | SK1 1.2, 2.1: pure retrieval, read-only | no match
- roles.claims-reader.tier = medium | SK1 1.5, 2.4, 3.3, 4.4, 5.2 (prompt table) | helpers + change_model (all helpers at once)
- roles.claims-reader.agent_type = Explore | SK1 1.5: a judging reader, read-only | no match
- roles.cold-reader.tier = medium | SK1 1.5, 2.4, 3.3, 4.4, 5.2 (prompt table) | helpers + change_model (all helpers at once)
- roles.cold-reader.agent_type = Explore | SK1 1.5: a judging reader, read-only | no match
- roles.recheck.tier = medium | SK1 7.3, SK2 2.3 and 7.3 (prompt tables) | helpers + change_model (all helpers at once)
- roles.recheck.agent_type = Explore | SK1 7.2, 7.3: a judging reader, read-only | no match
- roles.joints-meaning.tier = medium | SK2 1.5, 5.2, 8.1; passed at SK1 3.1, 5.1, 7.2 | helpers + change_model (all helpers at once)
- roles.joints-meaning.agent_type = Explore | SK1 3.1, 5.1, 7.2: a judging reader, read-only | no match
- roles.side-by-side.tier = medium | SK2 5.1; passed at SK1 3.1, 5.1 | helpers + change_model (all helpers at once)
- roles.side-by-side.agent_type = Explore | SK1 3.1, 5.1: a judging reader, read-only | no match
- roles.decisions-check.tier = medium | SK2 5.3, 8.1; passed at SK1 3.1, 5.1 | helpers + change_model (all helpers at once)
- roles.decisions-check.agent_type = Explore | SK1 3.1, 5.1: a judging reader, read-only | no match
- roles.rulebook-check.tier = medium | SK2 5.4; passed at SK1 3.1, 5.1 | helpers + change_model (all helpers at once)
- roles.rulebook-check.agent_type = Explore | SK1 3.1, 5.1: a judging reader, read-only | no match
- roles.slice-check.tier = medium | SK2 3.1; passed at SK1 3.1, 5.1 | helpers + change_model (all helpers at once)
- roles.slice-check.agent_type = Explore | SK1 3.1, 5.1: a judging reader, read-only | no match
- roles.handover-note-reader.tier = medium | SK2 4.1; passed at SK1 3.1, 5.1 | helpers + change_model (all helpers at once)
- roles.handover-note-reader.agent_type = Explore | SK1 3.1, 5.1: a judging reader, read-only | no match
- retry_count = 1 | SK2 "Missing inputs and dead helpers": re-asked once with the same brief, then the phase stops | no match
- slice_rereview = none | SK2 2.3: one re-check per fix and the slice's own sweep, no second review; the final sweep (SK2 8.1) reads the final state | no match
- MANIFEST must-run steps | SK1 1.2 to 7.3, the steps that launch a helper or a design run | no match
