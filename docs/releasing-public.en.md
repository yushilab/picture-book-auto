# Public Release Checklist

> [中文](releasing-public.md)

This working directory may contain private productions alongside the public framework. When creating or updating a public repository, add only the public framework paths:

```text
src/video_studio/
examples/
skills/
docs/
tests/
pyproject.toml
README.md
README.zh-CN.md
LICENSE
.gitignore
.env.example
```

`.gitignore` excludes the existing series, rendered media, audio, images, personal creative notes, unverified music, legacy code, and legacy prompts. It does not delete those files. Before publishing, inspect the result with `git status --ignored`.

Before every release:

1. Confirm that `.env` is not staged and that no real credential has been committed or exposed.
2. Ensure examples contain no real user data, third-party images, fonts, music, complete copyrighted text, or finished productions.
3. Use the MIT license for code only; document a separate licence and source for every bundled asset.
4. From an empty directory, run `video-studio init`, `validate`, and `synthesize --dry-run`.
5. State clearly that the current scope is local production and a local publish package—not automatic platform posting.

For the first public release, create a new GitHub repository and add only this allowlist. Never push historical production directories directly.
