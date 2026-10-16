# Skills de l'IA locale

Chaque skill est un dossier `skills/<nom>/SKILL.md` (frontmatter `name` + `description`).
Seule l'app « IA locale » les charge (variable `CLAUDE_CODE_PLUGIN_DIRS` de `local-ai/settings.json`) ;
les sessions Claude normales ne les voient pas. Ils s'ajoutent aux skills communs du studio.
Après un ajout : commit + push, puis `./install.sh` sur les autres machines (rien d'autre à faire).
