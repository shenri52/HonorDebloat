# HonorDebloat

**Nettoyer les applications préinstallées d'un HONOR Magic4 Lite, sans root.**

HonorDebloat est un outil indépendant en développement. Son premier prototype réalise un inventaire ADB en lecture seule. Les fonctions de désinstallation, désactivation, restauration et classification des risques ne sont pas encore implémentées.

## État des fonctionnalités

| Fonctionnalité | État |
| --- | --- |
| Détection ADB et choix explicite de l'appareil | Prototype implémenté, test réel à effectuer |
| Lecture des propriétés modèle / Android / build | Prototype implémenté |
| Vérification du profil cible | Contrôle strict implémenté, à valider sur appareil |
| Inventaire des packages de l'utilisateur Android courant | Prototype implémenté |
| Export JSON et CSV | Implémenté |
| Classification des risques | Non implémentée |
| Désinstallation / désactivation | Non implémentées |
| Restauration et interface graphique | Non implémentées |

## Configuration Windows 10

1. Installer Python 3.10 ou plus récent.
2. Télécharger Android SDK Platform-Tools depuis le site officiel : https://developer.android.com/tools/releases/platform-tools
3. Extraire Platform-Tools et ajouter son dossier au PATH, ou conserver le chemin vers adb.exe.
4. Activer le débogage USB sur le téléphone, le connecter et accepter la clé RSA de l'ordinateur.

Vérifier dans PowerShell :

    python --version
    adb devices

## Lancer l'inventaire

Depuis le dossier du projet :

    python main.py

Si ADB n'est pas dans le PATH :

    python main.py --adb "C:\Android\platform-tools\adb.exe"

Si plusieurs appareils ADB autorisés sont connectés, choisir explicitement l'appareil pour cette session :

    python main.py --serial "SERIAL_ADB"

Le numéro de série sert uniquement à adresser les commandes ADB. Il n'est jamais écrit dans les rapports.

Les rapports JSON et CSV sont créés dans le dossier reports. Vérifie leur contenu avant tout partage.

## Sécurité du prototype

- Aucune commande ADB de modification du téléphone n'est présente dans ce prototype.
- Aucun package n'est sélectionné automatiquement ; selected vaut toujours false.
- Tous les packages sont classés unassessed : aucun n'est déclaré sûr ou supprimable.
- Une configuration différente ou incomplète est signalée comme non vérifiée. L'inventaire en lecture seule reste possible.
- L'utilisateur Android courant est détecté au lieu de supposer systématiquement l'utilisateur 0.
- Le numéro de série ADB n'est pas exporté.
- Les commandes ADB sont exécutées sans shell Windows et avec un délai maximal.
- Les rapports locaux sont ignorés par Git.

## Tests

Exécuter les tests unitaires :

    python -m unittest discover -s tests -v

Les tests couvrent le parsing de la sortie du gestionnaire de paquets. Ils ne remplacent pas un test sur le HONOR Magic4 Lite réel.

## Profil cible initial

- Appareil : HONOR Magic4 Lite 5G
- Modèle : ANY-LX1
- Android : 13
- MagicOS : 7.1
- Build : 7.1.0.250(C431E65R2P3)
- SoC : Qualcomm Snapdragon 680

La compatibilité exacte ne sera considérée comme validée qu'après comparaison des propriétés réellement retournées par l'appareil. Les profils et listes de packages seront fondés sur des inventaires collectés sur ce firmware précis.

## Principes du projet

- Aucun paquet précoché.
- Aucun paquet déclaré supprimable sans analyse documentée.
- Inventaire initial sans modification.
- Confirmation explicite avant toute future opération.
- Journalisation et restauration à développer avant les fonctions de modification.
- Aucun IMEI, numéro de série, identifiant de compte ou autre donnée personnelle dans le dépôt.

## Dépôt

https://github.com/shenri52/HonorDebloat
