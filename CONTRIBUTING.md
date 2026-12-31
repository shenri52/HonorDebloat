# Contribuer à HonorDebloat

Le besoin initial reste simple : **nettoyer les applications préinstallées d'un téléphone HONOR en sécurité, sans root, de façon réversible.** Une contribution est la bienvenue si elle sert ce besoin sans affaiblir les protections.

## Avant de commencer

- Le projet est expérimental et n'a été validé que sur un HONOR Magic4 Lite (ANY-LX1). Lisez `README.md` et `docs/REVUE_SECURITE.md`.
- Les failles de sécurité se signalent en privé : voir `SECURITY.md`.
- **Ne publiez jamais** de numéro de série, d'IMEI, de rapport (`reports/`), de session (`sessions/`) ni de données de `local_data/`.

## Lancer les tests

~~~powershell
python -m unittest discover -s tests
~~~

Aucun téléphone, aucun ADB ni aucune bibliothèque tierce n'est nécessaire : les tests utilisent un faux ADB. La CI exécute les mêmes tests sous Windows et Linux (Python 3.10, 3.12 et 3.13).

## Règles à respecter

1. **Un test accompagne chaque changement de comportement**, surtout pour les protections, le journal et la restauration.
2. **Aucune protection ne s'affaiblit** : la liste « À conserver » reste bloquée, le programme ne désinstalle rien (désactivation seule), rien ne s'exécute sans liste d'autorisation ni confirmation.
3. **Bibliothèque standard uniquement** (Python 3.10 ou plus).
4. **`classification.py` est la source de vérité** du classement. Après l'avoir modifié, régénérez les fichiers fournis puis lancez les tests :

   ~~~powershell
   python -m honor_debloat.classification
   ~~~

5. **Un package n'est « validé sur appareil » qu'après un vrai essai** (désactivation, redémarrage, vérification de la fonction concernée). Ajoutez-le dans `VERIFIED_ON_DEVICE` avec la date de l'essai. Pour proposer une validation, utilisez le formulaire « Valider un package sur mon appareil » plutôt qu'une modification directe.
6. **Le rôle d'un package déduit de son nom n'est pas une preuve.** Indiquez la source ou l'essai qui justifie un changement de niveau de risque.
7. Pour croiser le classement avec UAD-ng : `python -m honor_debloat.recoupement --uad CHEMIN` (la base de UAD-ng est sous GPL-3.0 : ne la copiez pas dans ce dépôt).
8. Pour un package non protégé, ajoutez sa consigne dans `VERIFICATIONS` (que vérifier après la désactivation) ; à défaut, la consigne générale s'applique.
9. Les actions GitHub des workflows sont **fixées par SHA de commit** (Dependabot propose les mises à jour).

## Proposer une modification

1. Ouvrez une issue pour en discuter si le changement est important.
2. Faites une branche, committez avec un message clair (en français), lancez les tests.
3. Ouvrez une pull request en expliquant le besoin, ce que vous avez testé, et sur quel appareil le cas échéant.
