# accordproject/concerto-validate

Harbor eval task for the Accord Project [concerto-validate](https://github.com/accordproject/skills/blob/main/skills/concerto-validate/SKILL.md) skill.

Given a Concerto model (`model.cto`) and a JSON instance (`data.json`) with an invalid `$class` on a nested concept, the agent must diagnose the validation error and fix the instance so it validates — without changing any other data.

## Oracle

1. `concerto-cli validate` reports the fixed instance as valid (checked by parsing the printed message, since the CLI always exits 0 regardless of validity).
2. No other field in `data.json` was altered.
3. The agent's trajectory (`/logs/agent/trajectory.json`) shows it actually ran `concerto-cli validate`, confirming it followed the skill's prescribed approach rather than guessing.

## Part of

[accordproject/skills](https://hub.harborframework.com/datasets/accordproject/skills)
