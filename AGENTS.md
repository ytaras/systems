# Agent guide

- Use Devbox for system tools and uv for Python dependencies; keep both lockfiles updated.
- Preserve the model syntax, simulation behavior and four `systems-*` CLI commands.
- For parser or model changes, read `docs/spec.md` and relevant `docs/adr/` decisions; add a regression test in `tests/`.
- Keep notebook examples working when changing libraries or public APIs.
- Before finishing, run `devbox run check`, including the full `test` suite: unit tests, valid examples and notebook execution/rendering. Report any checks you could not run.
