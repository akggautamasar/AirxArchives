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
