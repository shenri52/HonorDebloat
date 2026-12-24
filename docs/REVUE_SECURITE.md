# Revue de sécurité des chemins d'action

Périmètre : `honor_debloat/actions.py`, `adb.py`, `protection.py`, `main.py` (mode actions) et les modules ajoutés (`allowlist.py`, `session.py`, `cleaner.py`). La revue de sécurité et les tests associés ont été réalisés sur appareil **simulé** uniquement ; aucun scénario de cette revue n'a été exécuté sur un téléphone réel. Cela ne contredit pas les essais fonctionnels distincts décrits dans le README : la désactivation a été validée sur neuf packages du HONOR Magic4 Lite, et la restauration sur un seul. La désinstallation n'a pas été validée sur appareil réel et reste expérimentale.

## Points solides à conserver

- Les noms de package et l'identifiant utilisateur sont validés par expression régulière avant toute commande. `adb shell` concatène ses arguments côté téléphone : cette validation est ce qui empêche l'injection de commande.
- Politique qui refuse par défaut : un package inconnu est bloqué.
- Chaque action est vérifiée par relecture de `pm list packages`, pas par le texte affiché. C'est important : selon sa version, `adb shell` ne propage pas toujours le code de retour de la commande distante.
- L'utilisateur Android est détecté, jamais supposé égal à 0. Aucune désinstallation globale.
- Les actions de modification exigent `compatible_exact` (modèle, Android et build).
- Aucun numéro de série n'est écrit dans les rapports ni dans les sessions.

## Constats corrigés

| Gravité | Constat | Correction |
| --- | --- | --- |
| Moyenne | `enable_package` et `restore_package` appliquaient la politique de protection. Un package inconnu ou protégé désactivé ou retiré ne pouvait plus être ramené par l'outil : piège. | La récupération n'est plus soumise à la politique (elle ne fait que revenir vers l'état d'origine). Les actions qui retirent ou désactivent restent bloquées. **Décision révisée (2026-12-23, après revue externe)** : réactiver et réinstaller restent libres, sinon l'outil ne pourrait plus réparer ses propres actions. En revanche, remettre un package à l'état « désactivé » est une désactivation : `restore_to_state` la refuse pour un package protégé (voir la ligne suivante). Un test dédié (`RecoveryIsNotGatedTests`) verrouille la partie libre. |
| Moyenne | L'état d'origine n'était pas enregistré : on ne pouvait pas savoir qu'un package était déjà désactivé avant l'action. | Chaque session enregistre l'état avant/après de chaque opération (`session.py`) ; `restore_to_state` ramène le package exactement à cet état et le vérifie. |
| Moyenne | Aucune action n'était possible (la politique bloquait tout, sans mécanisme d'autorisation). | Liste d'autorisation locale choisie par l'utilisateur, vide par défaut, action par action. Un package protégé dans le fichier provoque une erreur au chargement ; il ne peut jamais être débloqué. |
| Faible | Désinstaller une application installée par l'utilisateur détruit ses données et `install-existing` ne la ramène pas. | Le mode `--clean` ne propose pas `uninstall` hors packages système. |
| Moyenne | 156 packages système restaient « non évalués » (dont Play Store ou la mise à jour système) : rien n'empêchait de les mettre dans la liste d'autorisation. | Classement complet dans `honor_debloat/classification.py`. Les 78 packages « À conserver » deviennent des protections préventives non autorisables (test dédié). Le classement vient d'une analyse des noms, **pas d'un test sur appareil** : colonne « confiance » à l'appui. |
| Faible | Plusieurs libellés du catalogue affichaient `?` à la place des accents. | Corrigé dans `main.py`. |
| Faible | `--actions` ne refusait pas `uninstall` sur une application installée par l'utilisateur : seul `--clean` appliquait la règle. | Règle partagée (`uninstall_allowed_for`) : `--actions` refuse aussi, avant toute confirmation. Un package absent de l'inventaire est refusé. |
| Faible | Aucun signal quand on sélectionne un package jamais testé sur appareil, ou une partie seulement d'un groupe de packages liés (Link to Windows). | Avertissements non bloquants dans l'aperçu de `--clean` (donc aussi en `--dry-run`) et dans `--actions`. Pas de blocage : la liste d'autorisation reste le choix explicite de l'utilisateur, et presque tous les packages sont encore non validés. |
| Faible | Après un échec en `--clean`, il fallait relire le journal pour savoir où l'on en était. | Résumé d'arrêt : rang de l'action, packages appliqués, packages non exécutés et commande exacte pour annuler le package en échec. |
| Élevée | Une session modifiée à la main pouvait faire désactiver un package protégé par `--restore-session` : la restauration était exemptée de la politique et lisait le journal sans contrôle (relevé par une revue externe, reproduit par un test le 2026-12-23). | `restore_to_state` refuse de remettre un package protégé à l'état « désactivé ». Chaque restauration doit aussi correspondre à l'inventaire `before_inventory.json` de la session (package présent, même état). Les refus sont affichés avant la confirmation et journalisés (`restore_refused`). Tests : `tests/test_restore_hardening.py`. |
| Moyenne | Le contrôle de compatibilité de la restauration ne comparait que le modèle et le build. | Il compare aussi le fabricant, l'appareil, le produit et la version Android. |
| Moyenne | `.gitignore` ne couvrait pas les clés ni les fichiers Android générés. | Ajout de `*.apk`, `*.aab`, `build/`, `.gradle/`, `local.properties`, `*.jks`, `*.keystore`, `*.pem`, `*.p12`, `*.pfx` et `.env.*`. Le test de CI vérifie ces règles et l'absence de tels fichiers suivis. |
| Faible | Le workflow de tests utilisait des actions désignées par tag et les droits par défaut du jeton GitHub. | `permissions: contents: read`, `persist-credentials: false` et actions fixées sur le SHA exact du commit. |
| Faible | L'ADB utilisé n'était pas affiché : un `adb` trouvé dans le PATH ou près du projet est exécuté avec vos droits Windows. | `main.py` affiche le chemin exact de l'ADB utilisé. N'utilisez que les Platform-Tools officiels de Google. |

## Risques restants (à traiter après test sur appareil)

- **Réversibilité non prouvée.** `pm uninstall --user N` sur un package système puis `install-existing` est le comportement attendu d'Android, mais n'a jamais été testé sur le Magic4 Lite. Commencer par `disable`, qui est le mode le plus simple à annuler.
- **Données d'application.** Une désinstallation efface les données de l'application pour cet utilisateur ; la restauration réinstalle le package mais pas ses données.
- **Arrêt à la première erreur.** Le mode `--clean` s'arrête au premier échec et journalise l'état réel ; relancer `--restore-session` ramène ce qui a été modifié. Le résumé d'arrêt affiche la commande exacte de reprise.
- **Session doublement falsifiée.** Il n'y a pas de signature cryptographique : si le journal et `before_inventory.json` sont modifiés de façon cohérente, une restauration peut encore remettre un package **non protégé** à l'état « désactivé ». Il est alors affiché avant la confirmation. N'exécutez jamais `--restore-session` sur une session reçue d'une autre personne.
- **Liste d'autorisation = fichier local modifiable.** C'est voulu. Seules les protections strictes et préventives sont codées en dur, et la liste ne peut pas les contourner.
- **Fichiers privés.** `local_data/` (catalogue de vos applications, dont banque et santé), `reports/` et `sessions/` ne doivent jamais être publiés. Ils sont dans `.gitignore`, et un test de la CI (`tests/test_repo_hygiene.py`) échoue si l'un d'eux est suivi par Git ou si ces règles disparaissent. Avant chaque commit : `git status`, et `git ls-files local_data reports sessions` ne doit rien afficher. Ne collez jamais de sortie brute de `dumpsys` ou de `pm list packages` dans une issue publique.
- **Protections préventives provisoires.** Elles viennent d'un seul inventaire. Une mise à jour de MagicOS peut ajouter des composants non évalués ; ils resteront bloqués par défaut.
