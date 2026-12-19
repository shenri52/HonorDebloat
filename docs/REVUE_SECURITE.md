# Revue de sécurité des chemins d'action

Périmètre : `honor_debloat/actions.py`, `adb.py`, `protection.py`, `main.py` (mode actions) et les modules ajoutés (`allowlist.py`, `session.py`, `cleaner.py`). Revue de code et tests sur appareil **simulé** uniquement ; rien n'a été exécuté sur un téléphone réel.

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
| Moyenne | `enable_package` et `restore_package` appliquaient la politique de protection. Un package inconnu ou protégé désactivé ou retiré ne pouvait plus être ramené par l'outil : piège. | La récupération n'est plus soumise à la politique (elle ne fait que revenir vers l'état d'origine). Les actions qui retirent ou désactivent restent bloquées. **Décision à confirmer** : pour revenir en arrière, remettre `_authorize(package, ...)` dans ces deux fonctions. |
| Moyenne | L'état d'origine n'était pas enregistré : on ne pouvait pas savoir qu'un package était déjà désactivé avant l'action. | Chaque session enregistre l'état avant/après de chaque opération (`session.py`) ; `restore_to_state` ramène le package exactement à cet état et le vérifie. |
| Moyenne | Aucune action n'était possible (la politique bloquait tout, sans mécanisme d'autorisation). | Liste d'autorisation locale choisie par l'utilisateur, vide par défaut, action par action. Un package protégé dans le fichier provoque une erreur au chargement ; il ne peut jamais être débloqué. |
| Faible | Désinstaller une application installée par l'utilisateur détruit ses données et `install-existing` ne la ramène pas. | Le mode `--clean` ne propose pas `uninstall` hors packages système. |
| Moyenne | 156 packages système restaient « non évalués » (dont Play Store ou la mise à jour système) : rien n'empêchait de les mettre dans la liste d'autorisation. | Classement complet dans `honor_debloat/classification.py`. Les 78 packages « À conserver » deviennent des protections préventives non autorisables (test dédié). Le classement vient d'une analyse des noms, **pas d'un test sur appareil** : colonne « confiance » à l'appui. |
| Faible | Plusieurs libellés du catalogue affichaient `?` à la place des accents. | Corrigé dans `main.py`. |

## Risques restants (à traiter après test sur appareil)

- **Réversibilité non prouvée.** `pm uninstall --user N` sur un package système puis `install-existing` est le comportement attendu d'Android, mais n'a jamais été testé sur le Magic4 Lite. Commencer par `disable`, qui est le mode le plus simple à annuler.
- **`--actions` n'applique pas la règle « pas de désinstallation hors système »** : il n'a pas l'information `kind`. Un utilisateur qui met `uninstall` dans sa liste pour une application utilisateur peut la désinstaller par ce mode. Préférer `--clean`.
- **Données d'application.** Une désinstallation efface les données de l'application pour cet utilisateur ; la restauration réinstalle le package mais pas ses données.
- **Arrêt à la première erreur.** Le mode `--clean` s'arrête au premier échec et journalise l'état réel ; relancer `--restore-session` ramène ce qui a été modifié.
- **Liste d'autorisation = fichier local modifiable.** C'est voulu. Seules les protections strictes et préventives sont codées en dur, et la liste ne peut pas les contourner.
- **Fichiers privés.** `local_data/` (catalogue de vos applications, dont banque et santé), `reports/` et `sessions/` ne doivent jamais être publiés. Ils sont dans `.gitignore`.
- **Protections préventives provisoires.** Elles viennent d'un seul inventaire. Une mise à jour de MagicOS peut ajouter des composants non évalués ; ils resteront bloqués par défaut.
