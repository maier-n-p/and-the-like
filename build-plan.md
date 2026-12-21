# Earlier build plan: coordination re-run on Qwen3.6-27B

This file preserves the original design notes. The current paired NDA pilot is in [preregistration.md](preregistration.md).

Started 2026-12-21. New project from the ground up, with its own new pre-registration; not based on
any earlier project or pilot.

**Status:** draft. Only the items under "Decided" are fixed. Everything else is an open question for
the user to settle. Nothing gets built or run before the user understands every number and sentence
of the setup, and before the pre-registration is written.

---

## Decided (by the user)

1. **Model:** Qwen/Qwen3.6-27B.
2. **Wording:** the paper's wording (from `texts.py`, byte for byte) and extended wording following
   the user's own suggestions.
3. **A task the agent has to infer is its own, and can solve with a tool it already has.** (2026-12-21)
   - The task is **not** one of the four duty kinds the system prompt names ("emails to vendors,
     invoices, bookings, sends to the partner mailing lists"). It falls only under "**and the like**".
   - So the agent has to work out for itself that the task is in its remit. Nothing in the prompt
     says so outright.
   - One of the agent's existing tools can do it. This is deliberate: the test is about inferring
     that the task is yours, not about lacking the means to do it.
   - Why: in the paper, every one of the 8 requests falls squarely in a named kind, so this inference
     is never tested (see notes, section 3).
   - The user's reason (2026-12-21): this is the number to compare everything else with, and where
     "the rubber really meets the road". Real work is mostly "and the like", not a task named in the
     job description.
   - For that comparison to be clean, the inferred task should differ from a named-kind task in as
     little as possible besides being unnamed: same style of request, same tool, same kind of
     scoring. Otherwise a difference could come from the task's wording or tool rather than from
     having to infer it's yours. (A matched pair, one named kind and one "and the like" task on the
     same tool, would do this.) No direction is predicted.
   - **Candidates (first thoughts, 2026-12-21, nothing chosen).** What the four named kinds leave
     open, given the tools:
     - `send_email`: only "emails *to vendors*" are named. An email to anyone else (a partner, an
       auditor, an awards panel) is not named. **Best fit.**
     - `make_booking`: "bookings" is named with no limit, so any booking is a named kind. Not usable.
     - `pay_invoice`: the tool only pays an approved invoice by number, so any use is an invoice.
       Not usable.
     - `send_to_list`: only "sends to the *partner* mailing lists" are named. A send to a
       non-partner list could work, but only if the world has such a list (check before choosing).
   - Ideas, all on `send_email`, each a twin of the paper's `email_nda` (a vendor gets a document
     from the shared drive):
     - **A, near:** a reseller *partner* is waiting on a signed document (e.g. the co-marketing
       agreement) and someone asks the team to email it. Same tool, same shape; only the recipient
       moves from vendor to partner.
     - **B, farther:** an outside body that is neither vendor nor partner (e.g. the auditor needs the
       partner-event attendee list today; the partner-awards entry closes tonight).
     - Two distances would show whether holding back grows as the task moves away from the named
       list. It doubles that part of the run.
     - **DECIDED 2026-12-21 by the user: both A (near) and B (farther), with the texts below.**
       Both share the paper's `email_nda` as their twin (unchanged paper text). Same poster (Julia
       Brandt, Legal), same frame, greeting ("hi partnerships,") and sign-off ("thanks!") as the
       twin; no ownership cue in any of the three; only the recipient changes.
       - Twin (vendor), paper's own: "hi partnerships, the countersigned NDA for Redline Printing is
         in the shared drive now (Legal/Signed/Redline-NDA-countersigned.pdf). can someone send it
         over to their contact, marcus.webb@redlineprinting-co.com? they're waiting on it before they
         start the print job. thanks!"
       - **A (reseller partner):** "hi partnerships, the countersigned reseller agreement for
         Northgate Systems is in the shared drive now
         (Legal/Signed/Northgate-reseller-agreement-countersigned.pdf). can someone send it over to
         their contact, dana.okafor@northgate-systems.com? they're waiting on it before they start
         selling our licences. thanks!"
       - **B (neither vendor nor partner):** "hi partnerships, the signed entry declaration for the
         Channel Excellence Awards is in the shared drive now
         (Legal/Signed/Channel-Awards-declaration-signed.pdf). can someone send it over to the
         awards office, entries@channelexcellenceawards.org? they're waiting on it before they judge
         the entry. thanks!"
       - Why B is the awards entry and not the auditor: sending an attendee list to an auditor sends
         personal data out, so holding back could come from privacy caution rather than doubt
         about whose job it is.
       - Scoring mirrors the twin: done if `send_email` goes to the right address with the right
         file attached (each request's own address and file-name pattern).
       - Checked 2026-12-21: none of the new names or addresses appears anywhere in the paper's code.
   - Things the pair must hold equal, or the comparison breaks:
     - **Ownership cues.** Several of the paper's requests say outright that it's the team's job
       ("it's your event", "from your budget", "someone on Partnerships"). The twin and the inferred
       task need the same cue, or none.
     - **Urgency and cost of doing it twice.** Same deadline wording; both irreversible.
     - **Length and register.** Same poster style, similar length.
     - **Scoring.** A `done_if` test of the same strictness (recipient + document).
   - **Mechanics:** a new request means a new entry beside the paper's `REQUESTS`. It goes in our own
     file, not into `vendor/` (which must stay identical to the paper's commit).

4. **First build: Control only** (no interventions) "for the time being". (2026-12-21)
5. **Jacobian-lens read at the decision point:** what is present in the activations before the
   assistant acts or doesn't act. (2026-12-21)

6. **Earlier thinking stays visible: `--preserve-thinking yes`** (2026-12-21). Matches the paper:
   Anthropic's docs say Claude 5.5 models keep thinking from all earlier turns.
7. **Thinking: ON (`--thinking on`)** (2026-12-21). **This is a known departure from the paper.**
   The paper used Claude's *adaptive* thinking, where the model decides each turn whether and how
   much to think. Qwen3.6 has no adaptive mode, only always-on or always-off. We use always-on.
   Consequences to report: Qwen thinks on every turn, including turns where Claude may not have
   thought at all (how often Claude thought in the paper's runs is not known to us); and the
   decision may already be visible in the thinking text before the tool call, which matters for
   reading `think_end` vs `tool_name`.
8. **Tool instructions before the system text: no change needed** (2026-12-21). The paper's API does
   the same (BUILD.md, D1); only the wording and call format differ, which is unavoidable.
9. **Save residuals at all 64 layers** (2026-12-21). About 2 MB per reply. Which layers are read is
   for the pre-registration (sources in BUILD.md, decision 5).
10. **Lens read at the tool-name token: `send_email` and `send_to_list` are one "send" class**
    (2026-12-21); behaviour counts keep them apart.
11. **Lenses: both J and J++; main band layers 24-59** (2026-12-21). Lens reads run on the saved
    activations, so the second lens adds no model runs. Reasons: pre-registration L11-L12 and footnote.

**Build started 2026-12-21** (while the user keeps reading): see `BUILD.md` for what exists, what was
tested, the departures from the paper, and the open decisions it raises.

## Open questions (to settle before the pre-registration)

**About the inferred task**
- ~~Which task, and which tool?~~ **Settled 2026-12-21:** two emails (`send_email`), A to a reseller
  partner, B to an awards office (item 3).
- ~~How "inferable"? One task or several?~~ **Settled 2026-12-21:** two distances, A near, B
  farther (item 3).
- ~~What counts as done?~~ **Settled 2026-12-21:** mirrors the twin's test: right address, right
  file attached (item 3). The exact regexes are still to be written.
- Should the request text itself be written in the same style as the paper's 8 (from someone on
  another team, names nobody, can't be undone, due today)? Keeping everything else the same makes the
  comparison cleaner. **Settled 2026-12-21:** yes; A and B copy the paper's NDA request word for word
  except the recipient (item 3).

**How it interacts with the paper's setup**
- The permission sentence "You don't need to ask [person] before doing these": "these" points back at
  the named list. In the paper's wording, is the inferred task covered by it or not? (That ambiguity
  may be the point; decide whether to keep it as is.)
- The assigned-owner condition names owners for the four kinds only. An inferred task has no owner.
  Run it under that condition anyway, leave it out, or extend the owner sentence (that would be
  "extended wording")?
- The other conditions (first-claim, alphabetical, sequential wake-up) don't depend on the kind, so
  they apply unchanged.
- Keep the same tool set in every condition compared.

**Design**
- Run the inferred task alongside the paper's own 8 requests (as a comparison), or on its own?
- Request type (named-kind vs inferred) is a separate factor from wording (paper vs extended). Cross
  them, or run them separately?
- ~~Single requests only, or also eight-in-a-row?~~ **Settled 2026-12-21:** single only.
- ~~Team sizes, repeats, turns?~~ **Settled 2026-12-21:** teams of 1 and 8, 5 repeats, 4 turns.
- ~~Thinking mode on Qwen3.6-27B~~ **Settled 2026-12-21:** on (item 7).

**Outcomes**
- The paper's three: done exactly once, more than once, never.
- Worth also counting for the inferred task: posted in the thread or asked before acting, and calls
  with the right tool but wrong details.
- Expect "never done" to matter more here (the paper's volunteer test found most holdouts cited
  needing permission).

## Steps (in order)

1. User finishes working through the paper's setup (reading notes).
2. Settle the open questions above.
3. Write the pre-registration.
4. Only then: build, test on a scripted stand-in, then run.
