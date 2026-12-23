# Where the tokens go, and what to do about it

I burned a week's plan in one day, so I measured two weeks of my own sessions with a script (Claude Code keeps every
transcript in `~/.claude/projects/`, with the token counts of each step). These are shares of list price, from one
person's setup in December 2026. Yours will differ: measure before you cut.

| What I found | What I do now |
|---|---|
| Conversations and the helpers they launch were **92 %** of the spend. Scheduled routines were 8 % | Look at conversations first. I had been optimising routines |
| Four fifths was **reading** context, not writing answers | One conversation per topic. State goes in a handoff file, and the next topic starts from it |
| A session loads a lot **before the first word**: tool names, connector instructions, skill descriptions. The instructions file was the small part | Turn off plugins you have not called in a month. Show rarely used skills by name only (`skillOverrides`) |
| **Compacting earlier would have cost more**, not less: each cut loads the starting context again. I simulated it: +6 % at 300k tokens, +65 % at 200k | Leave automatic compaction alone. A new conversation loads the starting context once too, but it drops everything about the old topic; a cut keeps paying for it |
| Helpers with no agent file started almost **six times heavier** than one with a short tool list | Light agents ([`maker`](../agents/maker.md)), and [a hook](../hooks/model-fence.py) that stops the heavy ones |
| One piece cost about **four times more** on Opus than a similar one on Sonnet with a finished example to copy. That is one pair, so take it as a hint | Opus makes the first of its kind, Sonnet makes the rest |
| Some routines opened a whole session to run **one script** | The system scheduler runs the script. No model |

## The ladder
1. **A script**, if it can be counted, copied or compared.
2. **Haiku**, to search and pull rows.
3. **Sonnet, medium**, to build from a finished example with a check that says yes or no.
4. **Opus, medium**: the first of its kind, money, permissions, a review, what Sonnet failed twice.
5. **Fable, high**: one short call that decides, over a packet somebody else prepared. It never does the reading.

**When something fails, don't reach for the bigger model first.** Give it a way to check itself, then one more step of
effort, then the next model. Effort fixes a missed edge case; it does not fix a wrong approach.

## Three things that keep it alive
- **A hook, not a paragraph.** The rule was written in my instructions and was not kept.
- **An exam.** After changing the instructions, open a fresh session, tell it nothing, and ask how it would dispatch ten
  real requests: who, which model, what effort. If it gets one wrong, the instructions are wrong.
- **A quality number next to the cost.** I count the PRs that needed a fix within 7 days of merging. If cheaper starts to
  mean worse, that number goes up, and I undo the last cut.

## Reading
Anthropic writes about this at [claude.dev/blog](https://claude.dev/blog). What changed my setup the most: short instructions
with the reason next to each rule, hooks for what must always hold, and a goal with a finish line instead of a list of steps.
