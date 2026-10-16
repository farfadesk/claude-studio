# claude-studio

Mon environnement Claude Code personnel. Il transforme la constitution (`constitution.md`) en système de capacités que Claude découvre tout seul : règles toujours chargées, skills chargés à la demande, registre de ma bibliothèque, index injecté à chaque session, tests de déclenchement.

## Installation

```bash
./install.sh
```

- Crée des liens symboliques : `~/.claude/CLAUDE.md`, `~/.claude/skills/studio-*` et `~/.claude/agents/*` pointent vers ce repo. Modifier ici modifie Claude partout.
- Ajoute les hooks (index au démarrage, garde avant les outils) dans `~/.claude/settings.json`, sans toucher au reste du fichier.
- Règle `git config --global core.hooksPath` sur `git-hooks/`, seulement si tu n'en avais pas déjà un.
- Tout fichier remplacé est sauvegardé dans `~/.claude/backups/claude-studio-<date>/`.
- `./install.sh --uninstall` retire proprement les liens, les hooks et le réglage git.

Prérequis : `python3` avec PyYAML, `gh` connecté (pour la bibliothèque GitHub), `jq`. Optionnel : `gitleaks` (`brew install gitleaks`).

### Windows

Prérequis : le Mode développeur (Paramètres > Système > Avancé sur Windows 11 récent, Espace développeurs avant), sans lequel Windows refuse les liens symboliques. Vérifier qu'il tient : `AllowDevelopmentWithoutDevLicense` vaut 1 sous `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock`.

Télécharger `install-windows.bat` seul et le lancer : il demande les droits admin, installe Git si besoin, clone ou met à jour le repo dans `%USERPROFILE%\claude-studio`, vérifie le Mode développeur, lance `install.sh` avec le bash de Git (mêmes liens, index, garde et hooks git que sur macOS), puis installe les plugins si Claude Code est présent. Depuis Git Bash, `./install.sh` seul fait la même installation. Il active `core.symlinks` dans ce repo pour que les liens de `git-hooks/` redeviennent de vrais liens, et s'arrête au lieu de copier en silence si Windows refuse les liens. `verify-windows.bat` vérifie ensuite que tout est en place (lecture seule, sans admin).

Le garde comprend les commandes Git Bash : chemins `C:\…` (entre guillemets), `C:/…` et `/c/…`, dossiers système de Windows (racine du disque, `Windows`, `Program Files`, `ProgramData`, `Users`, `AppData`…), sans tenir compte de la casse. Il couvre aussi PowerShell (outil PowerShell de Claude Code, et panneau Terminal, jugé à la fois comme bash et comme PowerShell) : `Remove-Item`/`rm`/`del`/`rd` y compris via `cmd /c` et `powershell -Command`, `Get-ChildItem … | Remove-Item`, `Move-Item`, lecture ou copie de secrets, `Format-Volume`/`diskpart`, `vssadmin delete`, Defender, registre, `irm … | iex`, commandes encodées ; git, gh, npm et le reste suivent les mêmes règles qu'en bash.

## Ce qu'il contient

| Élément | Rôle |
|---|---|
| `skills/studio-design` | Direction artistique, règles anti-générique, typographie française, références visuelles |
| `skills/studio-qa` | Vérification avant de dire « fini », QA visuelle, rapport honnête |
| `skills/studio-library` | Bibliothèque GitHub, outils, analyse des manques, évaluation des dépendances |
| `skills/studio-compliance` | RGPD/CNIL, mentions légales, droit de la consommation, accessibilité, sécurité de base ; règles sourcées et datées dans `references/rules-fr-eu.md` |
| `skills/studio-ecommerce` | Boutique de bout en bout : choix de plateforme, catalogue, panier, paiement, livraison, après-vente |
| `skills/studio-3d` | 3D temps réel et jeux web : Three.js/R3F, WebGPU, pipeline glTF, performance, accessibilité |
| `skills/studio-hardware` | STM32/Arduino, KiCad (kicad-cli), Fusion (serveur MCP officiel), boîtiers imprimés, sécurité électrique |
| `agents/design-reviewer` | Revue design indépendante sur le rendu réel (lecture seule) |
| `agents/security-privacy-reviewer` | Revue sécurité / RGPD / droit conso indépendante, avec preuves (lecture seule) |
| `hooks/guard.py` + `hooks/secret_scan.py` | Garde déterministe avant les outils de Claude |
| `git-hooks/` | Scan de secrets pour tes propres commits et push |

## Comment Claude découvre ses capacités

| Couche | Où | Quand c'est chargé |
|---|---|---|
| Règles générales | `CLAUDE.md` | Toujours (court, environ 90 lignes) |
| Skills, agents, MCP | `skills/`, `agents/`, connecteurs | Claude voit nom + description ; le contenu se charge seulement si la tâche le demande |
| Index du studio | `bin/build-index`, lancé par le hook | Au démarrage de chaque session : carte domaine → skills / outils installés / listes GitHub / références, avec les manques signalés |
| Bibliothèque | `registry/` + skill `studio-library` | Quand une tâche peut réutiliser l'existant ou nécessite un choix de lib ou d'outil |
| Analyse des manques | skill `studio-library` | Quand rien ne couvre la tâche : proposition, puis validation par moi |

**Vérifier que tout est chargé** : `bin/doctor` démarre une vraie session Claude Code et compare ce qu'elle charge (skills, agents, plugins, serveurs MCP, hooks) à ce que le studio déclare. Il prouve aussi que le garde intercepte une commande. Code de sortie 1 s'il manque quelque chose.

La règle de routage s'appelle **« raisonnement v5 »** (dans `CLAUDE.md`) : grilling avant tout nouveau projet, puis skills / MCP / agents nommés et utilisés à chaque demande. Le tag git `raisonnement-v3` marque l'état vérifié ; `raisonnement-v3.5` le suivant : studio installé sous Windows par liens, garde bash et PowerShell, nouveaux serveurs MCP au registre. `raisonnement-v5` (2026-10-16) : règle de préséance sur les plugins, skills recadrés et testés (58 cas de déclenchement, sur- et sous-usage), questions d'abord et sortie caveman lite, coffre Obsidian (mémoire, rapports, graphe, catalogue), garde étendu, CI macOS + Windows, et l'app « IA locale » (Claude Code sur un modèle LM Studio, avec ses propres skills).

Le déclenchement d'un skill n'est jamais garanti : ça dépend de sa description. D'où `tests/run-triggers`, qui mesure ce qui se déclenche vraiment sur des demandes réalistes.

Dernière mesure (2026-10-16, Opus, CLI, version raisonnement v5) : 58 cas (sous-usage, sur-usage, collisions). Passage complet : 54/58. Les 4 écarts rejoués 3 fois : 2 corrigés par une ligne de `CLAUDE.md` puis 3/3 (schéma d'architecture → diagram-design, vidéo de lancement → motionmaxxing, voisins sans régression), 2 instables à 2/3 (paiement Stripe → studio-ecommerce, scroll GSAP). Cause de fond : Claude Code plafonne la liste des skills à environ 30 000 caractères et en affiche une centaine sans description ; la règle « Use without being asked » compense pour les skills importants. Limite : le CLI n'a pas le plugin design de l'app desktop.

## Garde de sécurité

`hooks/guard.py` s'exécute avant chaque commande (Bash et outil terminal de l'app desktop, qui tourne hors bac à sable), avant chaque lecture ou écriture de fichier, et avant chaque script envoyé à Fusion ou Blender. C'est du code déterministe : ça ne dépend pas de ce que Claude « pense ».

| Réponse | Exemples |
|---|---|
| **Refus** (tu l'exécutes toi-même si tu y tiens) | `rm -rf` sur `/`, `~`, `~/Documents`, iCloud, `~/.claude` ; fichiers système ; `diskutil erase`, `dd of=/dev/…`, `mkfs` ; `csrutil disable` ; commit ou push contenant un secret |
| **Confirmation demandée** | suppression hors du projet ou avec une cible non résolue (`rm -rf $DIR/`) ; `git push --force`, `reset --hard`, `clean -f`, `branch -D`, `--no-verify` ; `curl … \| bash` ; `sudo` ; publication et déploiement (npm, Vercel, Firebase…) ; `DROP TABLE` ; flash d'une carte (st-flash, arduino-cli upload, pio…) ; lecture de `.env`, de clés SSH ; écrire un secret en dur dans un fichier suivi par git |
| **Rien** | tout le reste, dont `rm -rf node_modules`, le dossier temporaire, `find . -name x -delete` dans le projet, les scripts Fusion/Blender qui n'utilisent que l'API de modélisation |

**En mode automatique** (ou `bypassPermissions`), une demande de confirmation serait validée sans que tu la voies (constaté le 2026-09-30). Le garde la transforme donc en refus : Claude t'explique l'action dans le chat avec la commande exacte, et si tu es d'accord, tu la lances toi-même dans le panneau Terminal de l'app (ou Terminal.app). Le préfixe `!` dans la zone de saisie ne l'exécute pas de façon fiable dans l'app desktop (constaté le 2026-10-03).

**Scripts Fusion et Blender** : leurs serveurs MCP exécutent du Python arbitraire avec tes droits. Un script qui touche aux fichiers, aux processus ou au réseau en dehors de l'API de modélisation demande confirmation.

- Le garde ne donne jamais d'autorisation. Il ajoute seulement des vérifications.
- **Secrets** : le scan porte sur ce qui part réellement, y compris `git add -A && git commit` enchaîné et les commits pas encore poussés. Règles intégrées, plus gitleaks (150+ règles) quand il est installé. Le secret n'est jamais affiché en clair : message et journal ne montrent que `ghp_… (40 car.)`. `google-services.json` est exclu, ses clés sont publiques par conception.
- **Faux positif** : ajoute `studio:allow-secret` en commentaire sur la ligne concernée.
- **Journal** des refus et confirmations : `~/.claude/studio-guard.log`.
- **Désactiver** : `STUDIO_GUARD=off` dans l'environnement de Claude Code, ou `./install.sh --uninstall`.
- **Tes propres commits** : `git-hooks/` scanne aussi les commits et push que tu fais à la main. Il lance ensuite le hook propre au dépôt (`.git/hooks`), donc git-lfs et compagnie continuent de fonctionner. Les dépôts qui ont leur propre `core.hooksPath` (husky…) ne passent pas par lui. `--no-verify` passe outre une fois.
- **Tests** : `tests/test-guard` (148 vérifications sur macOS), `tests/test-git-hooks` (10).
- **Limite** : c'est un garde-fou contre les erreurs, pas un bac à sable. Un script ou une commande volontairement obscurcie peut passer.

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
| `skills/studio-compliance` | 25–26 en détail |
| `skills/studio-ecommerce` | 27 |
| `skills/studio-3d`, `skills/studio-hardware` | 11, 28 |
| `agents/` | 33–34 |
| `hooks/guard.py`, `git-hooks/` (appliqué par le code) | 35, et l'application concrète de 26 et 36 |

## Feuille de route

1. ~~Fondations : CLAUDE.md, archive de la constitution~~
2. ~~Découverte : registre, index, hook, `studio-library`~~
3. ~~Premiers domaines : `studio-design`, `studio-qa`~~
4. ~~Tests de déclenchement~~
5. ~~Hooks déterministes : blocage des secrets dans les commits et des commandes destructrices~~
6. ~~`studio-compliance`, `studio-ecommerce`, `studio-3d`, `studio-hardware`~~
7. ~~Agents de revue indépendants (design, sécurité/RGPD)~~
8. Pont Fusion : serveur MCP officiel d'Autodesk déclaré dans Claude Code (`fusion`), à activer dans Fusion (Préférences > Général > API > « Fusion MCP Server »). KiCad : `brew install --cask kicad`, qui demande ton mot de passe.
9. Empaqueter en plugin personnel : décision en attente (voir le dernier compte rendu)
10. Skill mobile (Android/Kotlin), seul domaine encore sans skill
