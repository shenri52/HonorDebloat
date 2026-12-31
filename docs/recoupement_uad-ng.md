# Recoupement du classement avec UAD-ng

## Recoupement avec UAD-ng

Le classement HonorDebloat a été constitué indépendamment, avant la découverte du projet UAD-ng.

Un recoupement ultérieur avec la base UAD-ng a permis de confronter certains rôles et appréciations avec une source extérieure. Cette comparaison apporte une confirmation complémentaire à notre propre analyse, sans remplacer notre classement ni déterminer nos décisions.

Les classifications, niveaux de confiance et protections restent définis par HonorDebloat. Aucune entrée UAD-ng n'est reprise automatiquement.

## Méthode et licence

- Date du recoupement : 2026-12-30, avec la base de UAD-ng à l'état du 2026-12-28 (commit `eeff282`).
- La base de UAD-ng est publiée sous **licence GPL-3.0**, alors que ce projet est sous licence MIT. Pour cette raison, **aucun texte et aucune table de leur base n'est copié dans ce dépôt**. Nous avons seulement comparé, package par package, leur évaluation (« Recommended », « Advanced », « Expert », « Unsafe ») à notre propre niveau, puis décidé avec nos propres mots.
- Le recoupement se refait avec l'outil fourni, à partir d'un fichier que vous téléchargez vous-même (`resources/assets/uad_lists.json` dans le dépôt de UAD-ng) :

~~~powershell
python -m honor_debloat.recoupement --uad C:\chemin\vers\uad_lists.json
~~~

- C'est une **source communautaire complémentaire**, pas une preuve : ses avis portent sur des appareils et des firmwares variés. Un essai sur le HONOR Magic4 Lite reste plus fiable qu'un avis de liste.

## Couverture

142 des 156 packages du classement se retrouvent dans la base de UAD-ng (14 absents : des surcouches de ressources et quelques services HONOR). Aucune dépendance (« needed by ») ne contredit notre classement : aucun package que nous envisageons de désactiver n'est nécessaire à un package que nous protégeons.

Notre niveau (lignes) × évaluation de UAD-ng (colonnes), **avant** les décisions ci-dessous :

| | Recommended | Advanced | Expert | Unsafe | absent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Faible | 6 | 5 | 1 | 0 | 0 |
| Modéré | 24 | 14 | 2 | 1 | 4 |
| À conserver | 15 | 16 | 27 | 12 | 10 |
| Optionnel | 14 | 5 | 0 | 0 | 0 |

## Décisions prises

**Quatre désaccords graves** (nous ne protégions pas un package que UAD-ng classe Expert ou Unsafe) :

| Package | Avant | UAD-ng | Décision |
| --- | --- | --- | --- |
| `com.google.android.sdksandbox` | Modéré | Unsafe | Passé en « À conserver » : aucun gain à le désactiver |
| `com.android.printspooler` | Modéré | Expert | Passé en « À conserver » : il sert aussi à « Enregistrer au format PDF » |
| `com.android.dynsystem` | Modéré | Expert | Passé en « À conserver » : usage de développeur, aucun gain |
| `com.android.htmlviewer` | Faible, validé | Expert | Reste validé (désactivé sans anomalie sur le Magic4 Lite) ; une note l'indique dans son rôle |

**Confiance relevée de « moyenne » à « haute »** pour 12 packages dont le rôle est confirmé par une source indépendante (la confiance porte sur le **rôle**, jamais sur l'absence de risque) : `com.google.android.adservices.api`, `com.google.mainline.adservices`, `com.google.android.federatedcompute`, `com.google.android.ondevicepersonalization.services`, `com.google.android.as.oss`, `com.google.android.as`, `com.google.android.gms.location.history`, `com.hihonor.hnpanpayservice`, `com.hihonor.android.FloatTasks`, `com.hihonor.numberidentity`, `com.swiftkey.swiftkeyconfigurator`, `com.hihonor.autoinstallapkfrommcc`.

## 15 packages conservés malgré l'évaluation de UAD-ng favorable à leur désactivation

Aucune protection n'a été modifiée automatiquement : l'évaluation d'une liste ne suffit pas à justifier une désactivation. Ces 15 packages restent conservés dans notre classement ; chacun doit être **examiné individuellement** avant toute éventuelle désactivation :

| Package | Pourquoi nous le conservons pour l'instant |
| --- | --- |
| `com.hihonor.hnstartupguide` | Assistant de configuration exécuté après une réinitialisation d'usine : décision prudente du propriétaire du projet |
| `com.hihonor.lens` | Sert à lire les QR codes : décision du propriétaire du projet |
| `com.google.android.onetimeinitializer`, `com.google.android.apps.setupwizard.searchselector` | Composants de configuration initiale, sans gain à les désactiver |
| `com.hihonor.photos` | Galerie HONOR, utilisée |
| `com.hihonor.awareness` | Avis partagés : une autre source signale un risque sur le menu Partager |
| `com.hihonor.assetsync`, `com.hihonor.behaviorauth`, `com.hihonor.contacts.sync`, `com.hihonor.detectrepair`, `com.hihonor.imedia.sws`, `com.hihonor.remotepassword`, `com.hihonor.search`, `com.hihonor.searchservice`, `com.android.providers.partnerbookmarks` | Rôle mal connu : à tester avant tout changement |

## Ce qui reste hors de portée

Le recoupement ne remplace pas les essais sur appareil : seuls les packages marqués « validé sur appareil » ont été testés sur un téléphone réel. Il ne couvre ni les autres modèles HONOR, ni les futures versions de MagicOS.
