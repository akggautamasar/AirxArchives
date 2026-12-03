# Poetry collection pipeline

Run `python3 scripts/import_ghalib.py` with Python 3.10+ and Git. The script clones the explicitly CC0 Ghalib web edition at the pinned commit, verifies each catalogue blob SHA, preserves raw Pollen, extracts plain verse blocks, and creates a generated index and coverage report. Complex markup is retained and flagged for review. Catalogue paths are not necessarily distinct poems; variant editions remain separate. The 131 original bilingual lexical entries are draft candidates, not contextual meanings. Missing word meanings and translations are null, never fabricated. Keep editor-reviewed annotations separate from generated data so reruns preserve them.

Source edition: Javeria Masood / Urdu Mehfil, web edition by Saadat. https://github.com/saadatm/ghalib (CC0 content, MIT code). Dictionary candidate: https://kaikki.org/dictionary/Urdu/index.html (Wiktionary-derived, respect CC BY-SA). Platts dictionary: https://dsal.uchicago.edu/dictionaries/platts/ (check digital edition license). Modern copyrighted texts require permission before full-text import.

## Hindi reader and full-corpus enrichment

Run from the repository root with Python 3.10+:

```bash
python3 scripts/enrich_poetry.py --plan
```

This is a no-network, no-cost inventory. To generate draft annotations, configure a model you have already authorized. For a locally running Ollama model compatible with the OpenAI chat-completions API:

```bash
export AIR_POETRY_ENDPOINT=http://127.0.0.1:11434/v1
export AIR_POETRY_MODEL='<installed model name>'
python3 scripts/enrich_poetry.py --limit 10
python3 scripts/enrich_poetry.py --limit 0
python3 scripts/build_site.py
```

An approved remote HTTPS endpoint is optional; set AIR_POETRY_API_KEY only in the process environment. It may incur provider charges. No model is installed or invoked by default. The command --limit 0 attempts every currently eligible unannotated record, not an unconditional guarantee of completion. Successfully validated overlays are saved atomically after each work; reruns skip existing overlays. Invalid responses, ambiguous markup and existing incomplete overlays require review. All generated literary meanings are editorial drafts; exact token alignment does not establish semantic accuracy. Inspect the local changes before committing. Never commit API credentials.

The public reader displays the poem and commentary in Devanagari. Tapping a word shows its Roman reading and Hindi meaning in that line. Existing multilingual data remains in the repository; new annotations no longer need English fields. For uncertain word boundaries the reader does not shift glosses onto nearby words. Add a specific editorial join in `scripts/hindi_reader.py` only after comparing both script readings with the source line. Works without a Hindi draft remain in the source catalogue, clearly labeled.

The reader and enrichment worker share a conservative parser for documented Pollen footnote references and qitah wrappers. Other tags remain unresolved. Original source and footnotes stay intact in the archive. See upstream source implementation: https://github.com/saadatm/ghalib/blob/03fcabc61d8b00dc7415aeaddc009957688e4f8c/pollen.rkt
