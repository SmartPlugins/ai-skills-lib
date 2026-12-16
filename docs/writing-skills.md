# Writing skills for this library

Each skill is one folder with a `SKILL.md` file.

## Format

```markdown
---
name: skill-name
description: One sentence saying when to use it. No angle brackets.
---

# Title

Steps, reply format and rules.
```

## Rules of thumb

- **Name:** lowercase with hyphens, no spaces. The name is also the slash command (`/skill-name`).
- **Description:** say when to use the skill, and include any trigger words. Don't use `<` or `>`.
- **Steps:** keep them short and in order. Say what to ask and what never to do (for example, don't enter passwords).
- **Ask before creating** collections, tags or anything that changes the user's data beyond the request.
- **Reply format:** end with a short block the user can read on a phone.

## Testing

1. Install the skill.
2. Send a link that the skill should handle, and one it should not.
3. Check the bookmark in Raindrop: title, note, collection and tags.
4. Update the source skill and repeat.
