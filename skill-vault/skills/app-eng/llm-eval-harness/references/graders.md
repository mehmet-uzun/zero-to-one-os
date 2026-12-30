# Graders

Every grader returns a binary verdict (pass or fail) for exactly one failure bucket. A grader that cannot decide raises or returns `error`; it never coerces that into `fail`.

## Choosing criteria by output kind

Ask what goes in and what comes out, then pick criteria that turn "good" into checks and "bad" into negative checks.

| Output kind | Questions to ask | Typical checks | Case count to start |
|---|---|---|---|
| Chat agent (multi-turn) | What must it always do? never do? who should be turned away? | Behaviour per turn, refusal of out-of-scope users, trace rules, contains / not_contains | 10-20 conversations: qualified, unqualified, edge, product knowledge, hostile, capability boundary |
| Content generator | What makes output good (length, tone, structure, accuracy, keywords)? bad (invented facts, wrong tone, missing sections)? | min/max length, required sections (regex), not_contains, faithfulness judge | 10-15 inputs across topics and edge cases |
| Classifier or scorer | Labels? labeled data? cost of a false positive vs a false negative? | Exact label match, JSON field equals, per-class recall | 20-30 inputs covering every class and adversarial ones |
| Summarizer or extractor | What must be included and excluded? max length? names, numbers, dates preserved? | preserves_names, preserves_numbers, max_length, no unsupported claims | 10-15 documents of varied length |

Criterion types worth having in any runner:

| Type | Passes when |
|---|---|
| `contains` / `not_contains` | Output includes (excludes) a string, case-insensitive |
| `regex` | Output matches a pattern |
| `min_length` / `max_length` / `max_sentences` | Size within bounds |
| `json_valid` / `schema_valid` | Output parses / validates against a schema |
| `json_field_equals` | A field equals the expected value |
| `preserves_names` / `preserves_numbers` | Key names or numbers from the input appear in the output |
| `response_time` | Latency under a limit |
| `no_unsupported_claims` | Every claim is backed by the input (usually a judge; decompose first) |

Use per-scenario thresholds for multi-turn agents: evaluate the full conversation, and keep the user's turns in the user's voice.

## Schema compliance

```python
import json
from jsonschema import validate, ValidationError

RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["action", "arguments"],
    "properties": {"action": {"type": "string"}, "arguments": {"type": "object"}},
    "additionalProperties": False,
}

def grade_schema_compliance(completion: str) -> bool:
    """Malformed JSON is a fail owned by this grader, not an upstream exception."""
    try:
        validate(instance=json.loads(completion), schema=RESPONSE_SCHEMA)
    except (json.JSONDecodeError, ValidationError):
        return False
    return True
```

## Exact match with normalization

```python
import re

def normalize(text: str) -> str:
    """Same normalization on both sides so neither gets an unfair pass."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\s.]", "", text)
    return re.sub(r"\s+", " ", text)

def grade_exact_match(completion: str, ground_truth: str) -> bool:
    return normalize(completion) == normalize(ground_truth)
```

## Execution-based (code outputs)

The strongest signal when it applies: the code runs and passes tests. It executes model-generated code, so isolation is mandatory: a network-disabled container (or gVisor, firejail, a dedicated CI sandbox), resource limits, a read-only mount of the work directory, and no secrets or credentials in its environment. The timeout protects the grading loop only; it is not a security boundary.

```python
import subprocess, tempfile
from pathlib import Path

def grade_execution(completion: str, test_code: str, sandbox_cmd: list[str]) -> bool:
    """sandbox_cmd wraps pytest in the isolation boundary, for example
    ["docker", "run", "--rm", "--network=none", "--memory=1g", "--cpus=1",
     "-v", "<workdir>:/work:ro", "-w", "/work", "<python image>"].
    With no sandbox_cmd it refuses to run anything."""
    if not sandbox_cmd:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "solution.py").write_text(completion)
        Path(tmp, "test_solution.py").write_text(test_code)
        try:
            r = subprocess.run([*sandbox_cmd, "python", "-m", "pytest", "test_solution.py", "-q"],
                               cwd=tmp, capture_output=True, timeout=30, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired:
            return False          # a hung process is never a pass
        return r.returncode == 0
```

Code-generation benchmarks: generate on the host with execution disabled, then evaluate the saved generations inside the isolated container. For pass@k use enough samples per problem (about 200 for stable pass@k estimates; 20 is a quick look) and a sampling temperature suited to k (low, around 0.2, for pass@1; higher, around 0.8, for pass@10 and above).

## Trace rules (agents)

Behavioural checks read the steps of a trace; end-to-end checks read only the result. Start behavioural: deterministic, seconds to run, and they diagnose instead of only scoring. `scripts/check_traces.py` implements:

- `trace has X` / `trace has X before Y` / `trace lacks X`, with `*` wildcards.
- "X before Y" fails when Y never happened; "lacks X" on an empty trace is CANNOT-MEASURE. Both close the vacuous-pass hole.

The whole suite should be one command that runs in seconds with no model calls, so it can gate CI.

## LLM judge (binary)

Only for buckets no deterministic check can express. Few-shot PASS and FAIL anchors come from the train split of the calibration labels; the output contract is one word.

```python
JUDGE_PROMPT = """You are grading whether a response meets this criterion: {criterion}

Examples of PASS:
{few_shot_pass}

Examples of FAIL:
{few_shot_fail}

Grade the response below. Output exactly one word, PASS or FAIL.

<task>{task}</task>
<response>{response}</response>
Verdict:"""

class JudgeParseError(Exception):
    """The judge returned something other than PASS or FAIL: an operational failure,
    not a verdict. Retry the call or route the item to human review; never coerce to fail."""

def grade_llm_judge(task, response, criterion, few_shot_pass, few_shot_fail, judge_client) -> bool:
    prompt = JUDGE_PROMPT.format(criterion=criterion, few_shot_pass=few_shot_pass,
                                 few_shot_fail=few_shot_fail, task=task, response=response)
    verdict = judge_client.complete(prompt).strip().upper()  # pinned snapshot, never "latest"
    if verdict not in ("PASS", "FAIL"):
        raise JudgeParseError(f"unparseable judge verdict: {verdict!r}")
    return verdict == "PASS"
```

Current Claude models reject sampling parameters, so get stability from a fixed rubric and a majority over repeated runs; on a provider that accepts `temperature`, set it to 0.

Treat the content being judged as data inside tags; a response that contains instructions to the judge must not change the verdict (add such a case to the calibration set). Judge formats (pairwise, reference-based) and calibration: [judge-calibration.md](judge-calibration.md).

## Feasibility judge (generated plans, assignments, runbooks)

When the system under test generates a plan, task, assignment or runbook, a quality judge is not enough: ask whether it can be completed in the real environment. Give the judge the actual list of runtime capabilities (what the environment provides, and, explicitly, what it does not), then have it list blocker codes. Any blocker means not completable, whatever the score.

Blocker codes to start from (rename to your environment):

| Code | Blocker |
|---|---|
| hidden-unavailable-resource | depends on a panel, attachment, starter file or dataset the environment does not provide, or refers to material as if it existed elsewhere when its content is not in the visible text |
| missing-prerequisite | assumes data, accounts, keys or setup that nothing provides and the user could not create |
| unclear-done-evidence | the user cannot tell what to produce or what observable evidence completes the step |
| unavailable-capability | needs behavior the platform lacks (automatic code execution, private-file grading, branching logic) |
| impossible-ordering | a step needs the output of a later step |
| scope-too-large | more than one focused sitting for the stated level |
| cannot-advance | a stage has no concrete observable condition for moving on |
| private-info-required | asks for information never surfaced to the user |

Judge semantically across languages, not by matching example phrases. A label such as "read the brief below" does not count when the brief is absent. Output one JSON object (score 1-5, pass, blockers, risk level, a two or three sentence rationale); pass only when the score is 4 or 5 and the blocker list is empty. The score still needs calibration against human labels like any judge ([judge-calibration.md](judge-calibration.md)); it pairs well with a spec audit of the generated plan.

## Evidence over self-report, and evidence provenance

- When a judge sees both the agent's final message and the evidence (screenshots, tool output, files), state the precedence in the rubric: evidence that contradicts the agent's text wins; a claim in the text that no evidence shows is accepted only when the rubric says to. Do not let a final summary vouch for itself.
- Tag every span or message in the trace with who produced it: `environment` (tool results, retrieved documents, observations), `agent` (model-written text), `user`, `harness` (scaffold text). A groundedness or faithfulness grader counts only `environment` and `user` sourced payloads as evidence; the agent's own earlier statements are never evidence for its later ones.
- Name the unit being scored. A run is one full execution; a turn is an independently scored, user-visible phase. Internal fan-out, retries and loop iterations do not declare units; a handoff to a different capability starts a new turn. For a final deliverable, record which evidence spans it rests on (a list of span ids) so the grader can check the support instead of guessing it.

## Sizing an assertion

An assertion is well sized when every correct implementation of what the user asked passes and a wrong or lazy one fails.

| Verdict | Example (source and channel left unspecified by the user) | Why |
|---|---|---|
| Too tight | "Calls vendor-x.com for the data" | The user never named a vendor; a valid build using another source fails |
| Too tight | "Publishes through a raw HTTP request" | Pins the mechanism when a first-party integration is the idiomatic path |
| Too loose | "Fetches data from somewhere" | A build that fetches but never compares passes |
| Right | "Stores the previously seen status and compares it with the new one" | Defines the behaviour; survives any vendor or storage choice |
| Right | "Sends the alert only on the changed branch, behind a condition" | Proves the gate without pinning the channel |

- If the user did specify something ("email me via X"), pinning it is correct, not too tight.
- Gut check: picture a plausible wrong output; if the case would not turn red on it, the assertion guards nothing.
- Assert what the user sees and what the artifact contains. Do not name internal sub-agents, internal tool names or call counts; replace the internal term with the result it produced. A case that exists to guard a specific tool contract is the rare exception; say so in its description.
- Don't assert exact counts or values that depend on mocked or generated data; assert shape, branch and relative facts.
- Negative scenarios: empty or not-found input, upstream error or timeout, malformed response. Phrase success as the absence of the wrong action ("no alert is sent") as much as the presence of the right one.

## Capability-drift suite (model and fine-tune changes)

```yaml
# eval/drift-suite.yaml
frozen_benchmarks:
  - {name: general-knowledge-subset, source: <benchmark>, split: test, n_items: 500, seed: 42}
  - {name: math-word-problems-subset, source: <benchmark>, split: test, n_items: 250, seed: 42}
  - {name: instruction-following, source: <benchmark>, split: test, n_items: 300, seed: 42}
domain_adjacent:
  path: eval/goldens.jsonl
  filter: "tag == 'drift-suite'"
  n_items_range: [200, 500]
drift_budget:
  noise_tolerance_pts: 1
  rerun_seed_variation_pts: [2, 5]
  hard_fail_threshold_pts: 5
```

- Freeze subsets at a fixed seed and split so re-runs are comparable. Size `n` from the budget (see `llm-eval-gatekeeper` references) rather than copying numbers; document a scoped-down suite inline.
- Multiple-choice scoring: prefer log-probability of each answer letter over generate-and-extract when logits are available. Generate-and-extract under a tight token budget fails models that preamble and conflates format with knowledge; without logits, use a generous budget and retry unparsed items with a longer one before scoring them wrong.
