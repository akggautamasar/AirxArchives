# AirArchives
An Archive of Human Thought.

Data-first repository. Phase 1: poetry and literature. Future sections: Great Quotations, Psychology, Philosophy, Logical Fallacies, Mental Models, Cognitive Biases, Great Thinkers, Books & Essays, Thought Experiments, Life & Wisdom, Historical Ideas, Human Behaviour, Paradoxes, Relationships, Intellectual Concepts, Schools of Thought, Socratic Questions.

Store UTF-8 JSON records with stable IDs, original text, Hindi and Roman transliteration, contextual meanings for every word, Hindi interpretation, provenance and review status. The public poetry reader uses Devanagari text and tappable contextual Hindi glosses with Roman readings. Legacy English data stays available in the source records; it is not required for new drafts. Preserve editions and variant readings separately. Only import full texts with verified public-domain or compatible licensing; modern protected works remain link-only unless permission is obtained. AI annotations are drafts until reviewed. Never assume a source site's accessibility is permission.

The Ahmad Faraz collection lists selected ghazals and nazms with original Hindi reading notes, vocabulary and links to complete texts on Rekhta; it does not republish the poems.

Made with ❤️ by Air.

## Build and operate

Python 3.10+, no build dependencies: `python3 scripts/build_site.py`. Serve `dist` locally, or use the configured Vercel deployment. The browser has no account requirement. For architecture, rights, actual coverage and administration see [Architecture](ARCHITECTURE.md), [Data policy](DATA_POLICY.md), [Collection progress](COLLECTION_PROGRESS.md), [Deployment](DEPLOYMENT.md), and [Operator guide](docs/operations.md).
