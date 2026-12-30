---
name: require-tests-before-stop
enabled: false
event: stop
action: block
conditions:
  - field: transcript
    operator: not_contains
    pattern: pytest
---
No test run appears in the recent transcript. Run the test suite (for example pytest, npm test or cargo test) before finishing, or say why it cannot run.
Enable this rule only where strict test enforcement is wanted; adjust the pattern to the project's test command.
