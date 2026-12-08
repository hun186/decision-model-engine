# Extended evidence comparison
Use the existing fixed synthetic fixture and operator-configured backend:
```sh
python -m dme.evidence_benchmark --backend kev --batch 20 --repeat 3 --suite extended --out evidence-comparison.json
```
Legacy suite remains default. Extended adds grouped and shared audits at the same 2-window/54-question and 4-window/108-question caps as independent audits. Compare physical requests, attempted logical questions, elapsed wall time, independent gold character/span metrics, incomplete/failed pairs and maximum baseline score delta. Grouped may inspect more passages than independent; equal caps do not imply equal work. Shared comparison aims for equal work; failures may change attempted counts. No automatic promotion; fixed ordering may bias warm cache, so record model identity, GPU residence and run conditions separately. This fixture is not stress40 or held-out business data. The operator runs inference explicitly; CI uses only test doubles.
