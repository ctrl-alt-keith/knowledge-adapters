# knowledge-adapters

Generic adapters for acquiring knowledge from external sources and normalizing
them into one predictable local artifact layout.

The **Source Acquisition Product Candidate** is the **Semantic Contract
Producer** for the Source Package contract: it owns the bounded acquisition
transaction and shared contract semantics. This repository currently hosts its
primary implementation and the normative
[Source Package Contract](docs/source-package-contract.md). Source adapters are
Runtime Producers: they perform acquisition and emit candidate artifacts or
conforming Source Packages, but they do not approve retention or publication.
An authorized human reviewer makes consequential retention decisions under the
consuming Product's policy.

Google Docs can appear on either side of this boundary. Acquiring a configured
Google Doc as source material is Source Acquisition work. Delivering an
authorized artifact to Google Docs is work of the **Publication Product
Candidate**, not a source-adapter responsibility. This repository hosts that
publication path as a separately invoked `publish` command: acquisition and
bundling never publish, and configuration alone never authorizes publication.
See [Google Docs Publication](docs/google-docs-destination.md).

---

## Choose Your Command Context

This repository supports two different ways to run the CLI:

- **Installed CLI user**: install the published tool and run `knowledge-adapters`
- **Repo-local developer**: clone the repository, run `make` targets, and use `.venv/bin/knowledge-adapters`

Keep those contexts separate when copying commands. Installed-user examples
below use `knowledge-adapters`. Contributor and development examples use
`.venv/bin/knowledge-adapters` plus `make`.

---

## Installed CLI Setup (without cloning)

To install only the CLI, use `pipx` directly from GitHub:

```bash
pipx install git+https://github.com/ctrl-alt-keith/knowledge-adapters.git
knowledge-adapters --help
```

Acquisition and bundling need no provider SDKs. Google Docs publication is an
opt-in `publish` extra, so install it only if you intend to publish:

```bash
pipx install 'knowledge-adapters[publish] @ git+https://github.com/ctrl-alt-keith/knowledge-adapters.git'
```

With a `pipx` install, use `knowledge-adapters` in the installed-user examples
below. The repo-local developer workflow later in this README uses
`.venv/bin/knowledge-adapters` instead.

---

## Installed CLI First Run

Start with the built-in help so the shared flow is visible before you pick an
adapter:

```bash
knowledge-adapters --help
knowledge-adapters local_files --help
knowledge-adapters public_webpage --help
knowledge-adapters public_pdf --help
knowledge-adapters public_replay_acceptance --help
knowledge-adapters source_package verify --help
knowledge-adapters git_repo --help
knowledge-adapters github_metadata --help
knowledge-adapters confluence --help
```

The manifest-backed CLI adapters follow the same high-level shape:

- inspect one source input
- plan markdown artifacts under source-specific paths (for example, `pages/`
  or `issues/`)
- plan `manifest.json` in the selected output directory
- write only when `--dry-run` is not set

Recommended first run: use `--dry-run` to confirm the planned source,
artifact path, and manifest path, then rerun without it.

The [YouTube Source Package producer](docs/youtube-source-package-adapter.md)
is a Python API, not a CLI subcommand. It emits sealed Source Packages rather
than the manifest-backed artifact layout described here.

Manifest-backed adapter commands that write artifacts also support opt-in
artifact cleanup: `local_files`, `public_webpage`, `public_pdf`, `confluence`,
`github_metadata`, and `git_repo`.

- A stale artifact was listed in the prior `manifest.json` but is absent from
  the current run plan. `--prune-stale-artifacts` deletes only those stale
  regular files under the selected `--output-dir`.
- An orphaned artifact is a regular generated markdown file under the adapter's
  generated artifact directories that is not referenced by the current run
  plan. `--prune-orphaned-artifacts` reports these candidates and deletes only
  validated orphan candidates during write mode.

In `--dry-run`, stale pruning reports `would_prune_stale_artifacts`, orphan
pruning reports `orphaned_artifacts` and `would_prune_orphaned_artifacts`, and
nothing is deleted.
Orphan cleanup is intentionally limited to generated markdown artifacts under
the adapter's artifact directories, such as `pages/**/*.md` for page-oriented
adapters and `issues/**/*.md`, `pull_requests/**/*.md`, or `releases/**/*.md`
for `github_metadata`; it never deletes `manifest.json`, directories,
non-markdown files, or files outside those artifact directories.

Minimal local file first run:

```bash
knowledge-adapters local_files \
  --file-path ./notes/today.txt \
  --output-dir ./artifacts \
  --dry-run
```

Use any existing UTF-8 text file for `--file-path`; relative paths resolve from
your current working directory.

This resolves the file path, previews `artifacts/pages/today.md`, previews
`artifacts/manifest.json`, and prints the normalized markdown without writing
files.

`local_files` accepts:

- one existing UTF-8 text file per run
- empty UTF-8 files, which still produce metadata plus an empty `Content`
  section
- directories are not supported

Files that are not valid UTF-8 text, including binary files or files saved with
another encoding, fail fast with guidance to re-save the input as UTF-8.

Public webpage/article first run:

```bash
knowledge-adapters public_webpage \
  --url https://meaningfultech.com/p/the-vibe-coding-illusion-why-faster \
  --output-dir ./artifacts/public-web/meaningfultech-vibe-coding \
  --dry-run
```

This fetches the public HTTP(S) URL, extracts visible text with the Python
standard-library HTML parser, previews the generated candidate markdown, and
does not write files in dry-run mode. Localhost, `.localhost`, `.local`, private,
link-local, multicast, unspecified, reserved, and credential-bearing targets are
rejected before fetch and before each redirect. Raw fetched HTML is held only in
memory.
The output is explicitly unreviewed candidate material; links, images, tables,
comments, and publication metadata may be incomplete. Clearly mechanical page
chrome such as subscription, sign-in, sharing, discussion, footer/legal, and
platform-promotion prompts may be suppressed; article body text remains
unreviewed candidate material. Public webpage outputs
include replay-quality metadata and the same normalized replay classification
shape as public PDFs, so reviewers can distinguish `review-ready` candidates
from `diagnostic-only` extractions while seeing that unreviewed public-source
material remains `unsafe-to-promote`.

Public PDF/report first run:

```bash
knowledge-adapters public_pdf \
  --url https://dora.dev/research/2023/dora-report/2023-dora-accelerate-state-of-devops-report.pdf \
  --output-dir ./artifacts/public-pdf/dora-2023 \
  --dry-run
```

This fetches the public PDF URL, extracts text with `pypdf`, previews candidate
markdown with extraction limitations, and does not write files in dry-run mode.
Both public URL adapters use bounded filename slugs with a URL hash to avoid
overlong filename components for long URL paths.
Localhost, `.localhost`, `.local`, private, link-local, multicast, unspecified,
reserved, and credential-bearing targets are rejected before fetch and before
each redirect.
Raw fetched PDF bytes are held only in memory. PDF layout, tables, figures,
footnotes, headers, reading order, and scanned image-only pages may be incomplete
or missing, so review against the source PDF before retaining any knowledge. The
PDF adapter applies only mechanical replay-noise normalization: it repairs
broken `http://` and `https://` scheme spacing from extraction, joins clearly
split URL path line wraps only when an extracted URL path ends a line with `-`
and the immediately following nonblank line is a standalone URL path fragment,
and suppresses short repeated trailing footer lines when they recur by page
position across a majority of pages. It does not repair ordinary prose
hyphenation, join across blank lines or page boundaries, infer sections, rewrite
prose, retain source PDFs, or auto-promote extracted material. Public PDF
candidate markdown omits the volatile per-run fetch timestamp and stores it in
`manifest.json` instead, so rerunning unchanged extracted content keeps the
reviewable candidate file and its `content_hash` stable; the manifest still
includes run metadata such as `generated_at`. Public PDF outputs also include
descriptive replay-quality metadata in the candidate metadata block and
manifest entry. These fields report
mechanical extraction conditions such as footer suppression counts, URL spacing
normalization counts, URL path line-wrap repair counts, page-count context,
possible layout-artifact line density, and adapter-known extraction warnings.
They also include a normalized replay classification that separates the
candidate's operational state from promotion safety: for example,
`review-ready` can still be paired with `unsafe-to-promote` when public-source
retention review is required, while empty extraction is `diagnostic-only`.
They are informational review aids only: they do not approve the candidate,
authorize retention, promote content, rank documents, or assert semantic
correctness. Footer and page-number noise measurement is documented in
`docs/public-pdf-footer-page-number-noise.md`; those diagnostics characterize
safe-looking repeated footer blocks and risky numeric content shapes without
adding new suppression behavior.

For CAK-15 extraction-quality iteration, use the deterministic sanitized
DORA-derived fixtures in `tests/fixtures/public_pdf/` as the primary feedback
loop. Add or update a fixture for each replay-observed artifact, validate the
normalization and replay-quality metadata in `knowledge-adapters`, and reserve
knowledge-vault replay for milestone or integration validation. See
`docs/public-pdf-dora-regression-fixtures.md` for when full replay validation is
still required.

Known public-source shapes also have a local replay acceptance contract. Run
`knowledge-adapters public_replay_acceptance` as an intentional live milestone
check before returning to knowledge-vault replay; it reports whether DORA 2023,
MeaningfulTech, and DORA ROI 2026 still match expected classification,
reviewability, cleanup, remaining-artifact, limitation, retention, and promotion
blocker ranges. The deterministic fixture-backed contract is documented in
`docs/public-source-replay-acceptance.md`.

Source Package verification:

```bash
knowledge-adapters source_package verify ./source-package
```

This verifies a sealed Source Package directory through the canonical
provider-neutral verifier. It checks the package envelope, `package.sha256`,
manifest compatibility, safe package-relative paths, terminal accounting,
lineage, and artifact integrity without printing provider extensions or
artifact content. The command exits with status 0 only when the package is
verified; rejected or indeterminate packages return nonzero and include bounded
findings.

Git repository first run:

```bash
knowledge-adapters git_repo \
  --repo-url https://github.com/ctrl-alt-keith/ai-workflow-playbook.git \
  --include "docs/**/*.md" \
  --include "README.md" \
  --output-dir ./artifacts/git/ai-workflow-playbook \
  --dry-run
```

This clones or refreshes a Git repository with system Git, applies deterministic
path filtering, previews one markdown artifact per included UTF-8 text file,
and does not write files in dry-run mode. Binary and non-UTF-8 files are skipped
with explicit reporting. Use include filters for first runs; ingesting an entire
repository is usually noisier than reviewing one known documentation or source
surface. When `--ref` names a remote branch, each run uses its freshly fetched
tip. A bare name shared by a tag and branch selects the tag; use
`refs/remotes/origin/<name>` to select that branch. Tracked symbolic links are
skipped; a symbolic link cannot be used as the ingestion subdirectory. Leading
and trailing spaces in tracked file names are preserved in their repository
paths and generated artifact paths.

GitHub metadata first run:

```bash
GITHUB_TOKEN=... knowledge-adapters github_metadata \
  --repo ctrl-alt-keith/knowledge-adapters \
  --token-env GITHUB_TOKEN \
  --resource-type issue \
  --state all \
  --max-items 25 \
  --output-dir ./artifacts/github-metadata/knowledge-adapters-issues \
  --dry-run
```

This fetches issues, pull requests, or releases from one GitHub or GitHub
Enterprise repository and writes workflow metadata under `issues/`,
`pull_requests/`, or `releases/`. Token values are read from the named
environment variable and are never printed. Issue mode filters out pull
requests returned by the issues endpoint; use `--resource-type pull_request` to
capture pull requests and opt into PR comments or review comments when needed.

Recommended Confluence first run:

1. Start with the default `stub` client and `--dry-run` to confirm the resolve
   and write plan before adding credentials or contacting live Confluence.

```bash
knowledge-adapters confluence \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

This resolves page `12345`, previews `artifacts/pages/12345.md` and
`artifacts/manifest.json`, and prints normalized markdown without contacting a
live Confluence instance.

`--target` accepts either a numeric page ID or a full page URL under
`--base-url`. URLs are validated and normalized to canonical `pageId` form for
artifact and manifest reporting.

1. If the dry run looks right, rerun the same command without `--dry-run` to
   write the stub artifact and `manifest.json`.

1. For live Confluence content, keep the same command shape, add
   `--client-mode real` plus auth, and start with another dry run:

- `bearer-env` -> `CONFLUENCE_BEARER_TOKEN`
- `client-cert-env` -> `CONFLUENCE_CLIENT_CERT_FILE` and optional `CONFLUENCE_CLIENT_KEY_FILE`

```bash
CONFLUENCE_BEARER_TOKEN=... knowledge-adapters confluence \
  --client-mode real \
  --auth-method bearer-env \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

If that real-mode dry run looks right, rerun it without `--dry-run` to write
the live-fetched artifact and manifest.

Optional request pacing is available only when you opt in. Use
`--request-delay-ms` to require a minimum delay between live Confluence API
request starts, or `--max-requests-per-second` to cap the request rate. If both
are set, the slower interval wins. The first live request is immediate, and
cache hits do not sleep. Each live Confluence API request has a fixed 30-second
timeout, independent of optional pacing.
Real-mode summaries include a `request_summary` block with live API request
counts, timing, effective request rate, and pacing status.

```bash
CONFLUENCE_BEARER_TOKEN=... knowledge-adapters confluence \
  --client-mode real \
  --auth-method bearer-env \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --request-delay-ms 250 \
  --max-requests-per-second 2
```

## Confluence Authentication Examples

Bearer token via `CONFLUENCE_BEARER_TOKEN`:

```bash
CONFLUENCE_BEARER_TOKEN=example-bearer-token knowledge-adapters confluence \
  --client-mode real \
  --auth-method bearer-env \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

Client certificate auth with a separate key:

```bash
knowledge-adapters confluence \
  --client-mode real \
  --auth-method client-cert-env \
  --client-cert-file ./certs/confluence-client.crt \
  --client-key-file ./certs/confluence-client.key \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

Optional custom CA bundle:

```bash
knowledge-adapters confluence \
  --client-mode real \
  --auth-method bearer-env \
  --ca-bundle ./certs/internal-ca.pem \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

The same settings work in `runs.yaml`:

```yaml
runs:
  - name: docs-home-bearer
    type: confluence
    base_url: https://example.com/wiki
    target: "12345"
    output_dir: ./artifacts/confluence/docs-home-bearer
    client_mode: real
    auth_method: bearer-env
    request_delay_ms: 250
    max_requests_per_second: 2
    dry_run: true

  - name: docs-home-mtls
    type: confluence
    base_url: https://example.com/wiki
    target: "12345"
    output_dir: ./artifacts/confluence/docs-home-mtls
    client_mode: real
    auth_method: client-cert-env
    client_cert_file: ./certs/confluence-client.crt
    client_key_file: ./certs/confluence-client.key
    ca_bundle: ./certs/internal-ca.pem
    dry_run: true
```

- `auth_method` selects the adapter auth strategy for real Confluence runs.
- The default remains `bearer-env`; existing CLI commands and `runs.yaml`
  entries do not need migration.
- `bearer-env` reads `CONFLUENCE_BEARER_TOKEN`.
- Omit `ca_bundle` to fall back to `REQUESTS_CA_BUNDLE` or `SSL_CERT_FILE`.
- Omit `client_cert_file` and `client_key_file` to fall back to
  `CONFLUENCE_CLIENT_CERT_FILE` and `CONFLUENCE_CLIENT_KEY_FILE`.
- Explicit CLI flags or `runs.yaml` values override those env fallbacks.

Manifest-backed adapter dry runs and write runs may report `write` or `skip`
for planned artifacts when existing outputs already match the planned content.
`local_files` always plans one write.

## Run Multiple Sources from One Config File

For sequential multi-source refreshes, copy the committed example config and
edit the local working file:

```bash
cp runs.example.yaml runs.yaml
```

Update `runs.yaml` with the sources and output directories you want, then run:

```bash
knowledge-adapters run runs.yaml
```

The config uses a top-level `runs:` list. Each run includes a `name`, a `type`,
adapter-specific inputs such as `base_url`/`target` or `file_path`, and its own
`output_dir`. `runs.example.yaml` is committed for reference, while `runs.yaml`
is gitignored for local use.

To test an entire config-driven run without editing `runs.yaml`, pass
`--dry-run` to the top-level `run` command:

```bash
knowledge-adapters run runs.yaml --dry-run
```

This temporarily appends `--dry-run` to every configured adapter run that
supports dry-run mode. It does not modify or persist `runs.yaml`, and it
overrides per-run `dry_run:` settings only for that invocation.

To enable artifact cleanup in config-driven refreshes, set per-run cleanup keys
on each manifest-backed adapter run that should report or prune. There are no
top-level global cleanup settings for `knowledge-adapters run`; cleanup remains
opt-in per run.

```yaml
runs:
  - name: repo-docs
    type: git_repo
    repo_url: https://github.com/example/project.git
    output_dir: ./artifacts/git/repo-docs
    prune_stale_artifacts: true
    prune_orphaned_artifacts: true
```

Use `prune_orphaned_artifacts: true` to report orphaned generated markdown
candidates in the adapter's artifact directories and delete validated orphan
candidates during write mode. Top-level `knowledge-adapters run --dry-run`
previews that cleanup as
`would_prune_orphaned_artifacts` reporting and deletes nothing.

To keep a lightweight human-readable record of a config-driven execution, pass
`--report-output`:

```bash
knowledge-adapters run runs.yaml --report-output ./artifacts/run-report.md
```

The report is Markdown and includes the selected runs, per-run success or
failure status, write/skip counts, and failure classification details when an
adapter exposes them.

### Bundle Usage

Bundle one or more existing adapter outputs directly:

```bash
knowledge-adapters bundle ./artifacts/confluence/docs-home --output ./bundle.md
```

Render a named bundle from `runs.yaml`:

```bash
knowledge-adapters bundle --config ./runs.yaml --bundle review-pack
```

Render every configured bundle in `runs.yaml`, in config order:

```bash
knowledge-adapters bundle --config ./runs.yaml
```

Use `runs.yaml` for repeatable workflows. In config mode, each bundle's own
settings and output path are authoritative; `--bundle` selects only one
configured bundle. Configured bundles run in order and stop at the first
rendering failure. Duplicate configured output paths and output paths that are
directories are rejected before rendering starts. `--stale-mode
include|exclude|flag` controls direct bundle rendering; configured bundles use
their configured stale handling. See `runs.example.yaml` for fuller bundle and
named-bundle examples.

### Explicit Google Docs publication

Publication configuration may share `runs.yaml`, but `run` and `bundle` never
publish. Create the bundle first, then deliberately select one publish entry:

```bash
knowledge-adapters publish --config ./runs.yaml --publish review-pack-doc
```

Use `--dry-run` to validate the selected local bundle and print a receipt with
no Google API call. A configured `title` takes precedence; without one, the
document title is derived from the bundle filename without its final extension.
Publication creates a new Google Doc and inserts the bundle as readable plain
text; it does not update documents, share content, manage permissions, or
synchronize in the background.

This command needs the optional `publish` extra (`pip install
'knowledge-adapters[publish]'`). Without it, `--dry-run` still validates the
selected bundle locally, and a real publish stops with installation guidance
instead of a partial attempt.

By default Google Application Default Credentials are used. For a desktop user
flow, configure both `oauth_client_file` and `oauth_token_file` in the selected
publish entry. The token is persisted atomically with owner-only permissions.
Docs scope is always requested; Drive file scope is added only when `folder_id`
is configured. Do not put either credential file in the repository.

---

## Repo-Local Development Setup

These steps are for contributors working from a local clone of this repository.
If you only want to use the CLI, stay in the installed-user sections above and
skip the developer setup below.

Use `uv` for the fastest local setup. A standard `pip` workflow is also supported.

### Using uv (recommended)

```bash
uv venv
source .venv/bin/activate
uv pip install -e .[dev]
```

### Using pip (fallback)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

---

## Repo-Local Developer Quickstart

```bash
git clone <repo>
cd <repo>

make check-env
make dev
make check
```

`make check-env` verifies only the local prerequisites for development. It
reports the interpreter the bootstrap selected: the first one satisfying this
project's `requires-python`, which is not necessarily whatever `python3` points
at. Set `PYTHON_BIN=/path/to/python3.13` to choose one explicitly; an explicit
choice is validated rather than silently replaced. That holds when `.venv`
already exists too: if it was built from a different interpreter, the bootstrap
stops and tells you to `make clean` rather than quietly installing into the
environment you did not ask for. GitHub authentication is not required to create
the virtualenv, install dependencies, or run local validation.

If a previous bootstrap failed partway, `.venv` can exist without a complete
install. The environment is only considered ready once its install finishes, so
the next `make dev` completes it in place when its interpreter is still
suitable, and otherwise tells you to run `make clean` first. A completed install
is re-checked the same way, so an environment that was later removed in part, or
whose base interpreter disappeared from under it, is rejected with the same
guidance rather than being treated as ready. That check covers the tools these
`make` targets invoke, so a stamp cannot outlive the install it describes; it
does not inspect package versions or site-packages, and never reinstalls to
find out.

After `make dev`, the repo-local CLI entrypoint for this checkout is:

```bash
.venv/bin/knowledge-adapters
```

## Integration Tests

Use `make test` for the pytest-backed test suite, or `make check` for the full
repository validation path. Marker-specific pytest slices are implementation
details for focused debugging, not the completion validation path.

These integration tests start [`tools/confluence_stub/app.py`](./tools/confluence_stub/app.py)
locally with `uvicorn`, talk only to `localhost`, and use committed stub data
from [`tools/confluence_stub/data/pages.json`](./tools/confluence_stub/data/pages.json)
so the responses stay deterministic and do not require real Confluence
credentials.

Common commands:

```bash
make check-env      # verify local development prerequisites
make check-gh-env   # verify GitHub CLI install + auth for PR/release workflows
make test
make smoke
make lint
make fix
make format
make typecheck
```

Run `make check-gh-env` before GitHub-dependent workflows such as opening pull
requests or performing release steps that require an authenticated `gh`
session.

---

## Purpose

This repository is a public-by-design workspace for building source adapters that:

- fetch knowledge from messy or structured systems
- normalize the result into a predictable local format
- keep source-specific logic separate from downstream processing
- avoid embedding environment-specific details in the codebase

The repository began with **Confluence** and **local file** adapters and now
also supports bounded public-source, repository, GitHub metadata, and YouTube
acquisition flows. It remains intentionally scoped for additional adapters over
time.

---

## Design Goals

- **Public-safe by default**
  - no committed secrets
  - no environment-specific URLs, tokens, or internal identifiers
  - no source content checked into the repo unless it is synthetic or sanitized

- **Adapter-oriented**
  - each source gets its own adapter
  - shared patterns live in common docs or utilities only when they are proven reusable

- **Runtime-injected configuration**
  - source URL, auth method, target page, and output location are supplied at runtime
  - work-specific details stay outside the repo

- **Normalized outputs**
  - adapters produce stable local artifacts in a common shape
  - downstream tooling should not need to understand source-specific APIs

- **Incremental and testable**
  - start with one adapter and one clean contract
  - prioritize small, reversible changes over broad abstractions

---

## Current Scope

### Implemented

- `local_files`, `public_webpage`, and `public_pdf` adapters for local and
  public-source candidate artifacts
- `git_repo` and `github_metadata` adapters for repository files and GitHub
  issues, pull requests, and releases
- Confluence single-page and tree flows with default stub and opt-in real
  clients, incremental sync, pacing, and cache controls
- The `youtube` Source Package producer for explicit video and bounded playlist
  acquisition, with deterministic caption selection and normalization
- Source Package verification, deterministic bundle rendering, config-driven
  multi-source runs, and replay-acceptance diagnostics
- Explicit, operator-selected Google Docs publication through `publish`; source
  acquisition, runs, and bundling never publish
- CI through the repository `make check` target and contract-focused tests

---

## Out of Scope for Initial MVP

- embeddings or vector databases
- search or retrieval UX
- notebook publishing
- cloud document sharing, permission management, updates, or background sync
  (the explicit `publish` command creates a new Google Doc and stops there)
- browser automation
- handling every Confluence macro or attachment type perfectly

---

## Security Model

This repository contains only generic tooling, abstractions, and documentation.

**Never commit:**

- secrets
- tokens
- cookies
- internal URLs
- source content from private systems
- environment-specific config files

**Instead:**

- inject credentials via environment variables, CLI args, or local-only config
- keep local config and token storage outside the repo
- use synthetic or sanitized fixtures for tests

---

## Workflow

1. Define the adapter contract
2. Implement one adapter in a narrow, testable way
3. Normalize source content into stable local artifacts
4. Add tests and automation around the contract
5. Expand only after shared patterns become clear

For the Product Candidate boundary around acquisition artifacts, manifests,
diagnostics, and downstream handoff, see
[`docs/chain-of-custody.md`](docs/chain-of-custody.md).

---

## Repository Layout

```text
knowledge-adapters/
├── README.md
├── CONTRIBUTING.md
├── AGENTS.md
├── docs/
│   ├── vision.md
│   ├── adapter-spec.md
│   ├── chain-of-custody.md
│   └── codex-workflow.md
├── adapters/
│   └── confluence/
│       └── README.md
├── src/
│   └── knowledge_adapters/
├── tests/
└── .gitignore
```

## Confluence Status

The Confluence adapter supports a default stub client for safe local planning
and an opt-in real client for live fetches.

### Implemented in the default CLI

- resolves a numeric page ID or full Confluence page URL into a canonical page ID
- accepts `--base-url`, `--client-mode`, `--auth-method`, `--output-dir`,
  `--dry-run`, `--tree`, and `--max-depth`
- generates stub page content for the resolved page without contacting a live
  Confluence instance
- supports an opt-in real client path with `--client-mode real` for
  contract-tested live page fetches and tree traversal using `bearer-env` or
  `client-cert-env` auth
- normalizes that stub content into markdown and writes `pages/<canonical_id>.md`
- writes `manifest.json` for normal runs
- supports dry-run output and manifest-based skip logic for the resolved page

The recursive traversal doc describes the implemented bounds. The incremental
sync doc records the original v1 design; current skip behavior is summarized
below. See
[`docs/confluence-recursive-fetch.md`](docs/confluence-recursive-fetch.md) and
[`docs/confluence-incremental-sync.md`](docs/confluence-incremental-sync.md) for
details and the original design.

## Examples

### Installed CLI Examples

These examples assume you installed the tool with `pipx` and are running the
global `knowledge-adapters` command.

Start with a dry run for the local files adapter:

```bash
knowledge-adapters local_files \
  --file-path ./notes/today.txt \
  --output-dir ./artifacts \
  --dry-run
```

`--file-path` should point to one existing UTF-8 text file. Relative paths
resolve from the current working directory, and directories are not supported.

Write the same local file artifact after reviewing the plan:

```bash
knowledge-adapters local_files \
  --file-path ./notes/today.txt \
  --output-dir ./artifacts
```

Start with a dry run for the default Confluence adapter:

```bash
knowledge-adapters confluence \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

Out of the box, this resolves page `12345`, generates stub content for that
page, previews `pages/12345.md`, previews `manifest.json`, and does not contact
a live Confluence instance.

Full page URL targets are also accepted under `--base-url` and are normalized to
canonical `pageId` form for artifact and manifest reporting.

Write the same Confluence artifact after reviewing the plan:

```bash
knowledge-adapters confluence \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts
```

Run the opt-in real Confluence client for a single resolved page:

```bash
CONFLUENCE_BEARER_TOKEN=... knowledge-adapters confluence \
  --client-mode real \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts
```

### Repo-Local Developer Examples

These examples assume you cloned the repository, ran `make dev`, and are using
the local virtual environment entrypoint.

Start with a dry run for the default Confluence adapter:

```bash
.venv/bin/knowledge-adapters confluence \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts \
  --dry-run
```

Out of the box, this resolves page `12345`, generates stub content for that
page, previews `pages/12345.md`, previews `manifest.json`, and does not contact
a live Confluence instance.

Full page URL targets are also accepted under `--base-url` and are normalized to
canonical `pageId` form for artifact and manifest reporting.

Write the same Confluence artifact after reviewing the plan:

```bash
.venv/bin/knowledge-adapters confluence \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts
```

Run the opt-in real Confluence client for a single resolved page:

```bash
CONFLUENCE_BEARER_TOKEN=... .venv/bin/knowledge-adapters confluence \
  --client-mode real \
  --base-url https://example.com/wiki \
  --target 12345 \
  --output-dir ./artifacts
```

In v1, `--client-mode real` supports both single-page fetches and real breadth-first
tree traversal with `--tree` and `--max-depth`, using `bearer-env` auth and
optional client certificates or `client-cert-env` auth. This opt-in path is
contract-tested, but not fully live-validated across Confluence environments.

For slower real-mode runs, add `--request-delay-ms` or
`--max-requests-per-second`. When both are present, the CLI uses whichever option
produces the longer interval between live Confluence API request starts.

For certificate-based auth, set `CONFLUENCE_CLIENT_CERT_FILE` to a combined PEM
file, or set `CONFLUENCE_CLIENT_CERT_FILE` plus `CONFLUENCE_CLIENT_KEY_FILE` for
split cert/key files.
This v1 path is intentionally minimal: passphrase-protected keys, broader auth
combinations, and live certificate validation are out of scope for `make check`.

In both `stub` and `real` modes, the CLI keeps the same resolve, plan, action,
and summary shape. The dry run prints the planned artifact path and normalized
markdown. If an existing `manifest.json` entry and on-disk artifact already
match the resolved page, the Confluence CLI reports `would skip` instead of
`would write`.

The Confluence CLI also includes tree-mode and incremental-sync plumbing. The
default stub client still does not discover child pages, so out-of-the-box stub
tree runs yield only the resolved root page. In `--client-mode real`, the CLI
can traverse real child pages breadth-first up to `--max-depth`.

### Traversal Cache Behavior

Traversal cache is opt-in with `--tree-cache-dir` or `tree_cache_dir`.
Cached listings are reused without freshness validation.
Clear or change the cache directory when tree structure changes.

> Traversal cache entries are operator-managed. Clear or change the cache
> directory when pages are added, removed, or reorganized.

Confluence incremental skip eligibility uses the existing `manifest.json`,
on-disk file existence, and source change metadata. A page is skipped only when:

- `canonical_id` matches a prior manifest entry
- `output_path` matches the current deterministic path such as `pages/12345.md`
- that file still exists on disk
- the first comparable source change field (`page_version`, then
  `last_modified`) matches its prior manifest value

If any check fails, or usable source change metadata is missing, the page is
treated as a write. Skipped pages still appear in dry-run output. With the
default client, this behavior applies to the resolved root-page artifact only.

Incremental sync is artifact-based within the chosen output directory, not
target-based. Reusing an output directory for a different target is allowed, but
overlapping canonical page IDs may still be skipped when the manifest, on-disk
artifact, and source change metadata match.

During a normal write run, the tool also writes exactly one
`manifest.json` file in the output directory. With the default single-page
client, the manifest describes the resolved page artifact written by that run.

Example shape from the default single-page Confluence client:

```json
{
  "generated_at": "2026-04-18T12:34:56Z",
  "files": [
    {
      "canonical_id": "12345",
      "source_url": "https://example.com/wiki/pages/viewpage.action?pageId=12345",
      "output_path": "pages/12345.md",
      "title": "stub-page-12345"
    }
  ]
}
```

For scaffolded tree-mode runs, the manifest keeps the same per-file entries and
adds only minimal root-run context:

```json
{
  "generated_at": "2026-04-18T12:34:56Z",
  "root_page_id": "12345",
  "max_depth": 2,
  "files": [
    {
      "canonical_id": "12345",
      "source_url": "https://example.com/wiki/pages/viewpage.action?pageId=12345",
      "output_path": "pages/12345.md",
      "title": "stub-page-12345"
    }
  ]
}
```

With the default stub client, tree mode still produces only the resolved root
page unless you replace or monkeypatch the client in tests or other integration
code. `title` is included only when it is already available as part of the
current run. In `--dry-run` mode, the tool does not create or update
`manifest.json`, and it does not create directories for the manifest.

> AI-generated. Human-verified. Occasionally argued about.
