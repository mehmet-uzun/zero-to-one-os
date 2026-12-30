---
description: Turn package, module and layer boundaries into lint rules wired to CI, and prove the rules fail on a violation.
argument-hint: "[packages-root] [--layers]"
disable-model-invocation: true
index: false
---

Set up automated boundary enforcement in the current repository. Arguments: `$ARGUMENTS` (optional packages root, optional `--layers` to also add layer-direction rules).

A thin entry point: the method holds the logic. Read and follow `module-boundary-guardrails` from the z2o-os library. Find it like this (stop at the first hit): paths the router listed this session; `*/library/devops-altyapi/module-boundary-guardrails/SKILL.md` under `${CLAUDE_PLUGIN_ROOT}/../z2o-os`; `library/devops-altyapi/module-boundary-guardrails/SKILL.md` under `${CLAUDE_PLUGIN_ROOT}/../z2o-os`; `**/library/devops-altyapi/module-boundary-guardrails/SKILL.md` under `~/.claude/plugins`. If it is missing, stop and say so.
