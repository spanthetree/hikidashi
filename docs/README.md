# Hikidashi documentation

[Back to the README](../README.md)

## Setting up

- **[FAQ](faq.md)**: passwords, what leaves your machine, hardware, languages
- **[Installing](install.md)**: your Instagram export, Docker or uv, importing,
  updating
- **[Installing on Unraid](install-unraid.md)** and
  **[on TrueNAS SCALE](install-truenas.md)**: the templates and the YAML,
  first run, a GPU, backing up, troubleshooting
- **[Remote workers](remote-workers.md)**: a GPU desktop doing the heavy work
  for an always-on server
- **[Configuration](configuration.md)**: every setting and its default
- **[Accounts and access](accounts.md)**: a library each, sign-in proxies, API
  tokens, HTTPS

## Using it

- **[Using Hikidashi](using.md)**: search and filters, adding a reel from your
  phone, a reel, recipes and the shopping list, places and the map, AI
  assistants, the pipeline page
- **[Exports](export.md)**: recipes for Mealie, Tandoor and Paprika, the
  library as an Obsidian vault, JSON and CSV
- **[Tags](tags.md)**: the categories, and where each reel's tag comes from

## How it works

- **[The pipeline](pipeline.md)**: each stage in depth, the export format,
  hardware profiles
- **[Search](search.md)**: how search ranks results, and how its quality is
  measured
- **[Evals by release](eval.md)**: search and tagging scored on the demo
  library at every release, and how CI guards them
- **[Architecture](architecture.md)**: the components, images, data model,
  storage and security boundaries
- **[Operation](operation.md)**: a reel's lifecycle, the worker loop, the
  remote protocol, a search and a signed-in request, with diagrams;
  monitoring (metrics, health checks) and sending the log to syslog or Loki
- **[Design notes](design.md)**: principles and project layout
- **[Decision records](adr/README.md)**: why it is built this way, one record
  per decision

## Working on it

- **[Contributing](../CONTRIBUTING.md)**: how to help, and what a pull request
  needs
- **[Development](development.md)**: running from source, the web app,
  translations, recording the demo
- **[Testing](testing.md)**: unit, property and browser tests, coverage, lint
  and types
- **[Third-party software](../THIRD_PARTY.md)**: the models, programs and
  services Hikidashi uses, and their licenses
