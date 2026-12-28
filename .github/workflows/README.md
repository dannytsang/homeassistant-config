# CI/CD Pipeline Documentation

This document explains the GitHub Actions workflows for this Home Assistant configuration repository.

---

## Start Here: What Happens To A Change?

The repository distinguishes between **configuration** (YAML, ESPHome, custom components, and CI support scripts) and **documentation/knowledge** (Markdown guides, diagrams, reviews, and inventories). A pull request is the common review path for both. Deployment is considered only by `push.yml` for eligible non-Markdown pushes to `main` after validation succeeds.

```mermaid
flowchart TD
    Change[Commit or pull request] --> Kind{What changed?}
    Kind -->|Markdown only| Docs[Documentation or knowledge]
    Kind -->|YAML, ESPHome, custom component, or CI support script| Config[Configuration]
    Kind -->|Workflow definition| Workflow[Workflow change]
    Kind -->|Both| Mixed[Mixed change]

    Docs --> PRDocs[PR: YAML lint, Markdown lint, actionlint, beta gate, and advisory dev validation]
    Docs --> MainDocs[Push to main: security scan only; no push.yml deployment]
    Config --> PRConfig[PR: full validation suite; stable HA check runs]
    Config --> MainConfig[Push to main: push.yml validation, then deployment if successful]
    Workflow --> PRWorkflow[PR: lint, actionlint, beta gate, and advisory dev validation; stable normally skipped]
    Workflow --> MainConfig
    Mixed --> PRConfig
    Mixed --> MainConfig
```

### Change Behaviour

| Change type | Pull request | Push to `main` | Home Assistant deployment |
|-------------|--------------|----------------|----------------------------|
| Documentation/knowledge only (`*.md`) | `pull.yml` runs. YAML lint, Markdown lint, actionlint, blocking beta, and advisory dev checks run; the stable Home Assistant check reports **Skipped**. | `push.yml` does not run because its path filter excludes Markdown. `security.yml` still scans the push. | No deployment webhook is sent. |
| Configuration or CI support-script change | `pull.yml` runs. Stable Home Assistant validation runs for YAML, external-integration registry, ESPHome, and `.github/scripts/**` changes; ESPHome validation runs when `esphome/**` changes. | `push.yml` validates the configuration. `metrics.yml` runs for its YAML/ESPHome paths; `security.yml` also runs. | After the reusable validation workflow succeeds, `push.yml` sends the deployment webhook. |
| Workflow definition (`.github/workflows/**`) | `pull.yml` runs YAML/Markdown lint, actionlint, blocking beta, and advisory dev validation. The stable HA check is normally **Skipped** because the PR path filter does not classify workflow definitions as configuration. | `push.yml` runs because `.github/**` is included in its path filter; it runs stable validation and can deploy after success. | Yes after the push workflow's validation succeeds. Review workflow changes especially carefully. |
| Mixed configuration and documentation/knowledge change | Same as configuration change; Markdown lint also checks the documentation. | Same as configuration change. | Yes, after validation succeeds. |

> **Important:** beta is a blocking compatibility gate; dev is advisory. YAML and Markdown lint block on errors while retaining warnings as advisory. actionlint currently publishes findings without blocking the reusable validation workflow.

## Pipeline Diagrams

### Pull Request Validation

```mermaid
flowchart LR
    PR[Pull request opened or updated] --> Detect[Detect changed paths]
    Detect --> Reusable[Reusable validation workflow]
    Reusable --> YAML[YAML lint]
    Reusable --> Markdown[Markdown lint]
    Reusable --> Actionlint[actionlint]
    Reusable --> ESP{ESPHome changed?}
    Reusable --> Stable{Relevant configuration changed?}
    Reusable --> Future[HA beta gate and dev check\ndev advisory]
    ESP -->|Yes| ESPValidate[Validate ESPHome files]
    ESP -->|No| ESPSkipped[Mark ESPHome skipped]
    Stable -->|Yes| Prepare[Install component dependencies\nand prepare disposable config]
    Prepare --> HAStable[HA stable validation]
    Stable -->|No| HASkipped[Mark stable check skipped]
    YAML --> Review[Review checks and merge decision]
    Markdown --> Review
    Actionlint --> Review
    ESPValidate --> Review
    ESPSkipped --> Review
    HAStable --> Review
    HASkipped --> Review
    Future --> Review
```

### Configuration Delivery To Home Assistant

```mermaid
sequenceDiagram
    participant Author
    participant GitHub as GitHub Actions
    participant TS as Tailscale
    participant HA as Home Assistant deployment receiver

    Author->>GitHub: Push eligible configuration change to main
    GitHub->>GitHub: Run reusable validation workflow
    alt Validation succeeds
        GitHub->>TS: Join home network using OAuth credentials
        TS-->>GitHub: Secure connectivity available
        GitHub->>HA: POST authenticated deployment webhook (up to 5 attempts)
        alt Integration enabled and token matches
            HA->>HA: Start Git Pull add-on and wait for it to finish
            HA->>HA: Reload helpers, templates, statistics, scripts, and automations
        else Token does not match
            HA-->>HA: Notify Danny, no pull
        end
    else Validation fails
        GitHub-->>Author: No deployment webhook
    end
```

The workflow proves that the webhook was requested; the pull and reloads are the responsibility of the Home Assistant-side automation. Confirm those steps in its trace and the add-on log after a deployment.

---

## Workflows Overview

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `push.yml` | Push to main, weekly schedule, manual | Validates config and deploys to production HA |
| `pull.yml` | Pull requests | Validates config before merge |
| `_ha-validate.yml` | Called by push/pull | Reusable validation logic (yamllint, ESPHome, HA stable/beta/dev) |
| `security.yml` | Push, PR, weekly Monday | Secret scanning (TruffleHog, Gitleaks), dependency audit of resolved external integrations, and Bandit for CI Python |
| `metrics.yml` | Push, weekly Sunday | Config statistics and health checks |
| `labeler.yml` | Hourly on the upstream default branch at :17 UTC | Reconciles file-based labels on open PRs |
| `ha-release-review.yml` | Daily or manual exact stable Core tag | Produces an advisory upgrade brief and creates or refreshes the exact-version review issue |
| `stale.yml` | Daily | Marks issues labelled `testing` stale after 14 days without activity and closes them 2 days later; pull requests are not affected |

### Home Assistant Core Release Reviews

The [release review workflow](ha-release-review.yml) screens the official Core
release for the exact `YYYY.M.P` tag. Base releases use pinned monthly notes and
changelog sections; patch reviews use their own Core release notes, not the
monthly release or later patches. The issue links the release passages and any
relevant checked-in evidence. Action references must be literal calls in parsed
package automation or script action sequences, not examples in strings. They do
not establish effective inputs or live use, and the external integration
manifest is a CI inventory, not a list of HACS installations.

Gemini gets public release text and allowlisted Home Assistant schema/domain
identifiers with evidence types. It does not get configuration paths, contents,
values, device/entity names, or live state. It selects a disposition and source
lines for each screened candidate. The script validates all references, quotes
the public source as text, and renders conditional checks and optional trials.
Named release panels and changelog groups identify the affected subjects;
incidental mentions in those entries do not imply another integration changed.
Outside these structured sections, the screen offers only bounded statements
of changed behavior for the named subject. Code examples, quotes, headings, and
incidental mentions do not establish relevance. Gemini must cite the complete
offered passage, including directly attached prerequisites or exceptions that
the screen can attribute to the claim, whether the text states the requirement
first or starts by explaining what it applies to. The renderer quotes that same
passage, not neighboring text. If a prerequisite's target is ambiguous or the
complete wording cannot be safely quoted, that item links to the source for a
manual check without suggesting a trial; other findings remain visible.
A documented ESPHome radio receiver loss remains a
conditional pre-upgrade check, not an optional feature or a no-action finding;
the repository does not establish which hardware is in use. The issue links
the full notes for manual review of highlights the screen could not assess;
a missing finding is not a compatibility verdict.
Within a breaking-change panel, separately delimited entries and explicitly
addressed app audiences are reviewed independently. Attribution and reference
definitions are not change evidence. The report cites the complete entry so
a short model selection cannot hide a condition or exception. An integration
hint does not establish use of an app named in the same panel.
An official breaking change naming a verified action remains a linked
pre-upgrade check even if Gemini returns no action. Other breaking changes with
unverified applicability remain linked as unresolved, not counted as no action.
Malformed, incomplete, over-budget or drifting evidence stops publication
rather than producing a truncated review. The screen cannot prove absence or
compatibility; dynamic actions, UI-only entries and live behavior need manual checks.

Only the publisher can write issues. The schedule/manual runs share a workflow
concurrency group. For a release, the publisher scans both open and closed
issues, finds the exact standalone marker in a trusted bot issue in this repo,
and updates only the generated body block. Unchanged content is a no-op. Legacy
body text is retained and the first new brief is appended; comments, title and
open/closed state are not modified. Put notes in comments or outside the
generated block. Ambiguous identity, a concurrently observed change or an
edited generated block stops publication, as does an issue listing with missing
or malformed body data. Avoid editing the issue body while
the publisher runs: GitHub provides no atomic compare-and-swap for issue bodies.

For an authorised local preview, use a Python environment with `PyYAML==6.0.3`
installed, supply `GEMINI_API_KEY` via the approved secret environment, then run
from the repository (read-only `GH_TOKEN` is optional):

```sh
GITHUB_SHA="$(git rev-parse origin/main)" REQUESTED_RELEASE=2026.12.0 \
  python3 -B .github/scripts/ha_release_review.py dry-run
```

`dry-run` makes one Gemini request and prints the advisory brief; it does not
write an Actions packet, create or edit an issue, deploy, or change configuration.

### External Integration Validation

The stable, beta, and dev Home Assistant checks each copy the repository into a
disposable directory, excluding any local `custom_components`, then download
the latest non-prerelease GitHub Release for every domain listed in
`.github/ci/external-integrations.json`. They build the selected Home Assistant
image with those manifest requirements and run `check_config`.

The workflow fails if an integration has no stable release, its archive does
not contain a manifest matching the declared domain, or a dependency cannot
install. The job summary records the resolved releases and each HA channel
uploads that machine-readable release list as an artifact.
It does not validate production credentials, UI config entries, network access,
or physical devices.

## Rebuild Or Move The CI/CD Setup

Use this checklist when recreating the automation in a replacement repository, GitHub organization, Home Assistant host, or Tailscale tailnet. Do not put secret values in this repository.

1. **Create the GitHub repository and default branch.** Keep the workflows, `.github/ci/` registry, `.github/scripts/`, `secrets.yaml.sample`, and ESPHome sample secrets in version control. Manage production custom integrations through HACS. Protect `main` and require the stable Home Assistant check by its exact current name: `Home Assistant Core Stable Configuration Check`.
2. **Configure repository environments and secrets.** Create the `production` environment used by `push.yml`. Add the Tailscale OAuth client ID and secret, the deployment webhook URL, and its authentication token as GitHub Actions secrets. Use the secret names referenced in the [Required Secrets](#required-secrets) table; do not place values in YAML, Markdown, workflow logs, or commits.
3. **Authorize the GitHub runner in Tailscale.** Create an OAuth client allowed to create the workflow's configured tag (`tag:homeassistant-ci`), then grant that tag network access to the Home Assistant deployment receiver. Test from a manual workflow run before relying on automatic delivery.
4. **Create or restore the Home Assistant deployment receiver.** The receiver is the [`Home Assistant CI` automation](../../packages/integrations/git.yaml), which needs the Git Pull add-on with its **Running** sensor enabled, `input_boolean.enable_github_integration`, and `input_text.github_pull_key` set to the same value as `PULL_KEY`. Configure any local configuration check or automatic restart in the add-on options, which are not stored in this repository.
5. **Verify the validation image can load the repository.** Keep `secrets.yaml.sample` current enough for validation and `.github/ci/external-integrations.json` aligned with the production custom integrations used by YAML. Every listed upstream release must contain a manifest for its declared domain. `.github/scripts/prepare-config-for-ci.sh` modifies only the disposable CI checkout.
6. **Test all three paths.** Open a Markdown-only PR, a configuration PR, and a mixed PR. Then use **Actions → Push - Validation → Run workflow** with deployment unchecked to test validation, followed by a deliberate deployment test in the protected environment.
7. **Record environment-specific recovery details privately.** Store deployment URLs, receiver configuration, and Tailscale policy details in the appropriate secrets manager or private runbook—not in this public configuration repository.

### Recovery Decision Flow

```mermaid
flowchart TD
    Problem[CI/CD needs rebuilding or has moved] --> Repo{Workflows and scripts present?}
    Repo -->|No| Restore[Restore .github workflows and scripts from version control]
    Repo -->|Yes| Secrets{Production secrets and environment configured?}
    Restore --> Secrets
    Secrets -->|No| ConfigureSecrets[Create protected environment and add secrets]
    Secrets -->|Yes| Network{Tailscale tag can reach receiver?}
    ConfigureSecrets --> Network
    Network -->|No| Authorize[Fix OAuth tag and tailnet policy]
    Network -->|Yes| Receiver{Receiver pulls and reloads?}
    Authorize --> Receiver
    Receiver -->|No| RestoreReceiver[Restore receiver and add-on options]
    Receiver -->|Yes| Test[Run manual validation, then controlled deployment]
    RestoreReceiver --> Test
    Test --> Healthy[CI/CD restored]
```

---

## Known Issues & Limitations

### Pip Caching

**Status:** ❌ Disabled

**Why:** The custom-integration requirements are generated inside the disposable
Docker build context, so runner-level pip caching does not apply. ESPHome
dependencies are also installed dynamically.

**History:** Removed in commit `0d2395fc` (September 2024) - "Removed cached PIP to fix pipeline build errors"

**Context:** Dependencies are installed dynamically:
- ESPHome: Direct `pip install esphome`
- Custom integrations: Downloaded from the CI registry and installed in the
  disposable Home Assistant image

**Decision:** Do not add Docker-layer caching. Earlier cache use caused CI
pipeline failures, so reliability takes precedence over reducing build time.

**Current Performance:** Home Assistant validation allows 30 minutes for downloading external integrations and building the disposable image; the separate ESPHome job remains capped at 15 minutes.

---

### Device Triggers in CI

**Issue:** Device triggers reference device IDs from the production Home Assistant device registry. In CI, the device registry is empty, causing validation errors:

```
ERROR: Unknown device '7da5565cc39ea45df83d982a085622b6'
```

**Solution:** Device trigger blocks are replaced with dummy time triggers during CI preparation (see `.github/scripts/prepare-config-for-ci.sh`):

```yaml
# Before (production)
triggers:
  - trigger: device
    domain: mqtt
    device_id: 7da5565cc39ea45df83d982a085622b6
    type: action
    subtype: on_press_release

# After (CI)
triggers:
  - trigger: time
    at: "00:00:00"  # Dummy trigger for CI validation
```

**Affected files:** none at present. No package currently uses a device trigger; the replacement stays in place for any added later.

---

### External Custom Integrations

CI retains YAML integration configuration and installs the latest stable release
of each required custom integration from `.github/ci/external-integrations.json`.
It fails rather than removing an integration if an upstream release, manifest,
or Python dependency is unavailable. Device-trigger replacement is still
performed only in the disposable configuration copy.

---

## CI Scripts

### `.github/scripts/install-external-integrations.py`

Downloads the latest stable release for each registry entry, extracts the
manifest-matched integration into the disposable configuration, and generates
the requirement set installed in the corresponding Home Assistant image.

### `.github/actions/prepare-external-ha-config/action.yml`

Shared preparation action used by the stable, beta, and dev validation jobs.
It creates the disposable configuration, injects external integrations, copies
sample secrets, and runs the CI-only preparation script.

### `.github/scripts/prepare-config-for-ci.sh`

Prepares config for CI validation:
1. Creates required directories (`camera/`)
2. Retains installed external integrations for validation
3. Replaces device triggers with dummy time triggers

**Environment variables:**
- `HA_CHANNEL` - Set to `beta` or `dev` for channel-specific handling (defaults to `stable`)

### `.github/scripts/test-prepare-config-for-ci.sh`

Regression fixture for CI preparation. It verifies that a device trigger is
converted only in a disposable config and that an external integration section
is retained. The reusable validation workflow runs it before the HA jobs.

---

## Deployment

### How Deployment Works (push.yml)

After successful validation on push to `main`:

1. **Connect via Tailscale** - Establishes secure connection to home network
   - Uses OAuth secrets: `TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET`
   - Tagged with: `tag:homeassistant-ci`

2. **POST to Webhook** - Triggers Home Assistant to pull changes
   - URL: `DEPLOYMENT_URL` (secret)
   - Auth: `PULL_KEY` (secret)
   - Retries: 5 attempts with 3s delay between

3. **Home Assistant** - The [`Home Assistant CI` automation](../../packages/integrations/git_README.md) checks the token, starts the Git Pull add-on, waits for it to finish, then reloads input helpers, templates, statistics sensors, scripts, and automations. It does not restart Home Assistant or run its own configuration check; those depend on the add-on options, which are not stored here.

---

## Maintenance

### Adding New Custom Components

1. Add its domain and upstream GitHub repository to `.github/ci/external-integrations.json`.
2. Confirm the latest stable release contains a matching manifest and any requirements.
3. If it uses device triggers, CI preparation already replaces those only in the disposable copy.

### Updating Home Assistant Version

1. Treat beta failures as compatibility blockers; monitor dev validation for early warnings
2. Investigate failing custom-integration releases instead of stripping YAML configuration
3. Test with `workflow_dispatch` before merging

### Modifying Validation Logic

Both scripts (`.github/scripts/*.sh`) are called by multiple workflow jobs. Changes apply to:
- `ha-stable` validation
- `ha-future` validation (beta + dev matrix)

---

## Required Secrets

| Secret | Purpose | Used By |
|--------|---------|---------|
| `TS_OAUTH_CLIENT_ID` | Tailscale OAuth client ID | push.yml (deployment) |
| `TS_OAUTH_SECRET` | Tailscale OAuth secret | push.yml (deployment) |
| `DEPLOYMENT_URL` | Home Assistant webhook URL | push.yml (deployment) |
| `PULL_KEY` | Webhook authentication token | push.yml (deployment) |
| `GEMINI_API_KEY` | Gemini API key | ha-release-review.yml |

---

## Troubleshooting

### Validation Fails with "Unknown device" Error
- Device trigger in automation → Already handled by `prepare-config-for-ci.sh`
- Check logs to confirm device trigger replacement worked

### Validation Fails with "Integration not found"
- Confirm the domain and upstream repository in `.github/ci/external-integrations.json`
- Confirm the upstream latest stable release still contains that domain's `manifest.json`

### Custom Component Dependency Install Fails
- Check the downloaded integration manifest and generated requirement set in the workflow logs
- Verify its declared PyPI package/version remains available

### Deployment Not Triggering
- Verify Tailscale connection succeeded
- Check `DEPLOYMENT_URL` and `PULL_KEY` secrets are correct
- Review Home Assistant automation logs for webhook reception

## Operating model

### Pull Request workflow
- `pull.yml` runs validation for pull requests.
- It detects relevant changes first, then calls the reusable validation workflow.
- Home Assistant stable validation is the main blocking configuration check.
- Beta is blocking; dev remains informational.

### Push workflow
- `push.yml` runs on pushes to `main`, weekly schedule, and manual dispatch.
- Pushes to `main` validate first and then may deploy if validation succeeds.
- Scheduled runs are intended as future-compatibility heads-up checks.
- Manual runs allow explicit selection of HA stable validation, ESPHome validation, and deploy.

### Labeler workflow

`labeler.yml` scans open pull requests, including drafts and forks, at :17 UTC
each hour on `dannytsang/homeassistant-config`'s default branch (`main`). It
adds matching labels and removes configured labels that no longer match;
labels outside [the labeler config](../labeler.yml) are left alone. Labels
are eventual, not immediate: GitHub may delay or drop scheduled runs, and a
PR closed before a scan may never be labelled.

The discovery job can only read PRs. The writer can read the trusted config
and update PR labels. No `pull_request_target` exception, PR checkout,
PR-code execution, or extra secret is needed. Create all configured labels
in the repository before relying on the workflow (including
`custom-components` and `frontend`); do not add `issues: write` to let it
create labels during a run.

Run the offline workflow regression from the repository root (requires
PyYAML, Bash, and jq): `python3 -B .github/tests/test_pr_labeler.py`.

### Branch protection / check naming
- Stable required check names should remain unchanged unless branch protection is updated deliberately.
- Prefer present-and-skipped jobs over conditionally absent required checks.

## Future channel validation strategy

Current behaviour:
- `ha-future` runs on PR validation and push validation.
- Beta failures fail the workflow; dev failures remain informational.

Review questions for future changes:
- Should future-channel validation stay on every PR?
- Should it become schedule-only or manual for some change classes?
- Is the compatibility signal worth the runtime cost on routine PRs?

Default guidance:
- keep it as-is unless CI time/noise becomes a real problem
- if changed, document the trade-off explicitly

## Troubleshooting notes

### Missing PR labels

Look for the latest scheduled **PR Labeler** run on `main`, not a per-PR run.
If the workflow stopped running, check whether GitHub disabled it after 60
days of inactivity on the public repository. If it ran but could not apply
a configured label, check that the label exists in the base repository.
Switching to `pull_request` would not fix this: the token on fork PR runs
cannot write labels by default.

### CI prep script effects
- Validation results may reflect CI preparation, not raw repo state
- Check `.github/scripts/prepare-config-for-ci.sh` when integrations or triggers appear to behave differently in CI

### Custom component dependency failures
- Check `.github/scripts/install-external-integrations.py`
- Review the resolved release table and generated requirement install output

### Healthy skipped checks
- Some jobs are designed to succeed with a clear "Skipped" result when work is not relevant
- Prefer present-and-skipped required checks over missing checks

## Summary style guide

When adding or editing workflow summaries:
- use a clear section heading
- state whether the result was Passed, Failed, or Skipped
- explain skipped paths plainly when they are healthy
- prefer operator-facing language over implementation detail
- include a log/run link where helpful

## Dependency pinning strategy

The workflow currently mixes explicit action versions with dynamically installed Python dependencies.

Guidance:
- pin GitHub Actions to known versions and update them deliberately
- treat dynamically installed Python dependencies as a conscious trade-off between freshness and reproducibility
- if a dependency becomes flaky or repeatedly breaks CI, prefer a more explicit/pinned approach for that path
- document the reason when intentionally avoiding caching or pinning changes

## README maintenance

This document has grown through iterative additions. When adding new sections:
- prefer extending existing sections over creating micro-sections
- keep related guidance together (e.g., all troubleshooting in one place)

## Required checks and branch protection

Current required checks (stable):
- Home Assistant Core Stable Configuration Check
- YAML lint
- Markdown lint (remark)
- actionlint (validate workflows)

Advisory checks (informational only):
- Home Assistant dev channel
- ESPHome validate (skipped when not relevant)

Guidance:
- do not rename required checks without updating branch protection
- beta is intentionally not a required merge check; it may fail visibly without preventing a merge
- prefer present-and-skipped jobs over conditionally absent checks
