# Deployment

## Public site

Import this repository into Vercel. Framework preset is **Other**, build command is `python3 scripts/build_site.py`, and output directory is `dist`; these are already declared in `vercel.json`. No public environment variables are needed. Make sure Vercel targets the intended production branch, currently `main`. Confirm public URLs and the manifest after deploy.

```sh
python3 scripts/build_site.py
python3 scripts/test_hindi_reader.py
python3 tests/test_release.py
python3 -m unittest discover -s ops
python3 ops/admin.py validate
```

Serve locally: `python3 -m http.server --directory dist 8000`. For rollback, use the previous verified Vercel deployment or revert the relevant commit without force-pushing.

## Private operations

Use [the operator guide](docs/operations.md) to set up a trusted checkout and local model only when available and authorized. An optional constrained Linux systemd unit is supplied. Use [the PostgreSQL guide](docs/postgres.md) for the separate catalogue read model. The private worker and PostgreSQL are not dependencies of Vercel and are not deployed by changing `main`.

Never expose the local operator database, private job logs or model endpoint through a public route. Keep browser exports private if they include notes or highlights.
