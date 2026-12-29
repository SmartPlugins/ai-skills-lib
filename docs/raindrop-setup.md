# Setting up Raindrop.io

The skills write to Raindrop through its connector. Set it up once.

1. Open your Claude connector settings and find **Raindrop.io**.
2. Click connect and sign in to your Raindrop account. Finish the authorization step.
3. Check that the connector shows as connected. The skills will report it in one line if it's missing.

## What the skills use

| Action | Connector tool |
|---|---|
| Check for existing bookmarks | `find_bookmarks` |
| List collections | `find_collections` |
| Check tags | `find_tags` |
| Create bookmarks | `create_bookmarks` |
| Update bookmarks | `update_bookmarks` |
| Create collections (only after a yes) | `create_collections` |

The bookmark description is Raindrop's `excerpt` field, separate from `note`. The connector must support writing and reading the description for the skills to verify it was saved.

## Notes

- Semantic tag search (`find_tags` with `search`) and duplicate detection need a Raindrop Pro account. The skills work without it by matching exact names.
- The default tags in `skills/raindrop-it/SKILL.md` (section 2) and the `Tech › Repos` collection match the author's library. Change them to match yours.
- Collections and tags are reused by exact name. If a tag or collection is missing, the skills offer it as a choice.
