# Android Label Bridge

Petit compagnon Android local destiné à compléter l'inventaire ADB de HonorDebloat avec les libellés résolus par Android.

## État

**Prototype source uniquement — compilation et test sur appareil non effectués.** Il n'est pas encore intégré au programme Python. Ne considère pas ce composant comme prêt à utiliser avant compilation et validation sur le HONOR cible.

## Fonctionnement

- Énumère les applications visibles pour l'utilisateur Android qui exécute le compagnon.
- Utilise `PackageManager.getApplicationLabel()` pour obtenir le libellé dans la langue active du téléphone.
- Associe chaque libellé à son identifiant exact de package.
- Exclut le compagnon lui-même du résultat.
- Produit un JSON local avec `package`, `app_label`, `display_name`, les sources et `entry_type`.
- N'exécute aucune commande de modification, ne désactive ni ne désinstalle rien.
- Ne demande pas l'accès Internet, aux contacts, aux fichiers privés, aux comptes ou aux identifiants de l'appareil.

Le JSON ne contient que les entrées retournées par `PackageManager`. La future intégration Python devra joindre les libellés à l'inventaire ADB par égalité exacte du champ `package`. Elle ne devra jamais créer de package à partir d'un libellé, ni écraser un identifiant technique.

## Visibilité des packages

Android 11 et versions ultérieures filtrent par défaut les packages visibles par une application. Voir la [documentation Android sur la visibilité des packages](https://developer.android.com/training/package-visibility/declaring) et la [référence PackageManager](https://developer.android.com/reference/android/content/pm/PackageManager#getApplicationLabel(android.content.pm.ApplicationInfo)). Le manifeste déclare donc `QUERY_ALL_PACKAGES` pour ce petit outil local. Cette visibilité étendue est sensible et soumise aux règles de distribution Google Play ; ce projet est prévu pour une installation locale/sideload, pas pour une publication Play Store.

La permission n'est pas une autorisation d'accéder aux données internes des autres applications : le compagnon ne lit que les métadonnées de libellé et le nom de package exposés par `PackageManager`.

## Confidentialité et permissions (à lire avant l'installation)

- La permission `QUERY_ALL_PACKAGES` permet au compagnon de voir la liste de **toutes** les applications installées. Cette liste peut révéler des habitudes : banque, santé, rencontres, religion, travail.
- Le compagnon **n'a aucun accès Internet** (le manifeste ne déclare pas la permission `INTERNET`, et un test du dépôt le vérifie) et n'envoie rien. Il écrit un fichier JSON local que vous exportez vous-même.
- Ce fichier contient les noms de vos applications : ne le publiez jamais tel quel (issue, forum, capture d'écran).
- N'installez que l'APK que vous avez compilé vous-même après avoir relu le code, et désinstallez-le quand vous avez fini.

## Compilation avec Android Studio

1. Installer Android Studio et un JDK 17.
2. Ouvrir le dossier `android-label-bridge` comme projet.
3. Laisser Android Studio synchroniser Gradle et installer les composants SDK manquants (compile SDK 35).
4. Lancer **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
5. Le premier APK debug devrait être créé sous `app/build/outputs/apk/debug/app-debug.apk`.

Aucun Gradle Wrapper n'est inclus à ce stade. Android Studio gère la version Gradle du projet lors de la synchronisation.

## Validation ultérieure sur le téléphone

Après revue du code et compilation :

1. Installer l'APK debug avec ADB.
2. Ouvrir **HonorDebloat Label Bridge** sur le téléphone.
3. Appuyer sur **Lire les libellés**.
4. Appuyer sur **Exporter le JSON** et choisir le dossier Téléchargements.
5. Vérifier localement le JSON exporté ; il contient les noms des applications installées et doit rester privé.
6. Récupérer le fichier depuis le PC avec ADB, en adaptant le chemin si un autre dossier a été choisi :
   ```powershell
   C:\platform-tools\adb.exe pull /sdcard/Download/honor_labels.json
   ```

Le nom du fichier et le chemin dépendent du choix effectué dans le sélecteur Android. Ne lance pas cette procédure tant que le compagnon n'a pas été compilé et relu.

## Limites connues

- Le compagnon lit les libellés de packages, pas les raccourcis de paramètres ni les entrées de navigation telles que « Gestion SIM » lorsqu'elles ne correspondent pas à une application distincte.
- Un package peut être un service ou un composant sans icône de lanceur ; il peut néanmoins avoir un libellé.
- Plusieurs packages peuvent avoir des libellés identiques.
- Un libellé peut être vide ou absent ; dans ce cas `app_label` vaut `null` et `display_name` retombe sur l'identifiant du package.
- La langue est celle résolue par Android pour l'application au moment de la lecture.
- La liste doit être comparée à l'inventaire ADB du même utilisateur Android. Les entrées non appariées ne doivent pas être fusionnées automatiquement.
- Aucun test de compilation ni test sur HONOR Magic4 Lite n'a encore été réalisé.
