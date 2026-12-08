# Synthetic scale fixture
44 documents × 100 unique aspects across 50 requirements = 4,400 document/aspect pairs. 32 original short documents plus 12 longer synthetic cases. No real-world data. Gold labels are authored, not independent ground truth; audit before business claims. New requirements intentionally cover different topics; do not assume absence from gold proves semantic irrelevance in production.

Run Kev with batches 1,5,10,20,50,100; Clef 1,5,10,20,50,64 (current adapter limit). Supply --data demo/scale_input.json --gold demo/scale_gold.json. A batch can still exceed token budget: refusal is a valid observed limit, not an incorrect negative. Benchmark records only completed runs. No GPU validation yet.
