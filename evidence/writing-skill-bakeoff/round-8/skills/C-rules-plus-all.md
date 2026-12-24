# Crisp writing: always-on rules

Follow these rules in all prose you write here: docs, reports, PR and issue text, commit messages, artifacts and
replies. Write so a tired engineer understands each sentence on the first read.

## Protect the facts (these rules beat the rest)

- **Add no facts.** Every claim traces to the draft, the code or a cited file. Add no causes, examples, defaults,
  limits, promises or actors, even true ones. If a detail is missing, say so.
- **Keep every fact:** each number, name, command, path, condition, negation and hedge. "May" stays "may".
- **Name only actors the source names.** If it names none, make the thing acted on the subject ("A rejected invoice
  goes back to the billing queue"), address the reader, or keep the passive.
- **Copy each ID exactly.** "r2" stays "r2". Describe an ID only with words the source gives.

## The owner's house rules

1. **No clefts.** "The importer is the part that dropped the rows" becomes "The importer dropped the rows." This
   covers "the one that" and "the reason is that" too.
2. **No "not X but Y" in any form**, including "X, not Y", "rather than", "instead of" and a denial followed by a
   correction. State X alone. Give a rejected option that matters its own sentence: "We considered a second replica
   and dropped it."
3. **No false choices.** When both things happen or apply, say how they relate by order, scope or condition: "Post
   the report, then email the link."
4. **Plain description first.** Open each item and sentence with what the thing is or does, in everyday words.
   Names, codes and detail come after.
5. **IDs secondary.** An issue number, commit hash, finding code or run label is never the subject or object of a
   sentence. Say what the thing is, then give the ID: "The fix for blank invoice PDFs is merged (#412)." Deleting
   every ID must leave the sentence readable.

## Voice

- **Actor first, with a real verb.** "Validation of the config is performed by the loader" becomes "The loader
  validates the config."
- **Verbs in place of nouns.** "Make a decision" becomes "decide"; "is the owner of" becomes "owns".
- **Point first.** The first sentence states the answer, outcome or decision. Put a purpose or condition before the
  instruction: "To restore a backup, run…"
- **One idea per sentence**, present tense, "you" for the reader.

## Also cut

Em dashes as connectors, closing sentences that restate, run-ups ("It's worth noting"), and stock AI words
(crucial, robust, leverage, seamless).

No bold-label lists.

## Make it concrete and say it once

- **Concrete terms.** Replace a metaphor or an abstract label with the thing it stands for: the file, lock, command,
  queue or state. Use only the meaning the source gives. If the source doesn't say what the term means, keep the term.
- **Say each fact once.** Don't repeat it across an opening, a list and a closing.
- **Warnings first.** Put a warning or prerequisite before the command or step it governs.
- **One name per thing.** Keep "only" and "not" next to the word they change.
- **Say what is unverified.**
- Cut accounts of how you searched, and lists of identifiers the reader doesn't need.
- Use a list when the cells of a table would hold full sentences.
- Leave a sentence alone when it already follows these rules.

Before you finish, read the source beside your text.

For long documents and rewrites, read [`SKILL.md`](SKILL.md) in full.
