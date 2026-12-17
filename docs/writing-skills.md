# Writing skills for this library

Each skill is one folder with a `SKILL.md` file.

**Add or change a skill with the `anthropic-skills:skill-creator` skill.** Load it first, then follow its loop: capture what the skill should do, draft or edit it, write a few realistic test prompts, run them, review the results and improve. It also checks that the description triggers reliably. Then run the checks in [Testing](#testing).

## Format

```markdown
---
name: skill-name
description: One sentence saying when to use it. No angle brackets.
license: MIT
metadata:
  author: SmartPlugins - Arun Sashayala
  version: "0.1.2"
  repository: https://github.com/SmartPlugins/ai-skills-lib
---

# Title

Steps, reply format and rules.
```

## Frontmatter

The fields follow the [Agent Skills specification](https://agentskills.io/specification). No other top-level fields are allowed.

| Field | Rule |
|---|---|
| `name` | Required. Up to 64 characters: lowercase letters, digits and single hyphens. Must match the folder name. |
| `description` | Required. Up to 1024 characters. |
| `license` | Use `MIT`, matching the `LICENSE` file. |
| `metadata` | Optional map of string keys to string values. Put custom fields here, never at the top level. Quote the version (`"0.1.0"`). |
| `compatibility` | Optional, up to 500 characters. Use it to say what the skill needs (for example, a Raindrop.io connector). |

`metadata.version` must match the release version in the manifests and the git tag. When the version changes, update every skill.

## Rules of thumb

- **Name:** lowercase with hyphens, no spaces. The name is also the slash command (`/skill-name`).
- **Description:** say when to use the skill, and include any trigger words. Don't use `<` or `>`, and avoid a colon followed by a space, which breaks the YAML frontmatter (reword, or wrap the whole description in quotes).
- **Steps:** keep them short and in order. Say what to ask and what never to do (for example, don't enter passwords).
- **Ask before creating** collections, tags or anything that changes the user's data beyond the request.
- **Reply format:** end with a short block the user can read on a phone.

## Testing

0. Validate the frontmatter with `skills-ref validate skills/<skill-name>` (the reference validator from the [Agent Skills project](https://github.com/agentskills/agentskills/tree/main/skills-ref)).

1. Install the skill.
2. Send a link that the skill should handle, and one it should not.
3. Check the bookmark in Raindrop: title, note, collection and tags.
4. Update the source skill and repeat.
