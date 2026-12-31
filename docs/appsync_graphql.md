# CartoScope's AppSync API: rules for this repository

CartoScope keeps saved Bookmarks in an AppSync GraphQL API. ROI statistics and enrichment are computed in the
browser from pmtiles, so the API matters here only for keeping work: saving and reading Bookmarks. ROI uploads,
renames and deletes are page state until a Bookmark is saved.

What this repository does with the API:

- **Read a saved Bookmark**: implemented in `cartoagent_lite/appsync.py` and described in
  `docs/appsync_findings.md`.
- **Save, rename or delete a Bookmark**: not implemented. These need a signed-in CartoScope user; saves stay in
  the user's browser.

## Rules

- **No secrets or tenant ids in the repository.** The endpoint, the identity pool id, keys and tokens never go
  into a tracked file. They live in environment variables or in the untracked `local/` folder (gitignored).
- **CartoScope belongs to its maintainers.** Tests write only to throwaway Bookmarks and to one's own session.
  Before any API operation is offered as a routine tool, agree it with the CartoScope maintainers: the API is
  theirs and can change without notice.
- **Every API operation has a browser fallback**, named in its docstring, since the API is not documented.

## Before an operation becomes a routine tool

All of these must hold:

1. It works end to end and the result is checked in the CartoScope page, against a recorded CartoScope build.
2. Its access behaviour is tested: it fails as expected on another person's object or a missing one, and a
   repeated call does no harm (or what it does is written down).
3. Its errors are known: a malformed request, an oversized request, throttling.
4. **The CartoScope maintainers agree** to it being offered as a routine tool.
5. A browser fallback exists and is named in the function's docstring.
6. Captured network logs and tokens are deleted once the request shapes are written down; nothing but shapes
   leaves `local/`.

Today only the Bookmark read exists, and item 4 is still open for it.
