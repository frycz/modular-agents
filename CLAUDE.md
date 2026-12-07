# Publishing to PyPI

The package is published by hand with twine. PyPI shows the README that was packaged with a release, so a README change reaches PyPI only with a new version. A published version can never be replaced or reused.

Uploading is permanent, so get the human's explicit go-ahead before step 6.

1. Check `README.md` for links that work on GitHub only. PyPI does not resolve relative links, so every link must be a full `https://` URL.
2. Bump the version with `uv version --bump patch` (or `minor`). It changes `pyproject.toml` and `uv.lock` together.
3. Run the tests with `uv run pytest`.
4. Build with `uv build`. Older versions stay in `dist/`, which is not tracked by git.
5. Check that the README renders with `uvx twine check dist/modular_agents-<version>*`.
6. Upload only the new version with `uvx twine upload --non-interactive dist/modular_agents-<version>*`. Twine reads the credentials from `~/.pypirc`.
7. Confirm the new version at `https://pypi.org/project/modular-agents/`.

After the upload, `README.md`, `pyproject.toml` and `uv.lock` are uncommitted. The human commits and pushes them.

Do not push a `v<version>` tag for a version that was uploaded by hand. `.github/workflows/release.yml` publishes on such a tag, and the upload of an existing version fails.
