# Mitthu speech recognition benchmark (real human speech)

## Data
- Source: `fixie-ai/common_voice_17_0` (Mozilla Common Voice, CC0), test split.
- 60 English + 60 Hindi clips downloaded (mp3), total 33.4 MB.
- 30 samples per language per configuration were run (first 30 of 60).
- No private recordings, no cloud APIs, no new model downloads.
- Hindi references transliterated Devanagari -> IAST for comparison; Urdu-script model output was not fully romanized, inflating Hindi WER.

## Configurations (existing local models only)
- `en_base_en`: `ggml-base.en.bin` (English-only)
- `en_small_q5`: `ggml-small-q5_1.bin` (multilingual small, Q5)
- `hi_base_q5`: `ggml-base-q5_1.bin` (mitthu multilingual base, Q5)
- `hi_small_q5`: `ggml-small-q5_1.bin` (multilingual small, Q5)

## Results (all 30 per config)
| Lang | Config | n | Mean WER | Mean CER | Mean RTF | Mean wall ms | P95 wall ms | Peak RSS MB | Empty |
|---|---|---|---|---|---|---|---|---|---|
| en | base.en | 30 | 0.948 | 0.897 | 0.232 | 1141.6 | 2662.2 | 232 | 17 |
| en | small-q5 | 30 | 0.997 | 1.050 | 0.705 | 3516.6 | 8420.9 | 361 | 17 |
| hi | base-q5 | 30 | 1.047 | 0.709 | 0.660 | 3802.4 | 6884.1 | 197 | 0 |
| hi | small-q5 | 30 | 0.804 | 0.400 | 1.729 | 9659.7 | 12816.3 | 463 | 0 |

## Excluding non-speech clips (empty output, static, blank audio, foreign-language, gunshot)
| Lang | Config | n usable | Mean WER | Mean CER | Mean RTF | Mean wall ms | P95 wall ms | Peak RSS MB |
|---|---|---|---|---|---|---|---|---|
| en | base.en | 7 | 0.778 | 0.427 | 0.567 | 2478.8 | 2662.2 | 284 |
| en | small-q5 | 11 | 0.992 | 1.137 | 1.577 | 7984.0 | 8502.8 | 463 |
| hi | base-q5 | 30 | 1.047 | 0.709 | 0.660 | 3802.4 | 6884.1 | 197 |
| hi | small-q5 | 30 | 0.804 | 0.400 | 1.729 | 9659.7 | 12816.3 | 463 |

## Raw vs post-processing WER (usable clips only)
| Lang | Config | Raw WER | Post-processed WER |
|---|---|---|---|
| en | base.en | 0.778 | 0.778 |
| en | small-q5 | 0.992 | 0.803 |
| hi | base-q5 | 1.047 | 1.053 |
| hi | small-q5 | 0.804 | 1.010 |

Post-processing helped only English small; it did not help and can hurt Hindi.

## Hallucinations / missing words
- Empty transcriptions: 34 of 120 runs (mostly English non-speech/blank clips).
- Explicit non-speech markers: 8 runs (static, blank audio, foreign language, gunshot).
- Missing words are captured by WER; no separate word-count report was produced.
- Hindi base frequently emits Urdu-script or Latin transliteration instead of Devanagari, which inflates WER and is a model/language issue, not only recognition error.

## Honest shortfall
- English has only 7-11 usable speech clips per config because the Common Voice test split includes many non-speech clips. This is far below 30 usable English samples.
- Hindi has 30 per config, but script mismatch limits comparability.
- This is not a 30-per-language clean-speech benchmark; it is what the available public test split allowed.

## Latency correction
The previous text-processing benchmark reported pure Python time (avg ~0.015-0.024 ms). Those were not speech latency and were mislabeled. This benchmark measures end-to-end `whisper-cli` wall time including model load, per sample, and RTF = wall / audio duration. P95 uses nearest-rank indexing.

## Recommendation for this laptop (12 cores, 15 GB RAM, 4.3 GB available)
- English: `ggml-base.en.bin` is the best available config on usable clips (lower WER/faster/lighter than small).
- Hindi: neither current model is acceptable; small has lower nominal WER but is slower and 463 MB peak, and both output wrong scripts. Do not use for production Hindi until a proper Hindi model is evaluated (not downloaded here).
- Use base.en for English; keep current multilingual base only as fallback. Avoid small for real-time use.

## Files
- `benchmarks/speech_benchmark.py`
- `benchmarks/speech_results/per_sample.json`
- `benchmarks/speech_results/summary.json`
- `benchmarks/speech_results/summary_filtered.json`
- `benchmarks/speech_results/post_processing_comparison.json`
- `benchmarks/voice_data/manifest.json` + 120 mp3 clips

## Combined test + validation results (120 clips per language per config, 240 runs)
Non-speech/empty clips excluded from usable WER.

| Lang | Config | Runs | Usable n | Mean WER (usable) | Mean RTF (usable) | Mean wall ms | P95 wall ms | Peak RSS MB |
|---|---|---|---|---|---|---|---|---|
| en | base.en | 60 | 15 | 0.473 | 0.508 | 2480 | 3189 | 284 |
| en | small-q5 | 60 | 19 | 0.656 | 1.430 | 7440 | 8503 | 463 |
| hi | base-q5 | 60 | 60 | 1.044 | 0.573 | 3162 | 6478 | 197 |
| hi | small-q5 | 60 | 60 | 0.726 | 1.772 | 9441 | 12816 | 463 |

English still falls short of 30 usable clips (15-19). Hindi reaches 60.

## Hindi output script distribution (120 runs, non-empty)
- Devanagari: 64
- Arabic/Urdu script: 35
- Other/empty: 21
This script mixing is a major contributor to Hindi WER and is not a pure recognition error.

## Implementation added after this benchmark
- `dictate-engine` now has `local_transcribe_cmd()` with opt-in VAD trimming via `DICTATE_VAD_MODEL`. Default is off; it never auto-terminates and never downloads models.
- Tests: `tests/test_vad_off.py` (3 tests). Full suite: 97 passed.

## Updated recommendation
- English: `ggml-base.en.bin` is best on usable clips (WER 0.473 vs 0.656, much faster/lighter). Acceptable for English.
- Hindi: small-q5 has lower nominal WER (0.726) but is slow (RTF 1.77) and 463 MB, and mixes Devanagari/Urdu/other scripts. Not production-ready without a proper Hindi model/script evaluation.
- Do not deploy until English clean set reaches 30+ usable clips and Hindi script behavior is explained.
