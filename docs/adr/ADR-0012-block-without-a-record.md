# ADR-0012: A declared block is asked before the action, recorded or not

Status: Accepted

Supersedes ADR-0010.

## Context

ADR-0010 scoped the gate to declared rules in record mode. Measured at
9eca9207 (17.0.0), S525, by runs with a stand-in for the network:

    sense, no replay block        the tool ran
    sense, record and a topology  the tool ran; nothing was recorded either,
                                  and the validator was silent
    memory, record                the error was raised after the write; the
                                  next cycle read the refused value
    dream and immune engines      the model was called; no policy was asked
    nous run --mode live          one model call a soul and cycle; no policy
                                  was asked
    after any stop                the soul stopped for good, and with an
                                  immune_system the stop itself was sent to
                                  a model as an error to mend

Nine blocking policies ship in the tree's .nous files. None of them stopped
anything in a run.

## Decision

1. THE EVIDENCE LAYER IS A MONITOR. Unchanged from ADR-0010, leg 1.

2. THE RUNTIME POLICY ENGINE GATES WHENEVER POLICIES ARE DECLARED. The policy
   is asked before a sense runs, before a memory field is written, and before
   the runtime calls a model. Recording decides only whether the decision
   leaves an event. A program that declares policies does not start on a
   runtime that cannot ask them.

3. log_only, intervene and inject_message DO NOT STOP. Unchanged from
   ADR-0010, leg 3.

4. A STOP ENDS THE CYCLE, NOT THE SOUL, for block and abort_cycle alike. It is
   not an error: no heal rule and no immune engine receives it. The soul wakes
   at its next heartbeat or message and the policy is asked again. The
   operator's ruling, S525.

5. A DRY RUN ASKS NO POLICY. It calls no model. The API serves dry runs of
   sources it is sent, and must not evaluate their signals.

## Alternatives rejected

- REFUSE TO GENERATE A PROGRAM WHOSE BLOCKING POLICY NO GATE ASKS. It ends the
  silence and adds no guard. It ties block to a log its user may not want.
- KEEP block AS THE END OF THE SOUL. One refused call would end an agent, and
  nothing in the word says so.

## Tradeoffs and consequences

- ADR-0005's argument now applies to every world with a blocking policy, not
  only to those that record: a guard in the path must be right and available.
  A signal that raises stops the action (S522).
- The gate runs in the program's own process. A tool, or code that opens its
  own connection, is not held by it.
- No gate is asked before speak. The JavaScript target has no gate. The
  validator (PL011) and the compiler say so.
- The signed trace has no event for a policy decision. nous run writes the
  stop to its run log, which is not signed. A compiled trace of a run that a
  policy ended is refused.
- The API's chat asks no policy.
- Whether this changes NOUS's own regulatory characterisation has not been
  assessed and is not claimed either way.

None of this is a proof. Per ADR-0004 that word is reserved for Z3/Farkas
results.

## Evidence ledger (append-only)

- S525: tests/test_s525_policy_gate.py. The runs named in the Context are in
  the seat's evidence, gap/gap_out.txt and gap/gap2_out.txt.
- S526: nous run --emit-trace signed a trace of a run that a policy ended,
  with no word of the stop; it is refused now, as the compiled trace is. A
  decision whose event the log did not take leaves a log line. A log whose
  write failed takes nothing after it, and a soul that meets it ends: no
  heal rule and no immune engine is given that error.
  tests/test_s526_stop_evidence.py, tests/test_s526_store_broken.py,
  tests/test_s526_store_not_healed.py.

## Still true?

YES (S525, S526).
