# Politique de sécurité

HonorDebloat est un **prototype expérimental** maintenu par un particulier. Il modifie l'état de packages Android par ADB : une faille peut donc avoir un effet réel sur un téléphone. Seule la branche `main` est suivie.

## Signaler une vulnérabilité

Utilisez le signalement privé de GitHub : onglet **Security**, page **Advisories**, bouton **Report a vulnerability**. N'ouvrez pas d'issue publique contenant les détails d'une faille.

Indiquez la version ou le commit, ce que vous avez observé, et une façon de le reproduire. Le projet est maintenu sur le temps libre d'une personne : aucun délai de réponse n'est garanti, mais chaque signalement est lu.

## Ce qui compte comme une vulnérabilité

- Contournement de la liste des packages protégés ou de la liste d'autorisation.
- Injection de commande dans un appel ADB (nom de package, identifiant utilisateur, chemin).
- Exécution d'un programme inattendu à la place de l'ADB officiel.
- Restauration de session détournée par un fichier de session modifié.
- Fuite d'informations personnelles dans un rapport, un journal ou un fichier suivi par Git.

## Ce qui n'en est pas une

- Une fonction qui cesse de marcher après la désactivation d'un package : ouvrez une issue normale, puis restaurez avec `--restore-session`.
- Un comportement sur un appareil autre que le HONOR Magic4 Lite (ANY-LX1) : le projet n'a été testé que sur celui-ci.

## Avant de publier un rapport ou un journal

Les dossiers `local_data/`, `reports/` et `sessions/` restent sur votre PC et ne doivent jamais être publiés tels quels : ils contiennent la liste des applications que vous avez installées. N'ajoutez jamais de numéro de série, d'IMEI, de sortie brute de `dumpsys` ou de `pm list packages` à une issue publique.

## Sessions de restauration

N'exécutez jamais `--restore-session` sur une session reçue d'une autre personne : une session est un fichier modifiable, et rien ne la signe. Utilisez uniquement celles que le programme a créées chez vous.
