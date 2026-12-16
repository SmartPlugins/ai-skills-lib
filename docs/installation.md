# Installing the skills

## Option 1: Claude app or agent with skill folders

1. Clone or download this repo.
2. Copy the skill folder you want into your skills directory:
   - `skills/save-to-raindrop/` → `save-to-raindrop`
   - `skills/raindrop-it/` → `raindrop-it`
   - `skills/bookmark-hyperalabs/` → `bookmark-hyperalabs`
3. Restart the app or reload skills so it picks them up.
4. Check that the skill appears in the skill list. Type `/raindrop-it` or send a link to confirm.

## Option 2: Save from the Claude app

If your organization allows it, open a skill's card and save it there. The installed copy is read-only, so re-save after you edit the source.

## Updating

Edit the `SKILL.md` in this repo, then reinstall or re-save the skill. Installed copies are not updated automatically.

## Troubleshooting

- **Skill doesn't trigger.** Check the `description` line in `SKILL.md`. Trigger phrases come from there.
- **"Raindrop connector is missing."** Connect Raindrop.io in your Claude connector settings. See [raindrop-setup.md](raindrop-setup.md).
- **Command `/raindrop-it` not found.** The command comes from the skill name. Install or save the `raindrop-it` skill first.
