# claude-studio

Mon environnement Claude Code personnel. Il transforme la constitution (`constitution.md`) en système de capacités que Claude découvre tout seul : règles toujours chargées, skills chargés à la demande, registre de ma bibliothèque, index injecté à chaque session, tests de déclenchement.

## Installation

```bash
./install.sh
```

- Crée des liens symboliques : `~/.claude/CLAUDE.md` et `~/.claude/skills/studio-*` pointent vers ce repo. Modifier ici modifie Claude partout.
- Ajoute un hook `SessionStart` dans `~/.claude/settings.json`, sans toucher au reste du fichier.
- Tout fichier remplacé est sauvegardé dans `~/.claude/backups/claude-studio-<date>/`.
- `./install.sh --uninstall` retire proprement les liens et le hook.

Prérequis : `python3` avec PyYAML, `gh` connecté (pour la bibliothèque GitHub), `jq`.

## Comment Claude découvre ses capacités

| Couche | Où | Quand c'est chargé |
|---|---|---|
| Règles générales | `CLAUDE.md` | Toujours (court, environ 90 lignes) |
| Skills, agents, MCP | `skills/`, `agents/`, connecteurs | Claude voit nom + description ; le contenu se charge seulement si la tâche le demande |
| Index du studio | `bin/build-index`, lancé par le hook | Au démarrage de chaque session : carte domaine → skills / outils installés / listes GitHub / références, avec les manques signalés |
| Bibliothèque | `registry/` + skill `studio-library` | Quand une tâche peut réutiliser l'existant ou nécessite un choix de lib ou d'outil |
| Analyse des manques | skill `studio-library` | Quand rien ne couvre la tâche : proposition, puis validation par moi |

Le déclenchement d'un skill n'est jamais garanti : ça dépend de sa description. D'où `tests/run-triggers`, qui mesure ce qui se déclenche vraiment sur des demandes réalistes.

Dernière mesure (2026-09-30, Opus, CLI) : 20 cas (12 qui doivent déclencher un skill, 8 pièges) × 3 passages = 59/60. Le cas restant (« quelle lib pour un configurateur 3D ») a été corrigé puis revalidé à 5/5, avec 14 passages de contrôle sans régression. Limite : ces tests tournent dans le CLI, qui n'a pas les plugins de l'app desktop (design, anthropic-skills). La concurrence entre skills y est donc un peu plus faible que dans l'app.

## Ajouter une capacité

- **Un skill** : `skills/<nom>/SKILL.md`, puis `./install.sh`. Mets `metadata.domains` dans le frontmatter pour qu'il apparaisse dans la bonne ligne de l'index. Ajoute quelques cas dans `tests/triggers.json` et lance `tests/run-triggers --only …`.
- **Un repo à retenir** : mets-lui une étoile sur GitHub et range-le dans une liste nommée d'après un domaine (`3d`, `ecommerce`, `stm32`… voir `registry/domains.yaml`). Il est synchronisé automatiquement chaque semaine, ou tout de suite avec `bin/sync-github`.
- **Un outil ou un pont** (MCP, CLI, app) : une entrée dans `registry/tools.yaml` avec ses règles de détection, puis mappe-le dans `registry/domains.yaml`.
- **Une référence visuelle** : demande à Claude de l'analyser (skill `studio-design`), puis valide l'entrée proposée pour `registry/references.yaml`.

L'index suivant prend tout en compte, sans rien d'autre à faire.

## Où est passée chaque section de la constitution

| Destination | Sections |
|---|---|
| `CLAUDE.md` | 0–3, 12, 36–37, 42–43, 46–47, et l'essentiel de 25–26 |
| `skills/studio-design` | 13–24, 44–45 |
| `skills/studio-qa` | 30–32 |
| `skills/studio-library` | 5–6, 10, 29, 40–41 |
| Le mécanisme lui-même (index, registre, tests) | 4, 7–9, 38–39, 48 |
| Pas encore construit | 11 et 28 (3D/CAD : `studio-3d`, pont Fusion), 25–27 en détail (`studio-compliance`, `studio-ecommerce`), 33–34 (agents de revue), 35 (hooks de sécurité) |

## Feuille de route

1. ~~Fondations : CLAUDE.md, archive de la constitution~~
2. ~~Découverte : registre, index, hook, `studio-library`~~
3. ~~Premiers domaines : `studio-design`, `studio-qa`~~
4. ~~Tests de déclenchement~~
5. Hooks déterministes : blocage des secrets dans les commits et des commandes destructrices
6. `studio-compliance` (RGPD + sécurité), `studio-ecommerce`, `studio-3d`
7. Agents de revue indépendants (design, sécurité/RGPD)
8. Pont Fusion ↔ Claude (évaluer les options d'abord), KiCad
9. Empaqueter en plugin personnel une fois stable
