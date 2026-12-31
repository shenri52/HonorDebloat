# HonorDebloat

[![Tests](https://github.com/shenri52/HonorDebloat/actions/workflows/tests.yml/badge.svg)](https://github.com/shenri52/HonorDebloat/actions/workflows/tests.yml) ![Licence MIT](https://img.shields.io/badge/licence-MIT-blue.svg) ![Statut](https://img.shields.io/badge/statut-exp%C3%A9rimental-orange.svg)

**Nettoyer les applications prÃ©installÃ©es d'un HONOR Magic4 Lite, sans root.**

HonorDebloat est un projet indÃ©pendant qui vise Ã  inventorier les applications d'un tÃ©lÃ©phone HONOR, expliquer leur rÃ´le et laisser l'utilisateur choisir celles qu'il souhaite dÃ©sactiver, de faÃ§on rÃ©versible.

> **Important â€” un dÃ©pÃ´t par tÃ©lÃ©phone.** Conservez une copie distincte du projet HonorDebloat pour chaque tÃ©lÃ©phone administrÃ©. Les dossiers locaux `sessions/` et `reports/` contiennent des informations propres Ã  l'appareil ; ne mÃ©langez pas les sessions de plusieurs tÃ©lÃ©phones dans un mÃªme projet, notamment pour gÃ©nÃ©rer le script de rÃ©cupÃ©ration d'urgence (qui ignore d'ailleurs automatiquement, avec un avertissement, les sessions d'un autre modÃ¨le).

> **Ã‰tat du projet : prototype Python expÃ©rimental.** La dÃ©sactivation a Ã©tÃ© validÃ©e sur de nombreux packages d'un HONOR Magic4 Lite rÃ©el (liste dans `docs/classification_magic4lite.csv`, colonne `valide_appareil`) et la restauration sur un seul d'entre eux (l'Easter egg Android). Le projet comprend la dÃ©tection ADB, l'inventaire en lecture seule (JSON/CSV), une politique de protection qui refuse par dÃ©faut, les actions de dÃ©sactivation, de rÃ©activation et de restauration, ainsi qu'un mode de nettoyage Ã  sÃ©lection multiple avec journal de session. **Rien ne peut Ãªtre dÃ©sactivÃ© tant que le package n'est pas dans votre liste d'autorisation.** Le classement fourni est une analyse documentaire, pas une garantie de sÃ»retÃ©. **Le programme ne dÃ©sinstalle rien : il ne propose que la dÃ©sactivation, rÃ©versible.**

## Sommaire

- [Objectifs](#objectifs)
- [Les deux modes](#les-deux-modes)
- [Niveaux de risque et protections](#niveaux-de-risque-et-protections)
- [CompatibilitÃ©](#compatibilitÃ©)
- [Guide utilisateur](#guide-utilisateur)
- [Restauration](#restauration)
- [DÃ©pannage](#dÃ©pannage)
- [SÃ©curitÃ© et limites](#sÃ©curitÃ©-et-limites)
- [Feuille de route](#feuille-de-route)
- [Signaler un problÃ¨me](#signaler-un-problÃ¨me)

## Objectifs

- Fonctionner sans root et sans dÃ©verrouiller le bootloader.
- Utiliser Android Debug Bridge (ADB) depuis un ordinateur.
- DÃ©tecter les applications rÃ©ellement prÃ©sentes sur le tÃ©lÃ©phone.
- Afficher leur nom, identifiant de paquet, description et niveau de risque.
- Laisser l'utilisateur choisir les applications individuellement.
- Proposer une seule action, rÃ©versible : dÃ©sactiver pour l'utilisateur courant.
- Enregistrer les opÃ©rations et faciliter leur restauration.
- Ne jamais modifier le tÃ©lÃ©phone pendant une simple analyse.

## Le mode d'action : la dÃ©sactivation

### DÃ©sactiver

La dÃ©sactivation conserve l'application sur l'appareil, mais empÃªche son exÃ©cution pour l'utilisateur concernÃ© :

~~~bash
adb shell pm disable-user --user ID_UTILISATEUR_COURANT NOM.DU.PAQUET
~~~

Cette commande est celle que le programme exÃ©cute (via `--clean` ou `--actions`, uniquement pour les packages de votre liste d'autorisation). L'identifiant numÃ©rique est celui de l'utilisateur Android dÃ©tectÃ© sur l'appareil : il ne vaut pas toujours 0. La dÃ©sactivation a Ã©tÃ© validÃ©e sur un HONOR Magic4 Lite rÃ©el pour dix-sept packages ; cette validation ne garantit pas le comportement de tous les autres packages.

Pour la rÃ©activer, il faut cibler explicitement le mÃªme utilisateur Android :

~~~bash
adb shell pm enable --user ID_UTILISATEUR_COURANT NOM.DU.PAQUET
~~~

Le programme l'exÃ©cute pour restaurer un package dÃ©sactivÃ© ; vous pouvez aussi la lancer Ã  la main (voir Â« Restauration Â»).

La dÃ©sactivation est rÃ©versible : elle permet de tester l'impact d'une application avant toute autre dÃ©cision. Le programme ne propose volontairement pas de dÃ©sinstallation.

Le programme vÃ©rifie le rÃ©sultat de chaque commande en relisant la liste des packages. PrÃ©fÃ©rez-le aux commandes manuelles, sauf en cas de secours.



## Ã‰tat des fonctionnalitÃ©s et niveau de validation

Pour Ã©viter toute confusion, les niveaux de validation sont distinguÃ©s :

- **ImplÃ©mentÃ© :** inventaire ADB, protections et liste d'autorisation, dÃ©sactivation, rÃ©activation, journalisation des sessions et restauration.
- **TestÃ© en simulation :** les tests automatisÃ©s vÃ©rifient notamment les commandes, les protections, les erreurs, les sessions et les chemins de restauration. Ces tests ne remplacent pas un essai sur tÃ©lÃ©phone.
- **ValidÃ© sur appareil rÃ©el :** la dÃ©sactivation a Ã©tÃ© vÃ©rifiÃ©e sur neuf packages du HONOR Magic4 Lite indiquÃ© dans ce README, et la restauration sur un seul (l'Easter egg Android). Cela ne valide pas automatiquement les autres packages ni d'autres modÃ¨les ou firmwares.

## Prototype actuel â€” Windows 10

Le prototype se lance depuis PowerShell ou l'invite de commandes. Il nÃ©cessite Python 3.10+ et les Android SDK Platform-Tools officiels.

Depuis le dossier du projet :

~~~powershell
python --version
adb devices
python main.py
~~~

HonorDebloat recherche automatiquement ADB dans le PATH, dans les emplacements du SDK Android dÃ©finis par ANDROID_HOME / ANDROID_SDK_ROOT, dans %LOCALAPPDATA%\Android\\Sdk\\platform-tools, dans un dossier platform-tools prÃ¨s du projet ou du profil Windows, ainsi que dans C:\platform-tools. Si ADB est installÃ© ailleurs, indique son chemin :

~~~powershell
python main.py --adb "C:\Android\platform-tools\adb.exe"
~~~

Si plusieurs appareils ADB autorisÃ©s sont connectÃ©s, sÃ©lectionne explicitement celui Ã  analyser :

~~~powershell
python main.py --serial "SERIAL_ADB"
~~~

Les rapports sont crÃ©Ã©s dans le dossier local `reports` au format JSON et CSV. Le numÃ©ro de sÃ©rie sert uniquement Ã  cibler l'appareil pendant la session et n'est pas exportÃ©. Le dossier de rapports est exclu de Git.

Le prototype dÃ©tecte l'utilisateur Android courant et inventorie ses packages. Chaque entrÃ©e expose sÃ©parÃ©ment `package` (identifiant technique), `app_label` (libellÃ© officiel, actuellement non collectÃ©), `display_name` (repli explicite sur l'identifiant technique) et `entry_type` (`package`). Les raccourcis vers des Ã©crans de paramÃ¨tres ne sont pas inventoriÃ©s comme des applications indÃ©pendantes. Le libellÃ© visible dans les paramÃ¨tres Android ne doit donc pas Ãªtre dÃ©duit du nom du package ou de sa description. Chaque package possÃ¨de Ã©galement une colonne `description` dans les inventaires JSON et CSV. Les descriptions connues proviennent d'un petit catalogue local documentÃ© ; les autres affichent Â« Ã€ identifier Â» au lieu d'une supposition. Un compagnon Android en source est maintenant prÃ©parÃ© dans `android-label-bridge/` pour rÃ©cupÃ©rer les libellÃ©s via `PackageManager.getApplicationLabel()`. Il n'est pas encore compilÃ©, testÃ© sur appareil ou intÃ©grÃ© au programme Python. Voir son README avant toute utilisation. Le champ `description_source` distingue les descriptions du catalogue des packages encore inconnus. Les descriptions n'impliquent jamais qu'un package soit supprimable. Les niveaux de risque restent `unassessed` et aucun package n'est sÃ©lectionnÃ© automatiquement. Une configuration diffÃ©rente du firmware cible est signalÃ©e comme non vÃ©rifiÃ©e ; l'inventaire en lecture seule reste possible. La correspondance exacte du modÃ¨le, d'Android et du build identifie uniquement la configuration logicielle : elle ne valide pas la sÃ»retÃ© individuelle des packages. Les risques restent non Ã©valuÃ©s tant qu'ils n'ont pas Ã©tÃ© documentÃ©s et vÃ©rifiÃ©s.

Tests unitaires :

~~~powershell
python -m unittest discover -s tests -v
~~~

Les tests unitaires couvrent le parsing des packages, la reconnaissance stricte du build, les garde-fous du module d'action, la politique de protection, la recherche automatique d'ADB, le catalogue de descriptions et les exports JSON/CSV. Ils ne constituent pas une validation sur appareil rÃ©el.

Un module `protection.py` dÃ©finit une premiÃ¨re politique prÃ©ventive pour des packages prÃ©sents dans l'inventaire connu : protection stricte, protection prÃ©ventive ou package non Ã©valuÃ©. Les packages non Ã©valuÃ©s sont bloquÃ©s par dÃ©faut ; aucun package n'est dÃ©clarÃ© sÃ»r. Cette politique est appliquÃ©e par `actions.py` avant toute dÃ©sactivation : un appel direct Ã  cette primitive est refusÃ© (`PermissionError`) pour un package protÃ©gÃ© ou non Ã©valuÃ©. Seule une entrÃ©e explicite de la liste d'autorisation de l'utilisateur peut dÃ©bloquer un package non Ã©valuÃ©, action par action ; un package protÃ©gÃ© (strict ou prÃ©ventif) ne peut jamais Ãªtre dÃ©bloquÃ©, mÃªme par cette liste. Les catÃ©gories restent provisoires tant que le firmware exact et les dÃ©pendances n'ont pas Ã©tÃ© validÃ©s sur appareil rÃ©el.

AprÃ¨s une dÃ©sactivation, le nettoyage du cache n'est tentÃ© que si la sortie de `adb shell pm help` annonce explicitement l'option `--cache-only`. Si cette capacitÃ© n'est pas annoncÃ©e ou ne peut pas Ãªtre vÃ©rifiÃ©e, le nettoyage est ignorÃ©.

**Protection des donnÃ©es :** HonorDebloat ne doit jamais remplacer ce nettoyage par `pm clear` sans `--cache-only`, car cette commande efface les donnÃ©es de l'application (comptes, rÃ©glages, fichiers et bases locales), pas seulement son cache.

### Modifier, nettoyer et restaurer

Ces modes refusent d'agir si la compatibilitÃ© n'est pas `compatible_exact`. Un seul mode peut Ãªtre choisi Ã  la fois. ProcÃ©dure pas Ã  pas : voir Â« Ã‰tapes 5 Ã  8 â€” DÃ©sactiver une application Â» dans le guide utilisateur.

1. **Autoriser.** Le classement des 156 packages systÃ¨me non Ã©valuÃ©s du Magic4 Lite est dans `docs/classification_magic4lite.csv` (niveau, confiance, rÃ´le, groupe, validÃ© sur appareil, date, vÃ©rification Ã  faire). Il est issu d'une analyse des noms de packages et **n'est pas validÃ© sur appareil**. Les packages classÃ©s Â« Ã€ conserver Â» (83) sont bloquÃ©s en dur et ne peuvent pas Ãªtre autorisÃ©s. Pour dÃ©marrer prudemment, copiez `docs/allowlist.proposition.json` (9 packages proposÃ©s, dÃ©sactivation seule) vers `local_data/allowlist.json` (dossier exclu de Git), puis ajustez Ã  votre guise (seule l'action `disable` est acceptÃ©e). Sans ce fichier, tout reste bloquÃ©.
2. **PrÃ©visualiser :** `python main.py --clean --dry-run` affiche la sÃ©lection et le rÃ©capitulatif sans rien modifier.
3. **Nettoyer :** `python main.py --clean` propose uniquement les packages autorisÃ©s. SÃ©lection multiple (`3d` dÃ©sactive le nÂ°3, `7-9d` une plage), rÃ©capitulatif, puis phrase de confirmation exacte (`CONFIRMER N ACTIONS`). Les actions sont appliquÃ©es dans l'ordre et s'arrÃªtent Ã  la premiÃ¨re erreur : le programme affiche alors les packages dÃ©jÃ  appliquÃ©s, ceux qui n'ont pas Ã©tÃ© exÃ©cutÃ©s et la commande exacte pour annuler le package en Ã©chec. L'aperÃ§u affiche aussi des avertissements non bloquants pour les packages non validÃ©s sur appareil et pour les groupes de packages liÃ©s traitÃ©s en partie. Ã€ la fin, le programme affiche pour chaque package dÃ©sactivÃ© la liste des vÃ©rifications Ã  faire aprÃ¨s redÃ©marrage (colonne `verification` du CSV).
4. **Restaurer :** `python main.py --restore-session sessions\AAAAMMJJTHHMMSSZ` (option `--package` pour un seul package). Si le programme a Ã©tÃ© interrompu pendant une modification, l'opÃ©ration annoncÃ©e au journal est restaurÃ©e comme les autres, et les lignes de journal illisibles sont ignorÃ©es avec un avertissement. Chaque package est ramenÃ© Ã  l'Ã©tat enregistrÃ© avant modification : rÃ©installÃ© pour l'utilisateur, rÃ©activÃ© ou de nouveau dÃ©sactivÃ©. La session doit venir du mÃªme appareil (fabricant, modÃ¨le, version Android, build) et du mÃªme utilisateur Android. Les donnÃ©es d'une application ne sont jamais restaurÃ©es.
5. **Action unique :** `python main.py --actions` reste disponible pour un seul package, avec les mÃªmes garde-fous et le mÃªme journal que `--clean` : une session restaurable est enregistrÃ©e pour toute dÃ©sactivation. RÃ©activer n'est jamais bloquÃ© par la politique de protection ; restaurer un package vers l'Ã©tat Â« dÃ©sactivÃ© Â» l'est pour les packages protÃ©gÃ©s.

**RÃ©cupÃ©ration d'urgence (sans Python).** `python main.py --recovery-script` gÃ©nÃ¨re, **sans tÃ©lÃ©phone**, un script PowerShell autonome dans `reports\recuperation_urgence_â€¦.ps1`. D'aprÃ¨s vos sessions, il rÃ©active (ou rÃ©installe) les packages que le programme a modifiÃ©s, avec ADB seul. Il ne sait **pas** dÃ©sactiver, et ne touche pas un package dÃ©jÃ  dÃ©sactivÃ© avant HonorDebloat. Essayez-le d'abord avec `powershell -ExecutionPolicy Bypass -File .\reports\recuperation_urgence_â€¦.ps1 -Simulation`, puis lancez la mÃªme commande sans `-Simulation` (tÃ©lÃ©phone branchÃ© et dÃ©verrouillÃ©). Il dÃ©crit l'Ã©tat des sessions au moment de sa crÃ©ation : **rÃ©gÃ©nÃ©rez-le aprÃ¨s chaque nettoyage**. Gardez-le dans un dossier Ã  part (clÃ© USB), jamais sur GitHub : il rÃ©vÃ¨le des applications de votre tÃ©lÃ©phone.

Chaque session est enregistrÃ©e dans `sessions/` (Ã©tat avant, journal de chaque opÃ©ration, sans numÃ©ro de sÃ©rie) ; ce dossier est exclu de Git. Voir `docs/REVUE_SECURITE.md`.

## Niveaux de risque et protections

| Niveau | Signification | Comportement prÃ©vu |
| --- | --- | --- |
| ðŸŸ¢ Faible | Application facultative, sans dÃ©pendance connue | SÃ©lection possible aprÃ¨s lecture |
| ðŸŸ¡ ModÃ©rÃ© | Peut dÃ©sactiver une fonction secondaire | Avertissement et confirmation |
| ðŸŸ  Ã‰levÃ© / inconnu | RÃ´le ou dÃ©pendances incertains | Non sÃ©lectionnÃ© par dÃ©faut ; blocage possible |
| ðŸ”´ ProtÃ©gÃ© | Composant Android, dÃ©marrage, tÃ©lÃ©phonie ou sÃ©curitÃ© essentiel | Action bloquÃ©e |
| ðŸ”µ Application utilisateur | Application installÃ©e par l'utilisateur | Choix laissÃ© Ã  l'utilisateur |

Une couleur n'est jamais une garantie absolue. Le rÃ´le d'un paquet peut varier selon la rÃ©gion, la version de MagicOS et les applications utilisÃ©es. Un paquet inconnu ne sera jamais dÃ©clarÃ© sÃ»r sur la seule base de son nom.

### Protections prÃ©vues

- Aucun paquet prÃ©cochÃ© lors de la premiÃ¨re analyse.
- AperÃ§u des actions avant exÃ©cution.
- Confirmation explicite avant toute modification.
- Protection des composants Android, Google et HONOR essentiels.
- Avertissement pour les fonctions appels, SMS, rÃ©seau mobile, interface, mises Ã  jour, sÃ©curitÃ© et compte HONOR.
- VÃ©rification de l'appareil ADB connectÃ©.
- Enregistrement de l'Ã©tat initial et du rÃ©sultat de chaque action.
- VÃ©rification du rÃ©sultat retournÃ© par ADB.
- Restauration des opÃ©rations prises en charge.

### Confiance, validation sur appareil et groupes

- **Confiance.** Chaque ligne du classement a une confiance Â« haute Â» ou Â« moyenne Â». Â« Haute Â» : le rÃ´le est confirmÃ© par un essai sur appareil ou par une source indÃ©pendante ; Â« moyenne Â» : il est dÃ©duit du nom du package, Ã  tester avec plus de prudence. Elle porte sur le **rÃ´le**, jamais sur l'absence de risque.
- **Recoupement avec UAD-ng.** Le classement du projet reste la source principale (analyse des packages et essais sur appareil) ; il a seulement Ã©tÃ© **contrÃ´lÃ©** avec la base de Universal Android Debloater Next Generation (GPL-3.0, non copiÃ©e ici). Le dÃ©tail, la mÃ©thode et la commande pour le refaire sont dans `docs/recoupement_uad-ng.md`.
- **ValidÃ© sur appareil.** La liste Ã  jour des packages validÃ©s, avec la date de la dÃ©sactivation testÃ©e, est dans les colonnes `valide_appareil` et `date_validation` du CSV, et dans les champs `verified_on_device` et `verified_date` de `docs/allowlist.proposition.json`. Un package ne reÃ§oit ce statut qu'aprÃ¨s dÃ©sactivation, redÃ©marrage et vÃ©rification de la fonction concernÃ©e, idÃ©alement aprÃ¨s une journÃ©e d'usage normal. Ce statut concerne la **dÃ©sactivation**.
- **Informations d'affichage.** Dans `allowlist.proposition.json`, les champs `confidence`, `verified_on_device` et `group` documentent chaque entrÃ©e. Ils n'ont aucun effet sur les autorisations : le programme ne lit que `actions` ; les packages Â« Ã€ conserver Â» restent bloquÃ©s quoi qu'indique le fichier.
- **Groupe Link to Windows.** `com.hihonor.linktowindowsservice`, `com.hihonor.pcassistant` et `com.microsoftsdk.crossdeviceservicebroker` forment un groupe (colonne `groupe` : `link_to_windows`). Ã€ dÃ©sactiver ensemble, ou pas du tout : couper le broker Microsoft en laissant les deux autres actifs peut laisser un raccourci sans service derriÃ¨re. Si vous utilisez Link to Windows, n'y touchez pas. Pour restaurer, ramenez les trois (`--package` pour chacun, ou toute la session).
- **Diagnostic.** `com.hihonor.android.chr` (Â« Rapports de diagnostic Â», niveau modÃ©rÃ©) est volontairement absent de la proposition : son rÃ´le exact n'est pas testÃ©, notamment vis-Ã -vis de l'historique d'appels.
- **Choix de prudence.** `com.hihonor.awareness` et `com.hihonor.msdp` (dÃ©tection du contexte d'utilisation) sont classÃ©s Â« Ã€ conserver Â» avec une confiance moyenne. C'est un choix assumÃ© de stabilitÃ©, pas une certitude : il pourra Ã©voluer aprÃ¨s des tests sur appareil.

## CompatibilitÃ©

Le premier appareil visÃ© est le **HONOR Magic4 Lite**.

La compatibilitÃ© devra Ãªtre vÃ©rifiÃ©e pour chaque configuration :

- variante 4G ou 5G ;
- numÃ©ro de modÃ¨le ;
- version Android ;
- version de MagicOS ;
- rÃ©gion et firmware.

Une liste provenant d'un autre modÃ¨le HONOR, d'un firmware chinois ou d'un autre tÃ©lÃ©phone ne doit pas Ãªtre appliquÃ©e sans vÃ©rification. La liste de paquets dÃ©diÃ©e au Magic4 Lite sera constituÃ©e Ã  partir d'inventaires rÃ©els et validÃ©e progressivement.

## Guide utilisateur

### Avant de commencer

1. Sauvegarder les donnÃ©es importantes du tÃ©lÃ©phone.
2. Charger suffisamment la batterie.
3. VÃ©rifier que les appels, SMS, donnÃ©es mobiles, appareil photo, authentification, paiement et applications indispensables fonctionnent.
4. Ne pas traiter un paquet dont le rÃ´le n'est pas compris.
5. Conserver les rapports et sauvegardes gÃ©nÃ©rÃ©s par l'outil.

### Ã‰tape 1 â€” Activer les options dÃ©veloppeur

Sur le tÃ©lÃ©phone :

1. Ouvrir **ParamÃ¨tres â†’ Ã€ propos du tÃ©lÃ©phone**.
2. RepÃ©rer le **numÃ©ro de build** (l'intitulÃ© ou l'emplacement peut varier selon MagicOS).
3. Appuyer plusieurs fois sur ce numÃ©ro jusqu'Ã  l'activation du mode dÃ©veloppeur.
4. Revenir aux paramÃ¨tres et ouvrir **Options pour les dÃ©veloppeurs**.
5. Activer **DÃ©bogage USB**.

Ne pas modifier les autres options dÃ©veloppeur sans nÃ©cessitÃ©.

### Ã‰tape 2 â€” Installer ADB sur l'ordinateur

TÃ©lÃ©charger les **Android SDK Platform-Tools** depuis le site officiel de Google :

<https://developer.android.com/tools/releases/platform-tools>

Extraire l'archive dans un dossier accessible. HonorDebloat recherche automatiquement ADB dans les emplacements courants ou permet d'indiquer explicitement son chemin avec `--adb`.

Ã‰viter les exÃ©cutables ADB provenant de sites non officiels.

### Ã‰tape 3 â€” Connecter le tÃ©lÃ©phone

1. Relier le tÃ©lÃ©phone Ã  l'ordinateur avec un cÃ¢ble USB permettant le transfert de donnÃ©es.
2. DÃ©verrouiller le tÃ©lÃ©phone.
3. Ã€ l'apparition de la demande Â« Autoriser le dÃ©bogage USB ? Â», vÃ©rifier l'ordinateur indiquÃ©.
4. N'autoriser que son propre ordinateur.
5. VÃ©rifier la connexion depuis l'ordinateur :

~~~bash
adb devices
~~~

Le tÃ©lÃ©phone doit apparaÃ®tre avec l'Ã©tat device. Si l'Ã©tat est unauthorized, regarder l'Ã©cran du tÃ©lÃ©phone et accepter la demande. Ne pas poursuivre si l'appareil attendu n'est pas identifiÃ©.

### Ã‰tape 4 â€” Analyser les applications

1. Lancer HonorDebloat.
2. VÃ©rifier le modÃ¨le et les versions dÃ©tectÃ©s.
3. Lancer une **analyse sans modification**.
4. Examiner le nom, l'identifiant du paquet et la description. Le niveau de risque reste Â« non Ã©valuÃ© Â» tant qu'une analyse documentÃ©e n'a pas Ã©tÃ© rÃ©alisÃ©e.
5. Exporter et conserver les rapports localement si nÃ©cessaire. Les noms de packages peuvent rÃ©vÃ©ler des informations sur les applications installÃ©es : ne pas publier l'inventaire sans l'avoir vÃ©rifiÃ©.

**L'analyse seule (`python main.py`) ne dÃ©sactive et ne modifie rien. La classification de risque n'est pas encore validÃ©e : aucun package n'est dÃ©clarÃ© sÃ»r.**

### Ã‰tapes 5 Ã  8 â€” DÃ©sactiver une application

La dÃ©sactivation empÃªche une application de s'exÃ©cuter sans la supprimer : elle reste sur le tÃ©lÃ©phone, ne libÃ¨re pas d'espace et peut Ãªtre rÃ©activÃ©e Ã  tout moment. C'est la seule opÃ©ration proposÃ©e. Elle a Ã©tÃ© validÃ©e sur un HONOR Magic4 Lite rÃ©el (ANY-LX1, build 7.1.0.250(C431E65R2P3)) pour de nombreux packages, et la restauration pour l'un d'eux (l'Easter egg Android, appels et SMS vÃ©rifiÃ©s). Ne publiez aucun numÃ©ro de sÃ©rie, IMEI ou donnÃ©e personnelle dans vos retours.

**Ã‰tape 5 â€” VÃ©rifier la compatibilitÃ©**

~~~powershell
python main.py
~~~

La ligne Â« CompatibilitÃ© Â» doit afficher `compatible_exact`. Sinon, s'arrÃªter : le programme refuse d'agir sur un autre modÃ¨le ou une autre version.

**Ã‰tape 6 â€” Autoriser les applications Ã  dÃ©sactiver**

Le programme ne propose que les applications Ã©crites dans `local_data\allowlist.json`. Pour dÃ©marrer avec la sÃ©lection prudente (applications Ã  risque faible) :

~~~powershell
copy docs\allowlist.proposition.json local_data\allowlist.json
~~~

Pour en ajouter, consultez `docs/classification_magic4lite.csv` (niveau, confiance, rÃ´le, groupe, validÃ© sur appareil), puis ajoutez une entrÃ©e dans `packages` :

~~~json
"com.exemple.application": { "actions": ["disable"], "note": "Pourquoi je la dÃ©sactive" }
~~~

Ne mettez que `["disable"]` : le programme refuse toute autre action (un ancien fichier contenant `uninstall` est rejetÃ© avec un message explicite). Les packages classÃ©s Â« Ã€ conserver Â» sont refusÃ©s au chargement du fichier. Ce classement vient d'une analyse des noms de packages et n'est pas validÃ© sur appareil : en cas de doute, ne pas ajouter.

**Ã‰tape 7 â€” DÃ©sactiver**

~~~powershell
python main.py --clean --dry-run
python main.py --clean
~~~

Le premier ne modifie rien et montre l'aperÃ§u. Avec le second, Ã  Â« SÃ©lection Â», tapez `3d` (dÃ©sactiver le nÂ°3), `1d 4d` ou `2-5d`. Un rÃ©capitulatif s'affiche, puis il faut taper exactement la phrase demandÃ©e (`CONFIRMER 1 ACTION`, ou `CONFIRMER 3 ACTIONS` pour trois). Le programme s'arrÃªte Ã  la premiÃ¨re erreur et affiche le dossier de session (`sessions\...`) : notez-le.

DÃ©sactivez une Ã  trois applications Ã  la fois. AprÃ¨s chaque lot, redÃ©marrez et testez pendant quelques jours : appels, SMS, donnÃ©es mobiles, Wi-Fi, appareil photo, notifications, Play Store.

**Ã‰tape 8 â€” RÃ©activer ou annuler**

~~~powershell
python main.py --restore-session sessions\NOM-DU-DOSSIER
python main.py --restore-session sessions\NOM-DU-DOSSIER --package com.android.egg
~~~

La premiÃ¨re commande annule toute la session, la seconde un seul package. Tapez ensuite la phrase demandÃ©e (`CONFIRMER RESTAURER 1`). Pour dÃ©sactiver de nouveau, reprenez l'Ã©tape 7. Les commandes manuelles de secours sont dans la section Â« Restauration Â».

## Restauration

### Avec le programme (recommandÃ©)

Restauration testÃ©e avec succÃ¨s sur un HONOR Magic4 Lite rÃ©el (Easter egg Android).

Chaque `python main.py --clean` enregistre une session dans `sessions/` (Ã©tat d'origine de chaque package et journal des opÃ©rations). Exemple avec l'Easter egg Android (`com.android.egg`), le package le plus anodin de la liste proposÃ©e :

~~~powershell
python main.py --clean
# tapez 1d, puis CONFIRMER 1 ACTION
# le programme affiche : Session enregistrÃ©e : sessions\20261219T160000Z

python main.py --restore-session sessions\20261219T160000Z
# tapez CONFIRMER RESTAURER 1
~~~

`--dry-run` affiche ce qui serait restaurÃ© sans rien modifier, et `--package com.android.egg` limite la restauration Ã  un seul package. La restauration refuse d'agir si l'appareil (fabricant, modÃ¨le, version Android, build) ou l'utilisateur Android ne correspond pas Ã  la session. Elle refuse aussi tout package absent de l'inventaire enregistrÃ© dans la session ou dont l'Ã©tat y est diffÃ©rent, et tout package protÃ©gÃ© Ã  remettre en Â« dÃ©sactivÃ© Â» : n'utilisez que des sessions crÃ©Ã©es par vous.

### Ã€ la main, si le programme ne rÃ©pond plus

ADB suffit. Commencez par relever l'identifiant de l'utilisateur Android courant (souvent `0`) et remplacez-le dans les commandes suivantes :

~~~powershell
adb shell am get-current-user

# RÃ©activer un package dÃ©sactivÃ©
adb shell pm enable --user 0 com.android.egg

# Ramener un package retirÃ© pour l'utilisateur
adb shell cmd package install-existing --user 0 com.android.egg

# VÃ©rifier : liste des packages dÃ©sactivÃ©s (com.android.egg ne doit plus y figurer)
adb shell pm list packages -d --user 0
~~~

La rÃ©activation (`pm enable`) a Ã©tÃ© vÃ©rifiÃ©e sur le HONOR Magic4 Lite rÃ©el ; `install-existing` ne l'a pas Ã©tÃ©. La restauration rÃ©active un package (et le rÃ©installe pour l'utilisateur s'il avait Ã©tÃ© retirÃ© par un autre outil), mais ne rend pas ses donnÃ©es : une session n'est pas une sauvegarde complÃ¨te du tÃ©lÃ©phone.

## DÃ©pannage

| ProblÃ¨me | VÃ©rifications |
| --- | --- |
| Aucun appareil affichÃ© | Tester un cÃ¢ble USB de donnÃ©es, un autre port et vÃ©rifier les pilotes si nÃ©cessaire. |
| Ã‰tat unauthorized | DÃ©verrouiller le tÃ©lÃ©phone et accepter la demande de dÃ©bogage USB. |
| Plusieurs appareils affichÃ©s | DÃ©connecter les autres appareils ou sÃ©lectionner explicitement le bon. |
| Commande refusÃ©e | Le firmware peut interdire l'opÃ©ration ; ne pas chercher Ã  contourner la protection. |
| Application toujours visible | VÃ©rifier son Ã©tat et distinguer une icÃ´ne rÃ©siduelle d'une application active. |
| Fonction du tÃ©lÃ©phone en panne | Restaurer le dernier paquet modifiÃ© et joindre le journal au rapport de problÃ¨me. |

## SÃ©curitÃ© et limites

HonorDebloat utilise les interfaces ADB d'Android. Il ne contourne pas les protections du constructeur et ne garantit pas que toute application prÃ©installÃ©e puisse Ãªtre retirÃ©e.

Une opÃ©ration ADB peut rendre indisponible une fonction, perturber une mise Ã  jour ou provoquer un comportement inattendu. MÃªme une dÃ©sactivation rÃ©versible peut avoir des consÃ©quences si le paquet est utilisÃ© par d'autres composants.

- Utiliser l'outil uniquement sur un appareil que l'on possÃ¨de ou que l'on est autorisÃ© Ã  administrer.
- Ne jamais supprimer un paquet systÃ¨me sur la seule base de son nom.
- Ne pas considÃ©rer les listes communautaires comme une vÃ©ritÃ© universelle.
- Faire une sauvegarde des donnÃ©es importantes avant toute modification.
- En cas de doute, ne rien modifier.

**HonorDebloat est un projet indÃ©pendant et non officiel. Il n'est ni dÃ©veloppÃ©, ni approuvÃ©, ni pris en charge par HONOR, Google ou Android.**

## Feuille de route

Les cases ne sont cochÃ©es que pour une fonctionnalitÃ© prÃ©sente et testÃ©e (tests automatisÃ©s ; la validation sur tÃ©lÃ©phone rÃ©el est indiquÃ©e Ã  part).

- [x] DÃ©tection ADB et identification du modÃ¨le / firmware.
- [x] Inventaire des paquets installÃ©s et export de l'inventaire.
- [ ] Compiler et valider le compagnon Android de rÃ©cupÃ©ration des libellÃ©s ; fusionner ses rÃ©sultats avec l'inventaire ADB uniquement par identifiant de package exact.
- [ ] Profil documentÃ© pour HONOR Magic4 Lite (4G / 5G et variantes firmware).
- [x] Classification des applications avec justification et niveau de risque.
- [x] SÃ©lection individuelle ou multiple des applications (en ligne de commande ; une interface graphique reste Ã  Ã©tudier).
- [x] Mode dÃ©sactivation (validÃ© sur appareil rÃ©el pour dix-sept packages).
- [x] Nettoyage du cache uniquement aprÃ¨s dÃ©sactivation, si `--cache-only` est explicitement supportÃ© par l'appareil.
- [x] AperÃ§u des actions et confirmation explicite.
- [x] Sauvegarde de l'Ã©tat avant modification.
- [x] Restauration et vÃ©rification aprÃ¨s action.
- [x] Journaux lisibles et guide de dÃ©pannage.
- [ ] Tests sur appareil rÃ©el et documentation des rÃ©sultats (en cours : neuf packages validÃ©s, colonne `valide_appareil` du CSV).

## Signaler un problÃ¨me

Pour signaler un problÃ¨me, ouvrir une issue GitHub et indiquer :

- variante exacte du HONOR Magic4 Lite (4G / 5G) ;
- numÃ©ro de modÃ¨le ;
- version Android et MagicOS ;
- version de HonorDebloat ;
- systÃ¨me de l'ordinateur et version d'ADB ;
- Ã©tape concernÃ©e et message d'erreur exact ;
- paquet concernÃ©, si applicable.

Avant de joindre un journal, vÃ©rifier qu'il ne contient pas d'informations personnelles, d'identifiants ou de donnÃ©es sensibles. Ne jamais publier de numÃ©ro de sÃ©rie, IMEI, adresse e-mail ou identifiant de compte.

---

DÃ©pÃ´t : <https://github.com/shenri52/HonorDebloat>

