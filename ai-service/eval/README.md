# Evaluating match quality

`dataset.json` holds 4 CVs (Laravel backend, ML engineer, Vue frontend, DevOps) and 18 vacancies,
each pair labelled by hand: **2** good fit, **1** partial fit, **0** not a fit. Some pairs are
deliberately tricky: a Symfony role for a Laravel developer, a React role for a Vue developer,
an iOS vacancy whose skills the dictionary does not know.

```bash
python -m eval.evaluate                  # nomic-embed-text via Ollama
python -m eval.evaluate --provider fake  # offline lexical baseline
python -m eval.evaluate --write          # update RESULTS.md
```

## What the numbers say

Latest run: [RESULTS.md](RESULTS.md).

- **Neither signal is enough alone.** Embeddings rank well but cannot say *what* is missing;
  the skill dictionary explains the gaps but is blind to unknown skills and to related ones
  (Symfony vs Laravel). The blend ranks best: NDCG@5 0.95 against 0.87 and 0.81.
- **Raw cosine similarity needs calibration.** With nomic-embed-text even unrelated pairs score about
  0.63, so the first floor of 0.45 made every vacancy look half-relevant: verdict accuracy was 0.36
  for embeddings alone. Rescaling [0.62, 0.80] to 0..1 lifted it to 0.89; the blend reaches 0.93.
- **A neural model helps less than expected here.** A bag-of-words baseline reaches NDCG@5 0.84
  against 0.87 for nomic-embed-text, because job texts share a lot of exact vocabulary.
  The gap should grow with real CVs, which describe the same skills in different words.

- **Implied skills fix explanations more than rankings.** Before, a CV saying "Laravel" but never
  "PHP" was told it lacked PHP. Inferring languages from frameworks fixed that, and the metrics barely
  moved (NDCG@5 0.953 → 0.950, Spearman 0.701 → 0.706, verdicts unchanged). The labelled CVs name
  their languages explicitly, so this set cannot show the gain; real, terser CVs should.

## Limits

- 72 pairs labelled by one person, and the weights were tuned on the same pairs: the numbers are
  optimistic. The next step is a held-out set built from real vacancies imported into JobPilot.
- The dictionary only knows about 50 skills; anything else falls back to the semantic score.
