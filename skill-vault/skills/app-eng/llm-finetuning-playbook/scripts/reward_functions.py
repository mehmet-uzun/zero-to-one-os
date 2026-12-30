"""Reward functions for GRPO-style training with verifiable rewards.

Signature follows current trainer libraries: each function takes `completions` plus extra dataset columns as
keyword arguments and returns list[float] of the same length. Plain-string completions are assumed; for the
conversational format (each completion is [{"role": "assistant", "content": "..."}]) wrap with
`as_text_completions(fn)` first.

Inspect every function against 50-100 sampled outputs by hand before a run (see references/grpo-rlvr.md).
Standard library only; schema_reward uses the optional `jsonschema` package.
"""
import json
import logging
import re
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

_FORMAT_RE = re.compile(r"^<reasoning>.*?</reasoning>\s*<answer>.*?</answer>$", re.DOTALL)
_ANSWER_RE = re.compile(r"<answer>(.*?)</answer>", re.DOTALL)


def as_text_completions(fn):
    """Adapt a string-based reward function to the conversational completion format."""
    def wrapped(completions, **kwargs):
        texts = [c[0]["content"] if isinstance(c, list) else c for c in completions]
        return fn(texts, **kwargs)
    return wrapped


def format_reward(completions, **kwargs):
    """1.0 when the completion is a reasoning block followed by an answer block, else 0.0 (a gate, not correctness)."""
    return [1.0 if _FORMAT_RE.match(c.strip()) else 0.0 for c in completions]


def incremental_format_reward(completions, **kwargs):
    """Partial credit: 0.25 per required tag present, small penalty for text after the closing answer tag."""
    out = []
    for c in completions:
        score = sum(0.25 for tag in ("<reasoning>", "</reasoning>", "<answer>", "</answer>") if tag in c)
        if c.count("</answer>") == 1:
            score -= len(c.split("</answer>")[-1].strip()) * 0.001
        out.append(score)
    return out


def correctness_reward(completions, answer, **kwargs):
    """2.0 when the <answer> block equals the ground-truth column `answer` (exact match after strip), else 0.0."""
    out = []
    for c, gold in zip(completions, answer):
        m = _ANSWER_RE.search(c)
        out.append(2.0 if m and m.group(1).strip() == str(gold).strip() else 0.0)
    return out


def schema_reward(completions, output_schema, **kwargs):
    """1.0 when the completion parses as JSON and validates against `output_schema` (one dict, or one per completion)."""
    try:
        from jsonschema import ValidationError, validate
    except ImportError as exc:  # fail loudly: silently returning 0 would look like a bad model
        raise RuntimeError("schema_reward needs the optional 'jsonschema' package") from exc
    if isinstance(output_schema, dict):
        schemas = [output_schema] * len(completions)
    else:
        schemas = list(output_schema)
        if len(schemas) != len(completions):
            raise ValueError("schema_reward: %d schemas for %d completions" % (len(schemas), len(completions)))
    out = []
    for c, schema in zip(completions, schemas):
        try:
            validate(instance=json.loads(c), schema=schema)
            out.append(1.0)
        except (ValueError, ValidationError):
            out.append(0.0)
    return out


def test_execution_reward(completions, test_code, sandbox_cmd_factory=None, timeout_s=10, **kwargs):
    """1.0 when the candidate passes the per-example pytest snippet, else 0.0.

    SECURITY: executes model-generated code. It REQUIRES an isolation boundary and never falls back to running
    on the host: without `sandbox_cmd_factory` every completion scores 0.0. `sandbox_cmd_factory(workdir)` returns
    a command prefix that runs the following command inside a network-disabled, resource-capped container (or
    equivalent) with the directory mounted read-only and no secrets in its environment, for example
        lambda wd: ["docker", "run", "--rm", "--network=none", "--memory=1g", "--cpus=1",
                    "-v", wd + ":/work:ro", "-w", "/work", "python:3.12-slim"]
    (the image needs pytest). The timeout protects training-loop liveness only; it is NOT a security boundary,
    and the temporary directory only confines where the harness writes, not what the code can reach.
    """
    if sandbox_cmd_factory is None:
        logger.warning("test_execution_reward: no sandbox boundary provided; refusing to execute model-generated code")
        return [0.0 for _ in completions]
    scrubbed_env = {"PATH": "/usr/bin:/bin:/usr/local/bin"}
    out = []
    for completion, tests in zip(completions, test_code):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "candidate.py").write_text(completion)
            Path(tmp, "test_candidate.py").write_text(tests)
            try:
                r = subprocess.run([*sandbox_cmd_factory(tmp), "python", "-m", "pytest", "test_candidate.py", "-q"],
                                   cwd=tmp, capture_output=True, timeout=timeout_s, env=scrubbed_env)
                out.append(1.0 if r.returncode == 0 else 0.0)
            except subprocess.TimeoutExpired:
                out.append(0.0)
    return out


def with_length_penalty(reward_fn, target_len=512, penalty_per_word=0.001):
    """Subtract a small per-word penalty beyond `target_len` words, capped so a correct reward never goes negative.

    A targeted fix for observed length creep, not a substitute for the Dr.GRPO variant when length bias is systemic.
    Words are a cheap proxy for tokens; use the real tokenizer when tuning target_len.
    """
    def wrapped(completions, **kwargs):
        base = reward_fn(completions, **kwargs)
        out = []
        for r, c in zip(base, completions):
            overflow = max(0, len(c.split()) - target_len)
            out.append(r - min(max(r, 0.0), overflow * penalty_per_word))
        return out
    return wrapped


def make_rubric_judge_reward(judge_client, rubric):
    """Binary pass/fail reward from a judge. `judge_client.judge(rubric=, prompt=, response=, output_format="pass_fail")`
    must return "pass" or "fail". The judge must be from a different model family than the model under training and
    must be calibrated against human labels first (see llm-eval-harness); an uncalibrated judge is a noisier, more
    expensive exact-match."""
    def rubric_judge_reward(completions, prompts, **kwargs):
        return [1.0 if judge_client.judge(rubric=rubric, prompt=p, response=c, output_format="pass_fail") == "pass" else 0.0
                for p, c in zip(prompts, completions)]
    return rubric_judge_reward
