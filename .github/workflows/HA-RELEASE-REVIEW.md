# Home Assistant Core release reviews

This workflow creates a public advisory issue per stable Home Assistant Core tag.
It does not update HA, access the HA instance, or approve an upgrade.

## Set up Gemini

1. In [Google AI Studio](https://aistudio.google.com/apikey), create or select a Gemini API project. Create a key for that project and restrict it to the Gemini API where available.
2. In this repository, go to **Settings → Secrets and variables → Actions → Secrets** and add the repository secret `GEMINI_API_KEY`. Do not paste the key into issues, workflow inputs, or files.
3. Enable GitHub Issues and Actions. Repository or organisation policy must allow the per-job `GITHUB_TOKEN` permissions in the workflow. The analysis job uses read-only contents, issues and Actions permissions; the publisher uses `contents: read` and `issues: write` and receives no Gemini key. No PAT or production environment credentials are required.

The model is `gemini-3.1-flash-lite`. **Free usage is not guaranteed:** charges depend on the Google project linked to the key and the model used. The workflow does not check the project's billing tier. Check Google's [model pricing](https://ai.google.dev/gemini-api/docs/pricing), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), and regional availability before enabling it. The workflow makes at most one generate request per run, after collecting the required sources. It makes none when no release passage offers a choice between dispositions, which is the usual case for patch releases; those reviews are published without Gemini and say so, and do not need a working key. It does not retry Gemini, automatically switch models, enable billing, or fall back to paid service.

## Run and interpret it

- **Automatic:** Daily at 08:37 UTC, GitHub checks the official latest stable Core release. A scheduled run may be delayed or disabled by GitHub inactivity policies. The schedule checks the current latest release, not every release since the previous run.
- **Manual:** Open **Actions → Home Assistant Core release review → Run workflow**, select `main`, and leave `release` blank for latest or supply an exact stable tag such as `2026.12.0`. Prereleases, drafts and unknown tags are rejected. Use manual runs for missed releases.
- Runs share one concurrency group. An existing workflow-created issue with the version marker, even if closed, skips review and publishing. It is never edited or reopened. Preserve the hidden `ha-core-release-review` marker when editing an issue. Deleting an issue or stripping its marker allows recreation.

The review uses the official stable tag and publication date, and links the monthly notes and full changelog pinned to a website repository revision. A `.0` review uses the initial monthly sections and excludes later patch sections. For a patch review, only the GitHub release notes for that exact tag can support findings; the monthly sources are linked for human context only. The review derives selected integration identifiers from the pinned public config commit and its CI external-integration manifest. This is a conservative inventory, not a parser of every automation, package, association or runtime config entry. Update the identifier allowlists with a privacy review when coverage needs to change; an unknown CI external-integration domain stops the workflow.

**Public data only:** Google receives the public official notes and filtered integration identifiers, not repository YAML values, secrets, entity IDs, raw config paths, external manifest URLs, logs, or live details. Review Google's [terms for unpaid services](https://ai.google.dev/gemini-api/terms) before enabling. The issue contains a fixed template, approved identifiers and source links, not raw notes or model prose. Validated evidence references can still be irrelevant or miss important changes. Read the official sources yourself. Only an exact-commit successful stable CI job with a verified completion timestamp is cited; it does not prove the reviewed Core version. UI, HACS, live configuration and upgrade behaviour remain unverified.

## Failures and recovery

- A missing key, quota or API errors, invalid model output, unavailable/incomplete official evidence, and an unreadable issue listing stop the run without a new issue. Headings alone are not release evidence. If the upstream source layout changes, review the parser and its offline fixtures rather than supplying unofficial replacement notes. Both exact Content-Length and complete chunked HTTP responses are supported; truncated, partial, or ambiguously framed responses stop before parsing. Source-size limits fail closed instead of clipping. Inspect the named failing step; error logs do not include credentials or API response bodies.
- Before calling Gemini, the analysis step finds each integration named in each official section, using case-insensitive, whole-term matches on the filtered identifier, its space-separated form, or an allowed alias. Every section remains in the prompt; each eligible match reference is bound to one integration and that exact section. The fixed schema asks for up to 24 `[match reference, category]` rows. Analysis requires an in-range JSON integer for each reference, rejects duplicates and invalid categories, and rechecks that each cited section names the integration. The publication packet retains canonical identifiers and source locations. A lexical match makes evidence eligible for review, not proof of relevance or impact. Logs use fixed reasons and the finding's 1-based position where applicable. An invalid batch stops without a publication packet; it is never clipped or reported as an empty review.
- On Gemini HTTP 400, the log may include the fixed label `API_KEY_INVALID` (the key is invalid or expired; create a new one and update the `GEMINI_API_KEY` secret), `INVALID_ARGUMENT` (check the request and schema) or `FAILED_PRECONDITION` (check project and regional eligibility). These labels classify the error; they do not establish its exact cause. Unrecognized, incomplete or oversized error envelopes produce only `Gemini: HTTP 400`. No provider messages or error details are logged.
- On HTTP 429, check the project's rate limits and wait for quota to reset. Do not attach billing as a workaround. For HTTP 401/403, check key restrictions, repository policy and the read/write distinction between the jobs. Re-run from `main` once the underlying problem is resolved.
- On an ambiguous write or readback failure, check existing public issues first: GitHub may have created the issue. Re-run the same tag only after checking. The publisher lists issues in both states again before posting. It stops if the safe pagination limit is reached or a matching marker has unverifiable authorship or bot issue identity. Inspect the marked issue before retrying; do not strip a genuine review marker.
- To stop reviews, disable **this workflow** in GitHub Actions. This does not remove existing issues or change the existing validation/deploy workflow. Before publishing any source change, coordinate with the repository owner: the existing `Push - Validation` workflow matches `.github/**` and a successful `main` push can trigger the production webhook. This review workflow is not that deployment workflow and does not provide a no-deploy publication mechanism.

## Offline verification

```sh
python3 -B -m unittest discover -s .github/tests -p test_ha_release_review.py -v
actionlint .github/workflows/ha-release-review.yml
```

Tests use synthetic responses only. They do not call Gemini, post issues, or access HA.
