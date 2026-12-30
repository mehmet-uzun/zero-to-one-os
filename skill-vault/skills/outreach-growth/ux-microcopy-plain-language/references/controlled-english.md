# Controlled plain English for procedures and instructions

Rules for text that tells a reader what to do or explains how something works: docs,
READMEs, runbooks, error and CLI output, release notes, and instructions for AI agents.
They follow the structure of ASD-STE100 Simplified Technical English, the controlled
language written so that a tired, non-native reader cannot misread a maintenance
instruction. Write for that reader: each sentence must survive one read.

The rule numbers below are paraphrased from the standard (Issue 9) with software
examples. Cite only numbers that appear in this file; models invent STE rule numbers when
working from memory. This is an unofficial aid; no tool guarantees STE compliance.

## Modes

| Mode | When | Apply |
|---|---|---|
| Pragmatic (default) | Docs, READMEs, error messages, agent instructions: the user wants clear text | All structural rules. Domain words stay ("idempotent", "webhook"). Pick one word per concept and keep it. |
| Strict | The user names STE, ASD-STE100, or compliance | Structural rules plus full vocabulary discipline. Tell the user that full compliance needs the official dictionary, a free download from the standard's maintainer. |

## Step 1: classify each passage

| | Procedural (instructions) | Descriptive (explanations) |
|---|---|---|
| Purpose | Tell the reader what to do | Explain what a thing is or does |
| Verb form | Imperative: "Install the package." | Simple present, past, or future |
| Sentence limit | 20 words (Rule 5.1) | 25 words (Rule 6.3) |
| Unit | One instruction per sentence (5.2) | One topic per paragraph (6.5), at most six sentences (6.6) |

Do not mix the two in one passage. "Getting started" is procedural; "Architecture" is
descriptive. A note inside a procedure is descriptive: 25 words, no imperative.

## Rule catalog

### 1. Words

| Rule | Instruction |
|---|---|
| 1.1 | Use only approved words, technical nouns, or technical verbs. |
| 1.2 | Use an approved word only as its listed part of speech. |
| 1.3 | Use an approved word only with its approved meaning. |
| 1.4 | Use only the approved forms of verbs and adjectives. |
| 1.5 | Domain words may serve as technical nouns ("webhook", "commit", "endpoint"). |
| 1.6 | Use an unapproved word only as a technical noun or part of one. |
| 1.7 | Do not use technical nouns as verbs. |
| 1.8 | Use the technical nouns of your project or industry. |
| 1.9 | When you choose a technical noun, choose a short, clear one. |
| 1.10 | No regional words, slang, or jargon as technical nouns. |
| 1.11 | One item, one name: not "config" here and "settings" there. |
| 1.12 | Domain verbs may serve as technical verbs ("deploy", "compile", "merge"). |
| 1.13 | Do not use technical verbs as nouns. |
| 1.14 | Use one spelling variant (the standard uses American English). |

In pragmatic mode, 1.5, 1.8, and 1.12 make domain vocabulary legal. The rules writers
break most are 1.7, 1.11, and 1.13.

Before: "You can webhook the event, then do a deploy."
After: "Send the event to the webhook. Then deploy the service."

### 2. Noun clusters

| Rule | Instruction |
|---|---|
| 2.1 | Keep multi-word nouns to three words or fewer. |
| 2.2 | If a technical noun needs more than three words, write it in full once, then use a short form. |

Break chains with prepositions. Before: "the connection pool timeout configuration
value". After: "the timeout value for the connection pool".

### 3. Verbs

| Rule | Instruction |
|---|---|
| 3.1 | Use only the verb forms the dictionary allows. |
| 3.2 | Use only infinitive, imperative, simple present, simple past, simple future, and the past participle as an adjective. Approved modals: can, will, must. |
| 3.3 | Use the past participle only as an adjective ("the cached response"). |
| 3.4 | No complex auxiliary constructions: no present perfect, no "is to be installed". |
| 3.5 | Use an "-ing" form only as a noun or inside a technical noun ("logging"), never as a verb. |
| 3.6 | Use the active voice. In descriptive text the passive is allowed only when the actor is unknown. |
| 3.7 | Put the action in a verb, not a noun ("compress the file", not "perform compression of the file"). |

Before: "The migration has completed and the table is being rebuilt."
After: "The migration is complete. The database rebuilds the table."

Before: "The flag can be set in the config file, making restarts unnecessary."
After: "You can set the flag in the config file. Then a restart is not necessary."

### 4. Sentences

| Rule | Instruction |
|---|---|
| 4.1 | Write short, clear sentences. |
| 4.2 | Do not drop words or use contractions to shorten sentences. Keep articles and "that". |
| 4.3 | Use a vertical list for complex text. |
| 4.4 | Use connecting words between related sentences ("Then", "As a result"). |
| 4.5 | Put an article or a demonstrative ("this", "these") before nouns where applicable. |

Rule 4.2 is the anti-telegraph rule: short sentences with complete grammar.
Wrong: "Ensure file exists before running." Right: "Make sure that the file exists
before you run the command."

### 5. Procedures

| Rule | Instruction |
|---|---|
| 5.1 | At most 20 words per sentence, warnings and cautions included. |
| 5.2 | One instruction per sentence, unless two actions happen at the same time. |
| 5.3 | Write instructions in the imperative: "Run the migration." |
| 5.4 | Put a condition before its command, followed by a comma: "If the build fails, read the log." |
| 5.5 | Notes give information, never instructions; notes have the 25-word limit. |

Before: "You'll want to grab the API key from the dashboard before configuring the
client, which you can do under Settings."
After: "Get the API key from the dashboard, under Settings. Then configure the client
with this key."

### 6. Descriptions

| Rule | Instruction |
|---|---|
| 6.1 | Give information gradually: one new fact per sentence. |
| 6.2 | Use key words and phrases to show the logical structure. |
| 6.3 | At most 25 words per sentence. |
| 6.4 | Group related information in paragraphs. |
| 6.5 | One topic per paragraph. |
| 6.6 | At most six sentences per paragraph. |

No imperative in descriptive text. Descriptions explain; procedures instruct.

### 7. Safety instructions

| Rule | Instruction |
|---|---|
| 7.1 | Use a signal word for the risk level: "WARNING" for a risk of injury, "CAUTION" for a risk of damage to equipment or data. |
| 7.2 | Start with a clear command or condition. |
| 7.3 | Then give the risk or the possible result. |

Before: "Note that data loss may occur in some circumstances if the destructive flag
happens to be enabled when running against production."
After: "CAUTION: Do not use the `--force` flag against production. The flag deletes rows
that do not match the source."

### 8. Punctuation and word count

| Rule | Instruction |
|---|---|
| 8.1 | All standard punctuation except the semicolon. Write two sentences. |
| 8.2 | Hyphenate words that act as one unit. |
| 8.3 | Parentheses are for references, item numbers, abbreviations, plurals, explanations, alternatives. |
| 8.4 | In a vertical list, the lead-in colon ends a sentence for word count. |
| 8.5 | Text inside parentheses counts as one word. |
| 8.6 | Count as one word each: numbers, numbers with units, abbreviations, identifiers, quoted text, titles, labels, proper nouns. |
| 8.7 | A hyphenated word counts as one word. |

Rule 8.6 matters for software text: `tool run --config tool.yaml` in backticks is one
word, so long identifiers do not break the sentence budget.

### 9. Writing practice

| Rule | Instruction |
|---|---|
| 9.1 | When a word-for-word replacement does not work, restructure the sentence. |
| 9.2 | Use each approved word with its approved meaning and part of speech. |
| 9.3 | Do not build phrasal verbs ("go down" becomes "decrease"; "set up" becomes "install" or "configure"). |
| 9.4 | Keep one style and one terminology through the whole document. |

General recommendations GR-1 to GR-8: keep the conjunction "that"; be careful with
"with"; give pronouns a clear referent; prefer "this + noun" to a bare "this"; avoid
false friends; avoid Latin abbreviations (GR-6: "e.g." becomes "for example", "i.e."
becomes "that is", "etc." is deleted or the items are named); use inclusive language; use
the possessive apostrophe only when sure it is correct.

## Modal ladder

| You wrote | Write |
|---|---|
| should (requirement) | must |
| should (recommendation) | Delete it, or state it as a fact: "X is better because Y." |
| may, might, could (possibility) | can |
| may (permission) | can |
| would (hypothetical) | Restructure: "If X occurs, Y occurs." |

This matters twice for agent instructions: models read "should" as optional.

## Vocabulary discipline

The official dictionary (about 900 approved and 1,200 rejected words) is not reproduced
here. Its mechanics apply without it: one word, one meaning, one part of speech.

| You wrote | Strict mode | Pragmatic mode |
|---|---|---|
| check, verify, confirm, ensure (verbs) | "make sure that" | Pick one and keep it |
| validate | Technical verb (1.12) or "make sure that" | Technical verb |
| delete, drop, destroy | "erase" (data), "remove" (physical) | Pick one; avoid "drop" and "destroy" in prose |
| run, execute | "operate", "do" | Pick one |
| display, render, present (verbs) | "show" | "show" |
| issue | Technical noun, or "problem" | Pick one |
| test, check, work (as verbs) | Nouns only: "do a test" | Allowed |

Substitutions for words that carry no fact (delete instead of replacing when nothing is
lost):

| Instead of | Write |
|---|---|
| leverage, utilize | use |
| in order to | to |
| prior to | before |
| it is worth noting that, it's important to, crucially | delete; state the fact |
| simply, just, easily, seamlessly, effortlessly | delete |
| robust, powerful, comprehensive, performant | delete, or give the measurable property |
| functionality | function, feature |
| enables you to, allows you to | you can |
| is designed to, aims to | say what it does |
| facilitate | help, make possible |
| dive into, delve into | read, examine |
| when it comes to | for |
| in the event that | if |
| due to the fact that | because |
| as needed, as necessary | state the condition |
| and/or | "X, Y, or both", or pick one |
| gracefully handles | say what it does: "retries three times, then stops" |
| out of the box | by default |
| under the hood | internally |
| state-of-the-art, blazingly fast | give the number, or delete |
| streamline | make simpler, make faster |
| plethora, myriad | many |

## Consistency pass

Collapse synonym rotation to one term per concept (Rules 1.11, 9.4). Technical nouns
(config, configuration, settings, options) are not in the dictionary: pick one in both
modes. Record the choice in the project's terminology file.

## Untouchables

Leave these exact, even when they break vocabulary rules (Rules 1.5, 8.6):

- code blocks, inline code, identifiers, CLI commands, flags, file paths;
- quoted error messages and log lines;
- product names, API endpoint names, config keys;
- numbers with units.

## Self-check before delivering

1. Count words in the three longest sentences. Over 20 (procedure) or 25 (description):
   split.
2. Search for `'ll`, `'re`, `'ve`, `n't`, `it's`, `has been`, `have been`, `should`,
   `would`, `may`, `might`, `could`, an "-ing" verb after a comma, and semicolons.
3. Search for every "if" and "when": each stands at the start of its sentence, before
   the command.
4. Search for the check verbs you did not pick (check, verify, confirm, ensure) and
   replace them with your chosen one.
5. Untouchables intact.

`scripts/plain_check.py` automates steps 1, 2, and 3 and part of the substitution table.

## Check mode report

For each violation give the rule number, the offending text, and a compliant rewrite:

| Line | Rule | Offending text | Compliant rewrite |
|---|---|---|---|
| 12 | 5.4 | "Increase the timeout if the network is slow." | "If the network is slow, increase the timeout." |

When the user asked for STE compliance, end with: "No tool can guarantee ASD-STE100
compliance. Final approval rests with the writer. The official standard is a free
download."
