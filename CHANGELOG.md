# Journal des modifications

Le projet n'a pas encore de version publiée. Ce journal regroupe les évolutions notables.

## Non publié

### Classement
- Recoupement avec la base de UAD-ng (non copiée, licence GPL-3.0) : `sdksandbox`, `printspooler` et `dynsystem` passent en « À conserver » (83 packages protégés), la confiance est relevée pour 12 rôles corroborés, et `python -m honor_debloat.recoupement` refait la comparaison. Voir `docs/recoupement_uad-ng.md`.

### Retrait
- **La désinstallation est retirée du programme** (menus, sélection `u`, action `uninstall`) : elle n'avait jamais été validée sur un téléphone réel. Seule la désactivation, réversible, est proposée ; une liste d'autorisation contenant `uninstall` est refusée avec un message explicite.

### Sécurité et fiabilité
- Une restauration lue dans une session ne peut plus remettre un package protégé à l'état « désactivé » (session falsifiée). Chaque restauration est rattachée à l'inventaire enregistré dans la session, et le contrôle de compatibilité compare aussi la version d'Android, le fabricant, l'appareil et le produit.
- Le journal est écrit **avant** chaque action : une interruption brutale laisse une opération restaurable. Les lignes de journal tronquées ou incomplètes sont ignorées avec un avertissement.
- `--actions` utilise le même moteur journalisé que `--clean` : toute désactivation crée une session restaurable.
- Une réponse ADB vide n'est plus prise pour un package absent.
- Les messages d'erreur sont débarrassés du numéro de série avant d'être journalisés.
- Le chemin de l'ADB utilisé est affiché au démarrage.

### Utilisation
- Résumé d'arrêt détaillé quand une action échoue en `--clean`, avec la commande exacte de reprise.
- Liste de vérifications après désactivation : colonne `verification` du classement, affichée à la fin de `--clean` et `--actions` pour chaque package désactivé.
- `com.hihonor.hnstartupguide` (assistant de configuration, exécuté après une réinitialisation d'usine) et `com.hihonor.lens` (lecture des QR codes) passent en « À conserver » : le programme refuse de les désactiver.
- Le script d'urgence ignore les sessions d'un autre modèle de téléphone (un dépôt par téléphone) et vérifie les codes retour d'ADB.
- Dependabot attend 14 jours avant de proposer une nouvelle version d'une action GitHub.
- Un test dépendait des fins de ligne de la plateforme et échouait sous Windows : corrigé.
- Script de récupération d'urgence : `--recovery-script` génère, sans téléphone, un script PowerShell autonome qui réactive ou réinstalle les packages modifiés (jamais l'inverse), avec ADB seul.
- Avertissements non bloquants : package non validé sur appareil, groupe de packages liés traité en partie.
- Le classement expose la confiance, le statut « validé sur appareil » (désactivation) avec sa date, et les groupes de packages liés. Dix-neuf packages sont validés à ce jour sur un HONOR Magic4 Lite.
- Les inventaires affichent le risque issu du classement ; deux exports dans la même seconde ne s'écrasent plus.

### Projet
- Licence MIT, `SECURITY.md`, `CONTRIBUTING.md`, formulaires d'issues, Dependabot pour les actions GitHub.
- Workflows : permissions minimales et actions fixées par SHA ; le workflow Android se déclenche sur `main`.
- Compagnon Android : `minSdk` relevé à 24, avertissement de confidentialité sur `QUERY_ALL_PACKAGES`, test garantissant qu'aucune autre permission (Internet notamment) n'est demandée.
- Tests de CI : aucun fichier privé suivi par Git, règles `.gitignore` obligatoires.
