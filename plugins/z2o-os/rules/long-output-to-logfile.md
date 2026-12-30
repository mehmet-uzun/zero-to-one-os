# Long output goes to a log file

- Send the output of long or noisy commands (test suites, builds, benchmarks, training or eval loops, large installs) to a file: `cmd > run.log 2>&1`. Do not use `tee` and do not stream it into context.
- Read back only what decides the next step: summary or metric lines (`grep "^metric:" run.log`), failures (`grep -nE "FAIL|ERROR|error:" run.log | head -n 40`) and the exit code.
- If the expected summary or metric line is missing, treat the run as crashed and read only the tail: `tail -n 50 run.log`.
- When you filter or summarize output, keep the exit status as the last line (`cmd > run.log 2>&1; echo "exit: $?"`): a rewritten result without it makes a failed run look successful. When you point to filed output, give its stable path plus a short summary.
- Give each run a time limit; a run that exceeds it is killed and counted as a failure.
- Use one log name per run (`run-<step>.log`) in a scratch or ignored folder; never commit logs.
- Short commands with small, bounded output run as usual.
