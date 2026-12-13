# Sequential H100 text quality suite (operator only)

Runs the previous Kev and Clef full 9B quality matrices in sequence, each using two logical quality lanes. Defaults are the six historically observed tags, not proof of current installation. Use an authorized endpoint and verify installed tags before running. No GPU or replica placement claim; no automatic model download, production activation or retry.

Windows CMD or Linux shell (repository root, active Python environment):

```
python -m dme.h100_text_suite --endpoint 192.168.1.20:11434 --trusted-lan-http --out benchmark/h100-text-suite --plan-only
python -m dme.h100_text_suite --endpoint 192.168.1.20:11434 --trusted-lan-http --out benchmark/h100-text-suite
```

Replace the example IP with your authorized inference endpoint. Plan-only is offline, does not verify tags or create outputs. Repeat --kev-model or --clef-model to override defaults for that family (one to three distinct tags). All runs use built-in synthetic fixtures, Stress40/100/200, paired original/shared audits, Kev batches 10/20/40 and Clef 10/20. Default planned cases 54 + 36 = 90, cumulative document/requirement pairs 10,200. Existing native matrix behavior and signatures are unchanged.

A new output directory holds kev/, clef/ and suite.json. The suite invokes the existing matrix as a child process, streams its console output and records stage statuses/exit codes. A normal recorded failed matrix (exit 2) allows the next family to run; nonterminal, missing, unexpected or interrupted status stops the suite. The suite exits 0 on both completed, 2 for recorded benchmark failures, 1 for abnormal failures, 130 for parent Ctrl+C. A child interruption may instead be reported as abnormal. Ctrl+C may terminate a child before cleanup; verify local process exit and remote request drain before any new run. No automatic continuation or recovery; use the documented native matrix resume/recovery commands for compatible individual stages. Never reuse an existing suite output directory. Archive the entire directory only after processes stop. No ZIP creation in this slice.

The two-worker mode has no GPU telemetry; timing is measured under contention. Synthetic fixture metrics do not establish real-world model quality. CI tests exercise offline planning and simulated child completion/failure only. Windows and actual H100 acceptance remain pending.
