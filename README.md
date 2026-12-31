# HonorDebloat

[![Tests](https://github.com/shenri52/HonorDebloat/actions/workflows/tests.yml/badge.svg)](https://github.com/shenri52/HonorDebloat/actions/workflows/tests.yml) ![Licence MIT](https://img.shields.io/badge/licence-MIT-blue.svg) ![Statut](https://img.shields.io/badge/statut-exp%C3%A9rimental-orange.svg)

**Nettoyer les applications préinstallées d'un HONOR Magic4 Lite, sans root.**

HonorDebloat est un projet indépendant qui vise à inventorier les applications d'un téléphone HONOR, expliquer leur rôle et laisser l'utilisateur choisir celles qu'il souhaite désactiver, de façon réversible.

> **Important — un dépôt par téléphone.** Conservez une copie distincte du projet HonorDebloat pour chaque téléphone administré. Les dossiers locaux `sessions/` et `reports/` contiennent des informations propres à l'appareil ; ne mélangez pas les sessions de plusieurs téléphones dans un même projet, notamment pour générer le script de récupération d'urgence (qui ignore d'ailleurs automatiquement, avec un avertissement, les sessions d'un autre modèle).

> **État du projet : prototype Python expérimental.** La désactivation a été validée sur de nombreux packages d'un HONOR Magic4 Lite réel (liste dans `docs/classification_magic4lite.csv`, colonne `valide_appareil`) et la restauration sur un seul d'entre eux (l'Easter egg Android). Le projet comprend la détection ADB, l'inventaire en lecture seule (JSON/CSV), une politique de protection qui refuse par défaut, les actions de désactivation, de réactivation et de restauration, ainsi qu'un mode de nettoyage à sélection multiple avec journal de session. **Rien ne peut être désactivé tant que le package n'est pas dans votre liste d'autorisation.** Le classement fourni est une analyse documentaire, pas une garantie de sûreté. **Le programme ne désinstalle rien : il ne propose que la désactivation, réversible.**

## Sommaire

- [Objectifs](#objectifs)
- [Les deux modes](#les-deux-modes)
- [Niveaux de risque et protections](#niveaux-de-risque-et-protections)
- [Compatibilité](#compatibilité)
- [Guide utilisateur](#guide-utilisateur)
- [Restauration](#restauration)
- [Dépannage](#dépannage)
- [Sécurité et limites](#sécurité-et-limites)
- [Feuille de route](#feuille-de-route)
- [Signaler un problème](#signaler-un-problème)

## Objectifs

- Fonctionner sans root et sans déverrouiller le bootloader.
- Utiliser Android Debug Bridge (ADB) depuis un ordinateur.
- Détecter les applications réellement présentes sur le téléphone.
- Afficher leur nom, identifiant de paquet, description et niveau de risque.
- Laisser l'utilisateur choisir les applications individuellement.
- Proposer une seule action, réversible : désactiver pour l'utilisateur courant.
- Enregistrer les opérations et faciliter leur restauration.
- Ne jamais modifier le téléphone pendant une simple analyse.

## Le mode d'action : la désactivation

### Désactiver

La désactivation conserve l'application sur l'appareil, mais empêche son exécution pour l'utilisateur concerné :

~~~bash
adb shell pm disable-user --user ID_UTILISATEUR_COURANT NOM.DU.PAQUET
~~~

Cette commande est celle que le programme exécute (via `--clean` ou `--actions`, uniquement pour les packages de votre liste d'autorisation). L'identifiant numérique est celui de l'utilisateur Android détecté sur l'appareil : il ne vaut pas toujours 0. La désactivation a été validée sur un HONOR Magic4 Lite réel pour dix-neuf packages ; cette validation ne garantit pas le comportement de tous les autres packages.

Pour la réactiver, il faut cibler explicitement le même utilisateur Android :

~~~bash
adb shell pm enable --user ID_UTILISATEUR_COURANT NOM.DU.PAQUET
~~~

Le programme l'exécute pour restaurer un package désactivé ; vous pouvez aussi la lancer à la main (voir « Restauration »).

La désactivation est réversible : elle permet de tester l'impact d'une application avant toute autre décision. Le programme ne propose volontairement pas de désinstallation.

Le programme vérifie le résultat de chaque commande en relisant la liste des packages. Préférez-le aux commandes manuelles, sauf en cas de secours.



## État des fonctionnalités et niveau de validation

Pour éviter toute confusion, les niveaux de validation sont distingués :

- **Implémenté :** inventaire ADB, protections et liste d'autorisation, désactivation, réactivation, journalisation des sessions et restauration.
- **Testé en simulation :** les tests automatisés vérifient notamment les commandes, les protections, les erreurs, les sessions et les chemins de restauration. Ces tests ne remplacent pas un essai sur téléphone.
- **Validé sur appareil réel :** la désactivation a été vérifiée sur dix-neuf packages du HONOR Magic4 Lite indiqué dans ce README, et la restauration sur un seul (l'Easter egg Android). Cela ne valide pas automatiquement les autres packages ni d'autres modèles ou firmwares.

## Prototype actuel — Windows 10

Le prototype se lance depuis PowerShell ou l'invite de commandes. Il nécessite Python 3.10+ et les Android SDK Platform-Tools officiels.

Depuis le dossier du projet :

~~~powershell
python --version
adb devices
python main.py
~~~

HonorDebloat recherche automatiquement ADB dans le PATH, dans les emplacements du SDK Android définis par ANDROID_HOME / ANDROID_SDK_ROOT, dans %LOCALAPPDATA%\Android\\Sdk\\platform-tools, dans un dossier platform-tools près du projet ou du profil Windows, ainsi que dans C:\platform-tools. Si ADB est installé ailleurs, indique son chemin :

~~~powershell
python main.py --adb "C:\Android\platform-tools\adb.exe"
~~~

Si plusieurs appareils ADB autorisés sont connectés, sélectionne explicitement celui à analyser :

~~~powershell
python main.py --serial "SERIAL_ADB"
~~~

Les rapports sont créés dans le dossier local `reports` au format JSON et CSV. Le numéro de série sert uniquement à cibler l'appareil pendant la session et n'est pas exporté. Le dossier de rapports est exclu de Git.

Le prototype détecte l'utilisateur Android courant et inventorie ses packages. Chaque entrée expose séparément `package` (identifiant technique), `app_label` (libellé officiel, actuellement non collecté), `display_name` (repli explicite sur l'identifiant technique) et `entry_type` (`package`). Les raccourcis vers des écrans de paramètres ne sont pas inventoriés comme des applications indépendantes. Le libellé visible dans les paramètres Android ne doit donc pas être déduit du nom du package ou de sa description. Chaque package possède également une colonne `description` dans les inventaires JSON et CSV. Les descriptions connues proviennent d'un petit catalogue local documenté ; les autres affichent « À identifier » au lieu d'une supposition. Un compagnon Android en source est maintenant préparé dans `android-label-bridge/` pour récupérer les libellés via `PackageManager.getApplicationLabel()`. Il n'est pas encore compilé, testé sur appareil ou intégré au programme Python. Voir son README avant toute utilisation. Le champ `description_source` distingue les descriptions du catalogue des packages encore inconnus. Les descriptions n'impliquent jamais qu'un package soit supprimable. Les niveaux de risque restent `unassessed` et aucun package n'est sélectionné automatiquement. Une configuration différente du firmware cible est signalée comme non vérifiée ; l'inventaire en lecture seule reste possible. La correspondance exacte du modèle, d'Android et du build identifie uniquement la configuration logicielle : elle ne valide pas la sûreté individuelle des packages. Les risques restent non évalués tant qu'ils n'ont pas été documentés et vérifiés.

Tests unitaires :

~~~powershell
python -m unittest discover -s tests -v
~~~

Les tests unitaires couvrent le parsing des packages, la reconnaissance stricte du build, les garde-fous du module d'action, la politique de protection, la recherche automatique d'ADB, le catalogue de descriptions et les exports JSON/CSV. Ils ne constituent pas une validation sur appareil réel.

Un module `protection.py` définit une première politique préventive pour des packages présents dans l'inventaire connu : protection stricte, protection préventive ou package non évalué. Les packages non évalués sont bloqués par défaut ; aucun package n'est déclaré sûr. Cette politique est appliquée par `actions.py` avant toute désactivation : un appel direct à cette primitive est refusé (`PermissionError`) pour un package protégé ou non évalué. Seule une entrée explicite de la liste d'autorisation de l'utilisateur peut débloquer un package non évalué, action par action ; un package protégé (strict ou préventif) ne peut jamais être débloqué, même par cette liste. Les catégories restent provisoires tant que le firmware exact et les dépendances n'ont pas été validés sur appareil réel.

Après une désactivation, le nettoyage du cache n'est tenté que si la sortie de `adb shell pm help` annonce explicitement l'option `--cache-only`. Si cette capacité n'est pas annoncée ou ne peut pas être vérifiée, le nettoyage est ignoré.

**Protection des données :** HonorDebloat ne doit jamais remplacer ce nettoyage par `pm clear` sans `--cache-only`, car cette commande efface les données de l'application (comptes, réglages, fichiers et bases locales), pas seulement son cache.

### Modifier, nettoyer et restaurer

Ces modes refusent d'agir si la compatibilité n'est pas `compatible_exact`. Un seul mode peut être choisi à la fois. Procédure pas à pas : voir « Étapes 5 à 8 — Désactiver une application » dans le guide utilisateur.

1. **Autoriser.** Le classement des 156 packages système non évalués du Magic4 Lite est dans `docs/classification_magic4lite.csv` (niveau, confiance, rôle, groupe, validé sur appareil, date, vérification à faire). Il est issu d'une analyse des noms de packages et **n'est pas validé sur appareil**. Les packages classés « À conserver » (83) sont bloqués en dur et ne peuvent pas être autorisés. Pour démarrer prudemment, copiez `docs/allowlist.proposition.json` (9 packages proposés, désactivation seule) vers `local_data/allowlist.json` (dossier exclu de Git), puis ajustez à votre guise (seule l'action `disable` est acceptée). Sans ce fichier, tout reste bloqué.
2. **Prévisualiser :** `python main.py --clean --dry-run` affiche la sélection et le récapitulatif sans rien modifier.
3. **Nettoyer :** `python main.py --clean` propose uniquement les packages autorisés. Sélection multiple (`3d` désactive le n°3, `7-9d` une plage), récapitulatif, puis phrase de confirmation exacte (`CONFIRMER N ACTIONS`). Les actions sont appliquées dans l'ordre et s'arrêtent à la première erreur : le programme affiche alors les packages déjà appliqués, ceux qui n'ont pas été exécutés et la commande exacte pour annuler le package en échec. L'aperçu affiche aussi des avertissements non bloquants pour les packages non validés sur appareil et pour les groupes de packages liés traités en partie. À la fin, le programme affiche pour chaque package désactivé la liste des vérifications à faire après redémarrage (colonne `verification` du CSV).
4. **Restaurer :** `python main.py --restore-session sessions\AAAAMMJJTHHMMSSZ` (option `--package` pour un seul package). Si le programme a été interrompu pendant une modification, l'opération annoncée au journal est restaurée comme les autres, et les lignes de journal illisibles sont ignorées avec un avertissement. Chaque package est ramené à l'état enregistré avant modification : réinstallé pour l'utilisateur, réactivé ou de nouveau désactivé. La session doit venir du même appareil (fabricant, modèle, version Android, build) et du même utilisateur Android. Les données d'une application ne sont jamais restaurées.
5. **Action unique :** `python main.py --actions` reste disponible pour un seul package, avec les mêmes garde-fous et le même journal que `--clean` : une session restaurable est enregistrée pour toute désactivation. Réactiver n'est jamais bloqué par la politique de protection ; restaurer un package vers l'état « désactivé » l'est pour les packages protégés.

**Récupération d'urgence (sans Python).** `python main.py --recovery-script` génère, **sans téléphone**, un script PowerShell autonome dans `reports\recuperation_urgence_….ps1`. D'après vos sessions, il réactive (ou réinstalle) les packages que le programme a modifiés, avec ADB seul. Il ne sait **pas** désactiver, et ne touche pas un package déjà désactivé avant HonorDebloat. Essayez-le d'abord avec `powershell -ExecutionPolicy Bypass -File .\reports\recuperation_urgence_….ps1 -Simulation`, puis lancez la même commande sans `-Simulation` (téléphone branché et déverrouillé). Il décrit l'état des sessions au moment de sa création : **régénérez-le après chaque nettoyage**. Gardez-le dans un dossier à part (clé USB), jamais sur GitHub : il révèle des applications de votre téléphone.

Chaque session est enregistrée dans `sessions/` (état avant, journal de chaque opération, sans numéro de série) ; ce dossier est exclu de Git. Voir `docs/REVUE_SECURITE.md`.

## Niveaux de risque et protections

| Niveau | Signification | Comportement prévu |
| --- | --- | --- |
| 🟢 Faible | Application facultative, sans dépendance connue | Sélection possible après lecture |
| 🟡 Modéré | Peut désactiver une fonction secondaire | Avertissement et confirmation |
| 🟠 Élevé / inconnu | Rôle ou dépendances incertains | Non sélectionné par défaut ; blocage possible |
| 🔴 Protégé | Composant Android, démarrage, téléphonie ou sécurité essentiel | Action bloquée |
| 🔵 Application utilisateur | Application installée par l'utilisateur | Choix laissé à l'utilisateur |

Une couleur n'est jamais une garantie absolue. Le rôle d'un paquet peut varier selon la région, la version de MagicOS et les applications utilisées. Un paquet inconnu ne sera jamais déclaré sûr sur la seule base de son nom.

### Protections prévues

- Aucun paquet précoché lors de la première analyse.
- Aperçu des actions avant exécution.
- Confirmation explicite avant toute modification.
- Protection des composants Android, Google et HONOR essentiels.
- Avertissement pour les fonctions appels, SMS, réseau mobile, interface, mises à jour, sécurité et compte HONOR.
- Vérification de l'appareil ADB connecté.
- Enregistrement de l'état initial et du résultat de chaque action.
- Vérification du résultat retourné par ADB.
- Restauration des opérations prises en charge.

### Confiance, validation sur appareil et groupes

- **Confiance.** Chaque ligne du classement a une confiance « haute » ou « moyenne ». « Haute » : le rôle est confirmé par un essai sur appareil ou par une source indépendante ; « moyenne » : il est déduit du nom du package, à tester avec plus de prudence. Elle porte sur le **rôle**, jamais sur l'absence de risque.
- **Recoupement avec UAD-ng.** Le classement a été recoupé avec la base de Universal Android Debloater Next Generation (GPL-3.0, non copiée ici). Le détail, la méthode et la commande pour le refaire sont dans `docs/recoupement_uad-ng.md`.
- **Validé sur appareil.** La liste à jour des packages validés, avec la date de la désactivation testée, est dans les colonnes `valide_appareil` et `date_validation` du CSV, et dans les champs `verified_on_device` et `verified_date` de `docs/allowlist.proposition.json`. Un package ne reçoit ce statut qu'après désactivation, redémarrage et vérification de la fonction concernée, idéalement après une journée d'usage normal. Ce statut concerne la **désactivation**.
- **Informations d'affichage.** Dans `allowlist.proposition.json`, les champs `confidence`, `verified_on_device` et `group` documentent chaque entrée. Ils n'ont aucun effet sur les autorisations : le programme ne lit que `actions` ; les packages « À conserver » restent bloqués quoi qu'indique le fichier.
- **Groupe Link to Windows.** `com.hihonor.linktowindowsservice`, `com.hihonor.pcassistant` et `com.microsoftsdk.crossdeviceservicebroker` forment un groupe (colonne `groupe` : `link_to_windows`). À désactiver ensemble, ou pas du tout : couper le broker Microsoft en laissant les deux autres actifs peut laisser un raccourci sans service derrière. Si vous utilisez Link to Windows, n'y touchez pas. Pour restaurer, ramenez les trois (`--package` pour chacun, ou toute la session).
- **Diagnostic.** `com.hihonor.android.chr` (« Rapports de diagnostic », niveau modéré) est volontairement absent de la proposition : son rôle exact n'est pas testé, notamment vis-à-vis de l'historique d'appels.
- **Choix de prudence.** `com.hihonor.awareness` et `com.hihonor.msdp` (détection du contexte d'utilisation) sont classés « À conserver » avec une confiance moyenne. C'est un choix assumé de stabilité, pas une certitude : il pourra évoluer après des tests sur appareil.

## Compatibilité

Le premier appareil visé est le **HONOR Magic4 Lite**.

La compatibilité devra être vérifiée pour chaque configuration :

- variante 4G ou 5G ;
- numéro de modèle ;
- version Android ;
- version de MagicOS ;
- région et firmware.

Une liste provenant d'un autre modèle HONOR, d'un firmware chinois ou d'un autre téléphone ne doit pas être appliquée sans vérification. La liste de paquets dédiée au Magic4 Lite sera constituée à partir d'inventaires réels et validée progressivement.

## Guide utilisateur

### Avant de commencer

1. Sauvegarder les données importantes du téléphone.
2. Charger suffisamment la batterie.
3. Vérifier que les appels, SMS, données mobiles, appareil photo, authentification, paiement et applications indispensables fonctionnent.
4. Ne pas traiter un paquet dont le rôle n'est pas compris.
5. Conserver les rapports et sauvegardes générés par l'outil.

### Étape 1 — Activer les options développeur

Sur le téléphone :

1. Ouvrir **Paramètres → À propos du téléphone**.
2. Repérer le **numéro de build** (l'intitulé ou l'emplacement peut varier selon MagicOS).
3. Appuyer plusieurs fois sur ce numéro jusqu'à l'activation du mode développeur.
4. Revenir aux paramètres et ouvrir **Options pour les développeurs**.
5. Activer **Débogage USB**.

Ne pas modifier les autres options développeur sans nécessité.

### Étape 2 — Installer ADB sur l'ordinateur

Télécharger les **Android SDK Platform-Tools** depuis le site officiel de Google :

<https://developer.android.com/tools/releases/platform-tools>

Extraire l'archive dans un dossier accessible. HonorDebloat recherche automatiquement ADB dans les emplacements courants ou permet d'indiquer explicitement son chemin avec `--adb`.

Éviter les exécutables ADB provenant de sites non officiels.

### Étape 3 — Connecter le téléphone

1. Relier le téléphone à l'ordinateur avec un câble USB permettant le transfert de données.
2. Déverrouiller le téléphone.
3. À l'apparition de la demande « Autoriser le débogage USB ? », vérifier l'ordinateur indiqué.
4. N'autoriser que son propre ordinateur.
5. Vérifier la connexion depuis l'ordinateur :

~~~bash
adb devices
~~~

Le téléphone doit apparaître avec l'état device. Si l'état est unauthorized, regarder l'écran du téléphone et accepter la demande. Ne pas poursuivre si l'appareil attendu n'est pas identifié.

### Étape 4 — Analyser les applications

1. Lancer HonorDebloat.
2. Vérifier le modèle et les versions détectés.
3. Lancer une **analyse sans modification**.
4. Examiner le nom, l'identifiant du paquet et la description. Le niveau de risque reste « non évalué » tant qu'une analyse documentée n'a pas été réalisée.
5. Exporter et conserver les rapports localement si nécessaire. Les noms de packages peuvent révéler des informations sur les applications installées : ne pas publier l'inventaire sans l'avoir vérifié.

**L'analyse seule (`python main.py`) ne désactive et ne modifie rien. La classification de risque n'est pas encore validée : aucun package n'est déclaré sûr.**

### Étapes 5 à 8 — Désactiver une application

La désactivation empêche une application de s'exécuter sans la supprimer : elle reste sur le téléphone, ne libère pas d'espace et peut être réactivée à tout moment. C'est la seule opération proposée. Elle a été validée sur un HONOR Magic4 Lite réel (ANY-LX1, build 7.1.0.250(C431E65R2P3)) pour de nombreux packages, et la restauration pour l'un d'eux (l'Easter egg Android, appels et SMS vérifiés). Ne publiez aucun numéro de série, IMEI ou donnée personnelle dans vos retours.

**Étape 5 — Vérifier la compatibilité**

~~~powershell
python main.py
~~~

La ligne « Compatibilité » doit afficher `compatible_exact`. Sinon, s'arrêter : le programme refuse d'agir sur un autre modèle ou une autre version.

**Étape 6 — Autoriser les applications à désactiver**

Le programme ne propose que les applications écrites dans `local_data\allowlist.json`. Pour démarrer avec la sélection prudente (applications à risque faible) :

~~~powershell
copy docs\allowlist.proposition.json local_data\allowlist.json
~~~

Pour en ajouter, consultez `docs/classification_magic4lite.csv` (niveau, confiance, rôle, groupe, validé sur appareil), puis ajoutez une entrée dans `packages` :

~~~json
"com.exemple.application": { "actions": ["disable"], "note": "Pourquoi je la désactive" }
~~~

Ne mettez que `["disable"]` : le programme refuse toute autre action (un ancien fichier contenant `uninstall` est rejeté avec un message explicite). Les packages classés « À conserver » sont refusés au chargement du fichier. Ce classement vient d'une analyse des noms de packages et n'est pas validé sur appareil : en cas de doute, ne pas ajouter.

**Étape 7 — Désactiver**

~~~powershell
python main.py --clean --dry-run
python main.py --clean
~~~

Le premier ne modifie rien et montre l'aperçu. Avec le second, à « Sélection », tapez `3d` (désactiver le n°3), `1d 4d` ou `2-5d`. Un récapitulatif s'affiche, puis il faut taper exactement la phrase demandée (`CONFIRMER 1 ACTION`, ou `CONFIRMER 3 ACTIONS` pour trois). Le programme s'arrête à la première erreur et affiche le dossier de session (`sessions\...`) : notez-le.

Désactivez une à trois applications à la fois. Après chaque lot, redémarrez et testez pendant quelques jours : appels, SMS, données mobiles, Wi-Fi, appareil photo, notifications, Play Store.

**Étape 8 — Réactiver ou annuler**

~~~powershell
python main.py --restore-session sessions\NOM-DU-DOSSIER
python main.py --restore-session sessions\NOM-DU-DOSSIER --package com.android.egg
~~~

La première commande annule toute la session, la seconde un seul package. Tapez ensuite la phrase demandée (`CONFIRMER RESTAURER 1`). Pour désactiver de nouveau, reprenez l'étape 7. Les commandes manuelles de secours sont dans la section « Restauration ».

## Restauration

### Avec le programme (recommandé)

Restauration testée avec succès sur un HONOR Magic4 Lite réel (Easter egg Android).

Chaque `python main.py --clean` enregistre une session dans `sessions/` (état d'origine de chaque package et journal des opérations). Exemple avec l'Easter egg Android (`com.android.egg`), le package le plus anodin de la liste proposée :

~~~powershell
python main.py --clean
# tapez 1d, puis CONFIRMER 1 ACTION
# le programme affiche : Session enregistrée : sessions\20261219T160000Z

python main.py --restore-session sessions\20261219T160000Z
# tapez CONFIRMER RESTAURER 1
~~~

`--dry-run` affiche ce qui serait restauré sans rien modifier, et `--package com.android.egg` limite la restauration à un seul package. La restauration refuse d'agir si l'appareil (fabricant, modèle, version Android, build) ou l'utilisateur Android ne correspond pas à la session. Elle refuse aussi tout package absent de l'inventaire enregistré dans la session ou dont l'état y est différent, et tout package protégé à remettre en « désactivé » : n'utilisez que des sessions créées par vous.

### À la main, si le programme ne répond plus

ADB suffit. Commencez par relever l'identifiant de l'utilisateur Android courant (souvent `0`) et remplacez-le dans les commandes suivantes :

~~~powershell
adb shell am get-current-user

# Réactiver un package désactivé
adb shell pm enable --user 0 com.android.egg

# Ramener un package retiré pour l'utilisateur
adb shell cmd package install-existing --user 0 com.android.egg

# Vérifier : liste des packages désactivés (com.android.egg ne doit plus y figurer)
adb shell pm list packages -d --user 0
~~~

La réactivation (`pm enable`) a été vérifiée sur le HONOR Magic4 Lite réel ; `install-existing` ne l'a pas été. La restauration réactive un package (et le réinstalle pour l'utilisateur s'il avait été retiré par un autre outil), mais ne rend pas ses données : une session n'est pas une sauvegarde complète du téléphone.

## Dépannage

| Problème | Vérifications |
| --- | --- |
| Aucun appareil affiché | Tester un câble USB de données, un autre port et vérifier les pilotes si nécessaire. |
| État unauthorized | Déverrouiller le téléphone et accepter la demande de débogage USB. |
| Plusieurs appareils affichés | Déconnecter les autres appareils ou sélectionner explicitement le bon. |
| Commande refusée | Le firmware peut interdire l'opération ; ne pas chercher à contourner la protection. |
| Application toujours visible | Vérifier son état et distinguer une icône résiduelle d'une application active. |
| Fonction du téléphone en panne | Restaurer le dernier paquet modifié et joindre le journal au rapport de problème. |

## Sécurité et limites

HonorDebloat utilise les interfaces ADB d'Android. Il ne contourne pas les protections du constructeur et ne garantit pas que toute application préinstallée puisse être retirée.

Une opération ADB peut rendre indisponible une fonction, perturber une mise à jour ou provoquer un comportement inattendu. Même une désactivation réversible peut avoir des conséquences si le paquet est utilisé par d'autres composants.

- Utiliser l'outil uniquement sur un appareil que l'on possède ou que l'on est autorisé à administrer.
- Ne jamais supprimer un paquet système sur la seule base de son nom.
- Ne pas considérer les listes communautaires comme une vérité universelle.
- Faire une sauvegarde des données importantes avant toute modification.
- En cas de doute, ne rien modifier.

**HonorDebloat est un projet indépendant et non officiel. Il n'est ni développé, ni approuvé, ni pris en charge par HONOR, Google ou Android.**

## Feuille de route

Les cases ne sont cochées que pour une fonctionnalité présente et testée (tests automatisés ; la validation sur téléphone réel est indiquée à part).

- [x] Détection ADB et identification du modèle / firmware.
- [x] Inventaire des paquets installés et export de l'inventaire.
- [ ] Compiler et valider le compagnon Android de récupération des libellés ; fusionner ses résultats avec l'inventaire ADB uniquement par identifiant de package exact.
- [ ] Profil documenté pour HONOR Magic4 Lite (4G / 5G et variantes firmware).
- [x] Classification des applications avec justification et niveau de risque.
- [x] Sélection individuelle ou multiple des applications (en ligne de commande ; une interface graphique reste à étudier).
- [x] Mode désactivation (validé sur appareil réel pour dix-neuf packages).
- [x] Nettoyage du cache uniquement après désactivation, si `--cache-only` est explicitement supporté par l'appareil.
- [x] Aperçu des actions et confirmation explicite.
- [x] Sauvegarde de l'état avant modification.
- [x] Restauration et vérification après action.
- [x] Journaux lisibles et guide de dépannage.
- [x] Tests sur appareil réel et documentation des résultats (dix-neuf packages validés, colonne `valide_appareil` du CSV ; restauration vérifiée sur un seul package).

## Signaler un problème

Pour signaler un problème, ouvrir une issue GitHub et indiquer :

- variante exacte du HONOR Magic4 Lite (4G / 5G) ;
- numéro de modèle ;
- version Android et MagicOS ;
- version de HonorDebloat ;
- système de l'ordinateur et version d'ADB ;
- étape concernée et message d'erreur exact ;
- paquet concerné, si applicable.

Avant de joindre un journal, vérifier qu'il ne contient pas d'informations personnelles, d'identifiants ou de données sensibles. Ne jamais publier de numéro de série, IMEI, adresse e-mail ou identifiant de compte.

---

Dépôt : <https://github.com/shenri52/HonorDebloat>
