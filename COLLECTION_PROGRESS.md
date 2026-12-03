# AirArchives collection progress

## 2026-12-02

- 524 imported Ghalib source records: 417 ghazal, 32 rubai, 75 other. Variants are not necessarily distinct works.
- 237 records require markup review. Generated coverage file reflects the older dictionary; current seed has 253 entries, all draft candidates. Reader applies the current dictionary directly.
- Four annotated rubai overlays (113 contextual word occurrences), draft and subject to review. The earlier opening-couplet seed is separate.
- 43 source-linked knowledge entries spanning sections 2–18, including one wording-checked historical translation quotation; other quotation notes are explicitly paraphrases. Editorial review remains pending.
- Five poet profiles, four source-linked only; Ghalib is the sole full local corpus.
- Static website: all sections navigable, individual readers, bilingual explainers, source links, related reading, universal keyword search, local bookmarks and notes, mobile-friendly styles. No account sync, admin panel or semantic search yet.
- Build verification workflow: https://github.com/akggautamasar/AirxArchives/actions/runs/46927402911
- Live deployment not verified. Next: resolve source markup safely; annotate complete ghazals; acquire licensed additional corpora; expand verified quotations and evidence-backed articles; test browser interactions and deployment.

## Poetry-first enrichment update

- Seven fully enriched draft source records: four rubaiyat, two short ghazal records and the 10-couplet Ishq mujh ko nahin ghazal (134 tokens). Total 301 contextual word occurrences across seven records. Full line-by-line Devanagari, Roman Urdu (Hinglish), English and Urdu.
- Default poetry browse filter shows fully enriched drafts; unfinished records remain accessible through All source records. Completion audit generated at /poetry/coverage.json. Completion requires exact source-line alignment, all three language renderings, complete contextual Hindi/English word coverage and both interpretations.
- The Ishq ghazal uses a source-specific extraction that removes a verified footnote marker; raw source remains intact. Translations and contextual meanings remain editorial drafts.
- Extended CI: https://github.com/akggautamasar/AirxArchives/actions/runs/46928527320
- Remaining: enrich the other source records in batches; prioritize ghazals, resolve textual markup and validate meanings. Live deployment not verified.

## Corpus-wide enrichment infrastructure

- Verified in CI: 524 source records, 9 fully enriched drafts (362 contextual word occurrences), 505 unannotated records ready for enrichment and 10 requiring markup review. Conservative recovery of documented footnote/qitah markup reduces the reader's review queue to 10; original generated coverage report still describes the older importer and is not current reader coverage.
- Added scripts/enrich_poetry.py: no-network --plan inventory, optional configured-model enrichment, per-record atomic checkpoints, strict token coverage and source alignment, draft status. No model access was configured or used in this session; no automatic enrichment schedule is enabled. Two new rubaiyat were manually annotated.
- CI initially caught an inline footnote spacing regression; fixed and revalidated. Successful run: https://github.com/akggautamasar/AirxArchives/actions/runs/46929201762
- Remaining 515 records are not fully enriched. See docs/poetry-pipeline.md for commands. Live deployment and semantic translation accuracy still require verification.

## Direct literary enrichment

- Added complete source-edition annotations for Dil-e-Nadaan (144 tokens), Aah Ko Chahiye (141), Koi Ummeed Bar Nahin Aati (123), Na Tha Kuch To Khuda Tha (70), and Dil Hi To Hai Na Sang-o-Khisht (176). Each includes original Urdu, Devanagari, Roman Urdu, line-by-line English, contextual Hindi and English word meanings, and bilingual interpretations. Editorial drafts, not human-reviewed.
- Expected cumulative total: 14 enriched source records and 1,016 contextual word occurrences, subject to latest CI validation. Remaining corpus is not complete. All translations generated directly in chat; no external model or API used.

## Licensed lexical bulk import

- Imported actual corpus-matched Kaikki/English Wiktionary data under CC BY-SA 4.0, with source-page attribution and source digest. 1,887 normalized entries, 2,440 matched source rows. Corpus after conservative markup recovery: 61,484 parsed word occurrences, 6,099 distinct normalized words. Combined seed and open dictionary provide 45,707 English candidate occurrences versus seed alone 33,676. Open dictionary Devanagari spelling candidates cover 40,671 occurrences, Roman candidates 42,591. Neither spelling is a Hindi definition or a verified line transliteration.
- Reused 1,016 earlier contextual glosses as separately identified candidates for 439 distinct words, 301 not previously in the seed. Actual source occurrences preserved; new-context validation pending.
- Reader displays general dictionary suggestions and optional clearly labeled dictionary-based script previews for unfinished poetry; unresolved words remain in Urdu in brackets. Fully enriched draft count remains 14. No new whole-work English translations were imported; third-party modern translations have not been cleared for reuse.
- Urdu Samajh composite dictionary not imported: its Platts digitization source links to CC BY-NC-ND 2.0; avoid incompatible derivatives. Divan-data candidate for future expansion, per-record rights and edition review required. Research reference: Frances Pritchett, A Desertful of Roses (https://franpritchett.com/00ghalib/), no bulk import without permission.
- Import action: https://github.com/akggautamasar/AirxArchives/actions/runs/46931245440 . Latest validation: https://github.com/akggautamasar/AirxArchives/actions/runs/46931537319 . No external AI API used.

## 2026-12-03 — Expanded public release

Build `python3 scripts/build_site.py` and inspect `dist/discovery/manifest.json` for the current numbers. This release adds 20 structural-complete Hindi Ghalib drafts (911 additional contextual word occurrences), 36 requested poet profiles, 12 Ahmad Faraz reading guides with full-text links, and 59 bilingual knowledge entries covering all 17 other shelves. The 524 Ghalib source records include textual variants. 479 are eligible for more enrichment and 10 still need markup review; do not count them as finished or treat a validated draft as a critical edition.

The public frontend does not require a model or database. For the remaining queue, verify a locally available model and run a bounded batch through the operator CLI; review it in Hindi against the pinned text before scaling. No Oracle worker or PostgreSQL server was provisioned for this release. The Git checkout, source media and private reading data stay separate.
