# Constrained decoding on local models

Logit-level constraints mask invalid tokens at every step, so the output always matches the schema, regex or choice list. They require access to the logits: local backends (Transformers, llama.cpp, vLLM, SGLang). Remote APIs cannot enforce regex or grammar; use their native structured-output feature (see `llm-api-integration`) and validate the result.

## Choose

| Need | Use |
|---|---|
| Served model, OpenAI-compatible endpoint | the engine's guided decoding parameter per request (JSON schema, regex, choice, grammar); check the exact parameter name in the engine docs for your version |
| Prefix-heavy, structured-heavy agent loop | SGLang with schema or regex per request |
| In-process generation with typed outputs | Outlines |
| In-process generation with control flow, token healing, templates | Guidance |
| Remote API, retry on invalid output | validate and retry; or the provider's structured output |

## Outlines (current major API)

The older helper functions (`outlines.models.transformers(...)`, `outlines.generate.json/choice/regex`) were removed in the current major version. Create a model with `outlines.from_transformers(...)` (also `from_vllm`, `from_llamacpp`, `from_openai`) and call it directly with an output type: `model(prompt, output_type)`. JSON and Pydantic outputs come back as a JSON string; validate with `Model.model_validate_json(result)`.

```python
import outlines
from typing import Literal
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer

name = "<model-id>"
model = outlines.from_transformers(AutoModelForCausalLM.from_pretrained(name, device_map="auto"),
                                   AutoTokenizer.from_pretrained(name))

label = model("Sentiment of 'great product': ", Literal["positive", "negative", "neutral"])   # one of the three
phone = model("Phone number: ", r"[0-9]{3}-[0-9]{3}-[0-9]{4}")                                # regex
age = model("Age: ", int)                                                                      # integer

class User(BaseModel):
    name: str
    age: int
user = User.model_validate_json(model("Extract user: Alice, 30", User, max_new_tokens=200))
```

Batch: pass a list of prompts. Backends: llama.cpp via `outlines.from_llamacpp(Llama("model.Q4_K_M.gguf", n_ctx=4096, n_gpu_layers=-1))`, vLLM via `outlines.from_vllm(LLM("<model-id>"))`.

Schema design tips:

- Use specific types (int, float, bool), not strings for everything.
- Add constraints (`Field(ge=0, le=120)`, `min_length`, enums for fixed categories).
- Optional fields for incomplete data; defaults for lists.
- Give the prompt real context; the constraint guarantees shape, not truth.
- Always validate: shape validity does not mean the content is correct.

## Guidance

- Regex, `select([...])` and grammar constraints work only with local backends (Transformers, llama.cpp). Remote chat backends support unconstrained generation only.
- JSON: `guidance.json(name="x", schema=PydanticModel)` compiles the schema to a grammar; compose grammar functions rather than the old template-string form.
- Token healing: backs up one token at the prompt and generation boundary so the first generated token joins the prompt naturally (avoids double spaces and odd boundaries). Automatic with local backends.
- Reusable patterns with the `@guidance` decorator; use `stop="\n"` for single-line fields and `regex` for formats (dates, ids).
- Balance constraints: an over-narrow regex makes generation slow or stuck.

```python
from guidance import models, gen, select
lm = models.Transformers("<model-id>")
lm += "Sentiment: " + select(["positive", "negative", "neutral"], name="sentiment")
lm += "\nDate: " + gen("date", regex=r"\d{4}-\d{2}-\d{2}")
```

## Engine-side guided decoding (vLLM, SGLang)

Per-request structured output is available through the OpenAI-compatible API (a response format with a JSON schema, or extra parameters for regex, choice and grammar). SGLang accepts a regex, JSON schema or EBNF grammar in the generation call and via the API. Verify parameter names against the installed version, then test with a known-bad input to prove the constraint is active (output must still be valid when the prompt asks for something else).

## Pitfalls

- Constraint accepted by the library but ignored by the endpoint: test it.
- A schema that allows empty strings or zero lets the model satisfy the shape with junk; add minimums.
- Greedy decoding plus constraints can loop on whitespace; set `max_tokens` and a stop condition.
- Quantized small models follow schemas fine but reason worse; grade content, not only validity.
