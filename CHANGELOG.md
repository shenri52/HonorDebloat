# Journal des modifications

Le projet n'a pas encore de version publiÃ©e. Ce journal regroupe les Ã©volutions notables.

## Non publiÃ©

### Classement
- Recoupement avec la base de UAD-ng (non copiÃ©e, licence GPL-3.0) : `sdksandbox`, `printspooler` et `dynsystem` passent en Â« Ã€ conserver Â» (83 packages protÃ©gÃ©s), la confiance est relevÃ©e pour 12 rÃ´les corroborÃ©s, et `python -m honor_debloat.recoupement` refait la comparaison. Voir `docs/recoupement_uad-ng.md`.

### Retrait
- **La dÃ©sinstallation est retirÃ©e du programme** (menus, sÃ©lection `u`, action `uninstall`) : elle n'avait jamais Ã©tÃ© validÃ©e sur un tÃ©lÃ©phone rÃ©el. Seule la dÃ©sactivation, rÃ©versible, est proposÃ©e ; une liste d'autorisation contenant `uninstall` est refusÃ©e avec un message explicite.

### SÃ©curitÃ© et fiabilitÃ©
- Une restauration lue dans une session ne peut plus remettre un package protÃ©gÃ© Ã  l'Ã©tat Â« dÃ©sactivÃ© Â» (session falsifiÃ©e). Chaque restauration est rattachÃ©e Ã  l'inventaire enregistrÃ© dans la session, et le contrÃ´le de compatibilitÃ© compare aussi la version d'Android, le fabricant, l'appareil et le produit.
- Le journal est Ã©crit **avant** chaque action : une interruption brutale laisse une opÃ©ration restaurable. Les lignes de journal tronquÃ©es ou incomplÃ¨tes sont ignorÃ©es avec un avertissement.
- `--actions` utilise le mÃªme moteur journalisÃ© que `--clean` : toute dÃ©sactivation crÃ©e une session restaurable.
- Une rÃ©ponse ADB vide n'est plus prise pour un package absent.
- Les messages d'erreur sont dÃ©barrassÃ©s du numÃ©ro de sÃ©rie avant d'Ãªtre journalisÃ©s.
- Le chemin de l'ADB utilisÃ© est affichÃ© au dÃ©marrage.

### Utilisation
- RÃ©sumÃ© d'arrÃªt dÃ©taillÃ© quand une action Ã©choue en `--clean`, avec la commande exacte de reprise.
- Liste de vÃ©rifications aprÃ¨s dÃ©sactivation : colonne `verification` du classement, affichÃ©e Ã  la fin de `--clean` et `--actions` pour chaque package dÃ©sactivÃ©.
- `com.hihonor.hnstartupguide` (assistant de configuration, exÃ©cutÃ© aprÃ¨s une rÃ©initialisation d'usine) et `com.hihonor.lens` (lecture des QR codes) passent en Â« Ã€ conserver Â» : le programme refuse de les dÃ©sactiver.
- Le script d'urgence ignore les sessions d'un autre modÃ¨le de tÃ©lÃ©phone (un dÃ©pÃ´t par tÃ©lÃ©phone) et vÃ©rifie les codes retour d'ADB.
- Dependabot attend 14 jours avant de proposer une nouvelle version d'une action GitHub.
- Un test dÃ©pendait des fins de ligne de la plateforme et Ã©chouait sous Windows : corrigÃ©.
- Script de rÃ©cupÃ©ration d'urgence : `--recovery-script` gÃ©nÃ¨re, sans tÃ©lÃ©phone, un script PowerShell autonome qui rÃ©active ou rÃ©installe les packages modifiÃ©s (jamais l'inverse), avec ADB seul.
- Avertissements non bloquants : package non validÃ© sur appareil, groupe de packages liÃ©s traitÃ© en partie.
- Le classement expose la confiance, le statut Â« validÃ© sur appareil Â» (dÃ©sactivation) avec sa date, et les groupes de packages liÃ©s. Neuf packages sont validÃ©s Ã  ce jour sur un HONOR Magic4 Lite.
- Les inventaires affichent le risque issu du classement ; deux exports dans la mÃªme seconde ne s'Ã©crasent plus.

### Projet
- Licence MIT, `SECURITY.md`, `CONTRIBUTING.md`, formulaires d'issues, Dependabot pour les actions GitHub.
- Workflows : permissions minimales et actions fixÃ©es par SHA ; le workflow Android se dÃ©clenche sur `main`.
- Compagnon Android : `minSdk` relevÃ© Ã  24, avertissement de confidentialitÃ© sur `QUERY_ALL_PACKAGES`, test garantissant qu'aucune autre permission (Internet notamment) n'est demandÃ©e.
- Tests de CI : aucun fichier privÃ© suivi par Git, rÃ¨gles `.gitignore` obligatoires.

