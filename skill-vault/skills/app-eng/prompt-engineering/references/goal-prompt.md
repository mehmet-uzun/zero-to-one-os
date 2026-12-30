# Goal prompt mode

Turn a rambling description of an outcome into one prompt for a fresh, autonomous session. The deliverable is the prompt, not the build.

## Contents
1. Wrong-tool check
2. Extract the slots
3. Ask once, or state assumptions
4. Verify before naming
5. The seven parts
6. Self-check
7. Verification pass by medium
8. Failure modes
9. Example

## 1. Wrong-tool check
If the user wants the thing built now in this session, say so in one line and offer to build it. Write a goal prompt only when they want the prompt that will be pasted into another session.

## 2. Extract the slots
Interpret intent over literal words (voice-to-text rambles are common). Pull: deliverable, quantity, audience and stakes (real numbers), tools named, quality bar, destination (hosted link, folder, file, post).

## 3. Ask once, or state assumptions
Fill small gaps with sensible defaults and list them. Ask only when the answer changes the prompt: outcome unclear, scale (5 vs 50), destination, a required input asset, brand facts for public output. One question batch, never rounds.

## 4. Verify before naming
A prompt that names a path, capability or tool that does not exist sends the fresh session on a dead-end hunt. Check every resource you plan to name against the live environment (list the path, look at the available tools). Name only what you verified and what is load-bearing, usually 2-4 things; the discovery mandate covers the rest.

## 5. The seven parts
Weave them as flowing prose in first person, no headers, 150-350 words:
1. Desire and stakes: the concrete deliverable and quantity, why it matters, the real audience number. Never invent stakes.
2. Quality bar: for creative work vivid adjectives set a ceiling; for functional work concrete behavior (a dry-run mode, duplicate handling) beats adjectives.
3. Tool inventory and discovery mandate: the verified resources, one example workflow as a suggestion, then release it ("many ways"), then grant discovery ("take stock of the tools you have and fetch what you need").
4. Creative freedom and decision authority: permission to choose workflow and to decide judgment calls without asking. Safe only when part 1 is concrete; freedom without a bounded deliverable is a scope-creep license.
5. Verification loop: at least three countable passes defined in the medium's own terms (section 7).
6. Delivery: exactly where results land and what is handed back (link, path).
7. Goal line and autonomy directive: end with one sentence restating the deliverable as the goal, then "work completely autonomously and do not ask me for anything until you are all done". For 3 or more independent units add a nudge to parallelize with subagents.

## 6. Self-check
(1) Deliverable and quantity concrete enough for a stranger to judge done. (2) Every named resource verified. (3) Creative-freedom clause present. (4) Verification loop present and matched to the medium. (5) Destination explicit. (6) Ends with the goal line and autonomy directive; 150-350 words.
Points 3-6 are partly mechanical: `python3 scripts/goal_prompt_check.py draft.txt` (or `-` for stdin; exit 0 pass, 1 fail). Points 1-2 stay with you.
Output: the prompt in one code block, then 2-4 assumptions. No preamble.

## 7. Verification pass by medium
| Medium | The pass |
|---|---|
| Web page or app | load the live page, click every element, check mobile width |
| Script, CLI, automation | run end to end on real input, plus a bad input |
| Video or animation | render and watch it all at full speed |
| Written content | read it through, check every claim and link |
| Data pipeline or analysis | run on a real sample, sanity-check the numbers against a known figure |
| Design assets | view at actual size and in context |
Anything else: derive the pass from "what would the end user do with this on day one?" If the pass cannot be phrased as an action on the finished artifact, the deliverable is not concrete enough: return to part 1.

## 8. Failure modes
| Failure | Cause in the prompt |
|---|---|
| Mechanical output | step-by-step instructions instead of outcome plus freedom |
| Time lost hunting a missing path | named resource never verified |
| First plausible draft shipped | no observable done condition |
| Over-weights a mid-prompt detail | goal line not last |
| Quality bump then calibration rot | invented stakes |
| User abandons the flow | multi-round questioning |
| Builds adjacent things | freedom clause without a concrete deliverable |

## 9. Example
Ramble: "I keep renaming and sorting the podcast files my editor sends me, write me a prompt so a session builds me something for that."
Prompt: "I want you to build a small command-line tool that takes a folder of episode files from my editor and renames and sorts them into my archive automatically, because I lose time every week doing it by hand. It should work out the episode number and title from the messy filenames, rename each file to one consistent pattern, and move it into a per-season folder, with a dry-run mode that shows what it would do before touching anything. You have full freedom on language and structure; pick what is most robust and easiest for me to run, take stock of the tools you actually have before you start, and fetch any libraries you need. Before you call it done, do at least three iteration passes: run it end to end on a realistic set of sample files you generate yourself, including badly named ones and a duplicate, and make sure the dry-run output is honest about what the real run does. Put the tool and a short README with the exact command in a folder called podcast-sorter in my home directory and show me the final dry-run output. A tested podcast file renaming and sorting CLI with dry-run mode, in that folder with a README, is your goal. Work completely autonomously and do not ask me for anything until you are all done."
Assumptions: local CLI (no destination named), dry-run included because it moves real files, the session generates its own fixtures.
