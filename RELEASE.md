# Releasing Fingerprinted

HACS offers updates from **GitHub releases**: a version only reaches users
once its tag has a published release. Users on HACS see the release notes in
the update dialog.

## Versioning

[Semantic versioning](https://semver.org/), `MAJOR.MINOR.PATCH`:

| Bump | When | Example |
|---|---|---|
| Patch | Bug fixes, translations, docs | `1.0.0` → `1.0.1` |
| Minor | New features that keep existing setups and automations working | `1.0.1` → `1.1.0` |
| Major | Anything users must act on: renamed entities, triggers or actions, removed options, a config migration, a higher minimum HA version | `1.1.0` → `2.0.0` |

The version lives in two places, which must match the tag (without the `v`):

- `custom_components/fingerprinted/manifest.json` → `"version"` (what HA and
  HACS read)
- `pyproject.toml` → `version`

The minimum Home Assistant version is `homeassistant` in `hacs.json`. Raise it
when the integration starts using a newer HA feature, and say so in the
release notes.

## Checklist

1. **Start from an up-to-date `main` with passing checks.**
   ```bash
   git switch main && git pull
   ```
   The [Validate workflow](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml)
   must be green on the commit you release.

2. **Run the checks locally.**
   ```bash
   .venv/bin/ruff check . && .venv/bin/ruff format --check .
   .venv/bin/pytest -q -W error::DeprecationWarning
   ```
   If the Lovelace card source changed, rebuild and commit the output:
   ```bash
   cd lovelace && npm run build && cd ..
   git add lovelace/src custom_components/fingerprinted/www/fingerprinted-card.js
   ```

3. **Try it in the dev instance** (see [DEVELOPMENT.md](DEVELOPMENT.md)):
   setup flow, enrolling a finger, a scan firing the triggers.

4. **Bump the version** in `manifest.json` and `pyproject.toml`, then commit:
   ```bash
   git commit -am "chore: release 1.0.1"
   ```

5. **Push and wait for the checks.**
   ```bash
   git push
   gh run watch -R the8tre/fingerprinted
   ```

6. **Tag the release commit and push the tag.**
   ```bash
   git tag -a v1.0.1 -m "Fingerprinted 1.0.1"
   git push origin v1.0.1
   ```

7. **Publish the GitHub release.**
   ```bash
   gh release create v1.0.1 -R the8tre/fingerprinted \
     --title "Fingerprinted 1.0.1" --generate-notes
   ```
   Edit the notes so they read for users: what changed, and anything they
   must do. For a major version, start with a **Breaking changes** section.
   Use `--prerelease` for betas (`v1.1.0-beta.1`). HACS only offers those to
   users who enabled beta versions for this repository.

## Repository rules

Set on GitHub as rulesets (Settings → Rules → Rulesets):

| Ruleset | Applies to | Rules |
|---|---|---|
| `main` | Default branch | Changes go through a pull request (no approval required, review threads must be resolved, squash or rebase merges only). The `HACS`, `Hassfest` and `Lint and tests` checks must pass on the latest commit. Repository admins can bypass it and push directly. |
| `main: no deletion or force-push` | Default branch | `main` can't be deleted or force-pushed. No bypass. |
| `release tags` | `v*` tags | Tags can be created, but not moved or deleted. No bypass. |

A pushed release tag is therefore final. If a release is broken, don't move
the tag: fix it and release the next patch version.

## Checks

`.github/workflows/validate.yml` runs on every push to `main`, on pull
requests, weekly, and on demand (`gh workflow run validate.yml`):

- **HACS**: the repository meets HACS's requirements (structure, manifest,
  description, topics, brand images).
- **Hassfest**: Home Assistant's own validation of `manifest.json`, strings,
  services and the other integration files.
- **Lint and tests**: `ruff` and the pytest suite.

Dependabot (`.github/dependabot.yml`) opens weekly PRs for GitHub Actions and
the Python test dependencies. They need the same checks to pass before merging.
When `pytest-homeassistant-custom-component` moves to a newer HA version, check
whether the minimum version in `hacs.json` still holds.
