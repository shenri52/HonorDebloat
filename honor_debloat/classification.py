"""Classement des paquets système observés sur le HONOR Magic4 Lite (ANY-LX1).

Classement établi par analyse des noms de paquets et de leur rôle connu. Il n'a PAS été
validé sur le téléphone, sauf les paquets de VERIFIED_ON_DEVICE (testés sur appareil réel) :
la colonne « confiance » dit à quel point chaque ligne est sûre.

Niveaux :
  K  À conserver  -> bloqué en dur (traité comme protection préventive, non autorisable).
  M  Modéré       -> peut retirer une fonction secondaire ; jamais proposé d'office.
  O  Optionnelle  -> application visible sans danger technique ; selon vos usages.
  L  Faible       -> invisible ou inutile pour la plupart des usages ; seule proposée.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

KEEP, MODERATE, OPTIONAL, LOW = "K", "M", "O", "L"
TIER_LABELS = {
    KEEP: "À conserver",
    MODERATE: "Risque modéré",
    OPTIONAL: "Application optionnelle",
    LOW: "Risque faible",
}
H, MID = "haute", "moyenne"

# (paquet, niveau, confiance, rôle)
_ROWS = [
    # --- Android de base -------------------------------------------------------
    ("com.android.apps.tag", MODERATE, MID, "Lecture des étiquettes NFC."),
    ("com.android.backupconfirm", KEEP, H, "Confirmation des sauvegardes système."),
    ("com.android.bookmarkprovider", LOW, H, "Fournisseur de favoris (déjà désactivé)."),
    ("com.android.calllogbackup", KEEP, H, "Sauvegarde du journal d'appels."),
    ("com.android.cellbroadcastreceiver.overlay", KEEP, H, "Overlay des alertes d'urgence."),
    ("com.android.chrome", OPTIONAL, H, "Navigateur Chrome : à garder si c'est votre seul navigateur."),
    ("com.android.companiondevicemanager", KEEP, H, "Appairage des appareils associés."),
    ("com.android.cts.ctsshim", KEEP, H, "Composant de compatibilité Android."),
    ("com.android.cts.priv.ctsshim", KEEP, H, "Composant de compatibilité Android."),
    ("com.android.dreams.phototable", LOW, H, "Économiseur d'écran photo (déjà désactivé)."),
    ("com.android.dynsystem", KEEP, MID,
     "Mises à jour système dynamiques (usage de développeur) : aucun gain à le désactiver, "
     "et UAD-ng le classe « Expert »."),
    ("com.android.egg", LOW, H, "Easter egg Android."),
    ("com.android.fingerprintres.overlay", KEEP, H, "Overlay de ressources système."),
    ("com.android.frameworkres.overlay", KEEP, H, "Overlay de ressources système."),
    ("com.android.frameworkreshnext.overlay", KEEP, H, "Overlay de ressources système."),
    ("com.android.htmlviewer", LOW, H,
     "Visionneuse de fichiers HTML locaux. Désactivé sans anomalie sur le Magic4 Lite ; "
     "UAD-ng le classe « Expert » : à vérifier si une application affiche des pages HTML locales."),
    ("com.android.inputdevices", KEEP, H, "Périphériques d'entrée."),
    ("com.android.internal.systemui.navbar.gestural", KEEP, H, "Barre de navigation par gestes."),
    ("com.android.internal.systemui.navbar.hide", KEEP, H, "Barre de navigation."),
    ("com.android.localtransport", KEEP, H, "Transport de sauvegarde local."),
    ("com.android.managedprovisioning", KEEP, MID, "Provisionnement des profils professionnels."),
    ("com.android.mtp", KEEP, H, "Transfert de fichiers USB (MTP)."),
    ("com.android.pacprocessor", KEEP, H, "Traitement des scripts proxy."),
    ("com.android.printspooler", KEEP, H,
     "Gestion de l'impression, y compris « Enregistrer au format PDF » : à conserver. "
     "UAD-ng le classe « Expert »."),
    ("com.android.providers.blockednumber", KEEP, H, "Numéros bloqués."),
    ("com.android.providers.calendar", KEEP, H, "Données de l'agenda."),
    ("com.android.providers.contacts", KEEP, H, "Données des contacts."),
    ("com.android.providers.downloads", KEEP, H, "Gestionnaire de téléchargements."),
    ("com.android.providers.downloads.ui", KEEP, MID, "Interface des téléchargements."),
    ("com.android.providers.partnerbookmarks", KEEP, MID, "Favoris partenaires."),
    ("com.android.providers.userdictionary", KEEP, H, "Dictionnaire utilisateur du clavier."),
    ("com.android.proxyhandler", KEEP, H, "Gestion du proxy réseau."),
    ("com.android.sharedstoragebackup", KEEP, H, "Sauvegarde du stockage partagé."),
    ("com.android.statementservice", KEEP, H, "Vérification des liens d'applications."),
    ("com.android.systemui.overlay", KEEP, H, "Overlay de l'interface système."),
    ("com.android.vending", KEEP, H, "Google Play Store."),
    ("com.android.wallpaper.livepicker", LOW, H, "Fonds d'écran animés (déjà désactivé)."),
    ("com.android.wallpaperbackup", KEEP, H, "Sauvegarde des fonds d'écran."),
    ("com.android.wallpapercropper", KEEP, H, "Recadrage des fonds d'écran."),
    # --- Google ---------------------------------------------------------------
    ("com.google.android.adservices.api", MODERATE, H,
     "Module AdServices (Privacy Sandbox, introduit avec Android 13) : API publicitaires, "
     "composants inactifs par défaut d'après UAD-ng."),
    ("com.google.android.apps.accessibility.voiceaccess", OPTIONAL, H, "Voice Access (déjà désactivé)."),
    ("com.google.android.apps.docs", OPTIONAL, H, "Google Drive."),
    ("com.google.android.apps.maps", OPTIONAL, H, "Google Maps."),
    ("com.google.android.apps.messaging", KEEP, MID, "Google Messages : probablement l'application SMS par défaut."),
    ("com.google.android.apps.photos", OPTIONAL, H, "Google Photos."),
    ("com.google.android.apps.restore", MODERATE, MID, "Transfert de données (déjà désactivé)."),
    ("com.google.android.apps.setupwizard.searchselector", KEEP, MID, "Assistant de configuration."),
    ("com.google.android.apps.tachyon", OPTIONAL, H, "Google Meet (déjà désactivé)."),
    ("com.google.android.apps.wellbeing", OPTIONAL, H, "Bien-être numérique (déjà désactivé)."),
    ("com.google.android.apps.youtube.music", OPTIONAL, H, "YouTube Music (déjà désactivé)."),
    ("com.google.android.appsearch.apk", KEEP, H, "Recherche interne Android."),
    ("com.google.android.as", MODERATE, H, "Android System Intelligence (suggestions, réponses intelligentes)."),
    ("com.google.android.as.oss", MODERATE, H, "Private Compute Services."),
    ("com.google.android.cellbroadcastreceiver", KEEP, H, "Alertes d'urgence."),
    ("com.google.android.cellbroadcastservice", KEEP, H, "Alertes d'urgence."),
    ("com.google.android.configupdater", KEEP, H, "Mise à jour de configuration système."),
    ("com.google.android.documentsui", KEEP, H, "Sélecteur de fichiers système."),
    ("com.google.android.ext.services", KEEP, H, "Services Android étendus."),
    ("com.google.android.ext.shared", KEEP, H, "Services Android étendus."),
    ("com.google.android.federatedcompute", MODERATE, H, "Apprentissage fédéré Google."),
    ("com.google.android.feedback", LOW, MID, "Envoi de retours à Google."),
    ("com.google.android.gm", OPTIONAL, H, "Gmail."),
    ("com.google.android.gms.location.history", MODERATE, H, "Historique des positions (Chronologie)."),
    ("com.google.android.gms.supervision", MODERATE, MID, "Contrôle parental (déjà désactivé)."),
    ("com.google.android.googlequicksearchbox", MODERATE, H,
     "Application Google : moteur de « OK Google », de Google Lens, du fil Discover et de la "
     "recherche ; la désactiver coupe ces fonctions (UAD-ng : Advanced)."),
    ("com.google.android.ims", KEEP, MID, "Services IMS : VoLTE et appels Wi-Fi (déjà désactivé)."),
    ("com.google.android.marvin.talkback", OPTIONAL, H, "TalkBack, lecteur d'écran (déjà désactivé)."),
    ("com.google.android.modulemetadata", KEEP, H, "Métadonnées des modules système."),
    ("com.google.android.ondevicepersonalization.services", MODERATE, H, "Personnalisation sur l'appareil."),
    ("com.google.android.onetimeinitializer", KEEP, MID, "Initialisation des services Google."),
    ("com.google.android.overlay.gmsconfig.asi", KEEP, H, "Overlay de configuration Google."),
    ("com.google.android.overlay.gmsconfig.common", KEEP, H, "Overlay de configuration Google."),
    ("com.google.android.overlay.gmsconfig.gsa", KEEP, H, "Overlay de configuration Google."),
    ("com.google.android.overlay.gmsconfig.photos", KEEP, H, "Overlay de configuration Google."),
    ("com.google.android.overlay.modules.captiveportallogin.forframework", KEEP, H, "Overlay de modules système."),
    ("com.google.android.overlay.modules.documentsui", KEEP, H, "Overlay de modules système."),
    ("com.google.android.overlay.modules.ext.services", KEEP, H, "Overlay de modules système."),
    ("com.google.android.overlay.modules.modulemetadata.forframework", KEEP, H, "Overlay de modules système."),
    ("com.google.android.overlay.modules.permissioncontroller", KEEP, H, "Overlay de modules système."),
    ("com.google.android.overlay.modules.permissioncontroller.forframework", KEEP, H, "Overlay de modules système."),
    ("com.google.android.partnersetup", KEEP, MID, "Configuration partenaire des services Google."),
    ("com.google.android.photopicker", KEEP, H, "Sélecteur de photos système."),
    ("com.google.android.printservice.recommendation", LOW, H, "Recommandations de services d'impression."),
    ("com.google.android.projection.gearhead", OPTIONAL, MID, "Android Auto."),
    ("com.google.android.providers.media.module", KEEP, H, "Bibliothèque multimédia du système."),
    ("com.google.android.safetycenter.resources", KEEP, H, "Ressources du centre de sécurité."),
    ("com.google.android.sdksandbox", KEEP, MID,
     "Environnement d'exécution des SDK publicitaires (Privacy Sandbox) : aucun gain à le "
     "désactiver, et UAD-ng le classe « Unsafe »."),
    ("com.google.android.syncadapters.calendar", MODERATE, MID, "Synchronisation Google Agenda (déjà désactivé)."),
    ("com.google.android.tts", MODERATE, MID, "Synthèse vocale Google (Maps, lecteur d'écran)."),
    ("com.google.android.videos", OPTIONAL, H, "Google TV (déjà désactivé)."),
    ("com.google.android.youtube", OPTIONAL, H, "YouTube (déjà désactivé)."),
    ("com.google.mainline.adservices", MODERATE, H, "Module publicitaire Google."),
    ("com.google.mainline.telemetry", MODERATE, MID, "Télémétrie des modules Google."),
    # --- HONOR ----------------------------------------------------------------
    ("com.hihonor.HnMultiScreenShot", MODERATE, MID, "Capture d'écran multi-fenêtres."),
    ("com.hihonor.aipluginengine", MODERATE, MID, "Moteur de plugins d'intelligence artificielle."),
    ("com.hihonor.airlink", MODERATE, MID, "Partage AirLink."),
    ("com.hihonor.android.FloatTasks", MODERATE, H, "Tâches flottantes et bulle de navigation (NaviDot)."),
    ("com.hihonor.android.chr", MODERATE, MID, "Rapports de diagnostic."),
    ("com.hihonor.android.instantshare", MODERATE, MID, "Partage rapide entre appareils."),
    ("com.hihonor.android.launcher", KEEP, H, "Lanceur d'applications et écran d'accueil HONOR."),
    ("com.hihonor.android.magicx.media.audioengine", KEEP, MID, "Moteur audio."),
    ("com.hihonor.android.mirrorshare", MODERATE, MID, "Duplication d'écran."),
    ("com.hihonor.android.projectmenu", MODERATE, MID,
     "Projection d'écran. Constaté sur l'appareil (2026-12-26) : le bouton « Projection sans fil » "
     "de « Plus de paramètres » ne répond plus, sans plantage."),
    ("com.hihonor.android.thememanager", MODERATE, MID, "Thèmes (déjà désactivé)."),
    ("com.hihonor.android.upgradeguide", MODERATE, MID,
     "Guide affiché après une mise à jour. Constaté sur l'appareil (2026-12-23) : "
     "sa désactivation coupe les mises à jour par Wi-Fi ; à ne désactiver que si vous "
     "ne recevez plus de mises à jour."),
    ("com.hihonor.assetsync", KEEP, MID, "Synchronisation de ressources système."),
    ("com.hihonor.assistant", MODERATE, MID, "Assistant HONOR (déjà désactivé)."),
    ("com.hihonor.audioaccessorymanager", MODERATE, MID, "Accessoires audio."),
    ("com.hihonor.autoinstallapkfrommcc", MODERATE, H, "Installation automatique d'applications selon l'opérateur."),
    ("com.hihonor.awareness", KEEP, MID, "Détection du contexte d'utilisation."),
    ("com.hihonor.behaviorauth", KEEP, MID, "Authentification comportementale."),
    ("com.hihonor.brain", MODERATE, MID, "Suggestions intelligentes."),
    ("com.hihonor.browserhomepage", MODERATE, MID, "Page d'accueil du navigateur HONOR."),
    ("com.hihonor.calculator", OPTIONAL, H, "Calculatrice."),
    ("com.hihonor.calendar", OPTIONAL, H, "Agenda HONOR (déjà désactivé)."),
    ("com.hihonor.camera", KEEP, H, "Application Appareil photo HONOR."),
    ("com.hihonor.carrierlocation", KEEP, MID, "Localisation liée à l'opérateur."),
    ("com.hihonor.contacts", MODERATE, MID, "Contacts HONOR (déjà désactivé)."),
    ("com.hihonor.contacts.sync", KEEP, MID, "Synchronisation des contacts."),
    ("com.hihonor.cooperatedconfig", KEEP, MID, "Configuration coopérative système."),
    ("com.hihonor.deskclock", MODERATE, H, "Horloge et alarmes : essentielle sauf autre application d'alarme."),
    ("com.hihonor.detectrepair", KEEP, MID, "Détection et réparation système."),
    ("com.hihonor.filemanager", OPTIONAL, H, "Gestionnaire de fichiers HONOR."),
    ("com.hihonor.game.kitserver", MODERATE, MID, "Services de jeu."),
    ("com.hihonor.gameassistant", OPTIONAL, MID, "Assistant de jeu."),
    ("com.hihonor.hndockbar", MODERATE, MID, "Barre latérale HONOR (dock multi-fenêtres)."),
    ("com.hihonor.hnmediagraph", KEEP, MID, "Pipeline multimédia."),
    ("com.hihonor.hnpanpayservice", MODERATE, MID,
     "Service lié au paiement HONOR : rôle exact non documenté publiquement ; "
     "UAD-ng le juge retirable sans risque."),
    ("com.hihonor.hnstartupguide", KEEP, MID,
     "Guide de démarrage (assistant de configuration) : exécuté au premier démarrage, après une "
     "réinitialisation d'usine et après une mise à jour ; le désactiver risque de bloquer la "
     "configuration, sans aucun gain."),
    ("com.hihonor.iconnect", MODERATE, MID, "Connexion entre appareils."),
    ("com.hihonor.id", KEEP, MID, "Compte HONOR ID."),
    ("com.hihonor.imedia.sws", KEEP, MID, "Effets sonores."),
    ("com.hihonor.koBackup", MODERATE, MID,
     "Sauvegarde HONOR : sa désactivation empêche de créer et de restaurer une sauvegarde HONOR."),
    ("com.hihonor.lbs", KEEP, MID, "Services de localisation HONOR."),
    ("com.hihonor.lens", KEEP, H,
     "HONOR Lens : sert à lire les QR codes (confirmé par l'utilisateur)."),
    ("com.hihonor.linktowindowsservice", LOW, MID, "Liaison avec Windows."),
    ("com.hihonor.magazine", MODERATE, MID, "Magazine de l'écran de verrouillage."),
    ("com.hihonor.medialibrary", KEEP, MID, "Bibliothèque multimédia HONOR."),
    ("com.hihonor.mediamaterial", MODERATE, MID, "Ressources de montage vidéo."),
    ("com.hihonor.mmitest", LOW, H, "Outil de test en usine."),
    ("com.hihonor.motionservice", KEEP, MID, "Gestes et mouvements."),
    ("com.hihonor.msdp", KEEP, MID, "Plateforme de détection de contexte."),
    ("com.hihonor.nearby", MODERATE, MID, "Appareils à proximité."),
    ("com.hihonor.numberidentity", MODERATE, H, "Identification des numéros appelants."),
    ("com.hihonor.ouc", KEEP, H, "Mises à jour système (OTA)."),
    ("com.hihonor.pcassistant", LOW, MID, "Assistant PC."),
    ("com.hihonor.photos", KEEP, MID, "Galerie HONOR, liée à l'appareil photo."),
    ("com.hihonor.powergenie", KEEP, H, "Service HONOR de gestion de l'énergie et des applications en arrière-plan."),
    ("com.hihonor.printservice", LOW, MID,
     "Service d'impression HONOR. Constaté sur l'appareil (2026-12-23) : dans le menu Impression, "
     "l'état « activé » disparaît et la page est vide, sans plantage ; l'enregistrement en PDF "
     "fonctionne."),
    ("com.hihonor.remotepassword", KEEP, MID, "Mot de passe à distance."),
    ("com.hihonor.screenrecorder", OPTIONAL, H, "Enregistreur d'écran."),
    ("com.hihonor.search", KEEP, MID, "Recherche système HONOR."),
    ("com.hihonor.searchservice", KEEP, MID, "Service de recherche HONOR."),
    ("com.hihonor.smartshot", KEEP, H, "Captures d'écran."),
    ("com.hihonor.systemappsupdater", KEEP, MID, "Mises à jour des applications système."),
    ("com.hihonor.systemmanager", KEEP, MID, "Gestionnaire système HONOR ; fonctions de maintenance et de gestion de l'appareil."),
    ("com.hihonor.systemserver", KEEP, MID, "Services système internes à MagicOS HONOR ; rôle précis non isolé."),
    ("com.hihonor.videoeditor", OPTIONAL, MID, "Éditeur vidéo (déjà désactivé)."),
    # --- Tiers ----------------------------------------------------------------
    ("com.microsoftsdk.crossdeviceservicebroker", LOW, MID, "Liaison Microsoft « Link to Windows »."),
    ("com.swiftkey.swiftkeyconfigurator", MODERATE, H, "Configuration du clavier SwiftKey."),
    ("com.touchtype.swiftkey", MODERATE, H, "Clavier SwiftKey : ne pas désactiver s'il est votre clavier."),
]

CLASSIFICATION = {
    package: {"tier": tier, "confidence": confidence, "role": role}
    for package, tier, confidence, role in _ROWS
}
if len(CLASSIFICATION) != len(_ROWS):
    raise RuntimeError("Paquet en double dans le classement.")

# Paquets dont la désactivation a été TESTÉE sur le téléphone réel (désactivation,
# vérification de la fonction concernée, restauration) : {paquet: date de la désactivation
# testée, AAAA-MM-JJ}. Ne rien ajouter sans test.
VERIFIED_ON_DEVICE = {
    "com.android.egg": "2026-12-19",
    "com.android.htmlviewer": "2026-12-20",
    "com.google.android.printservice.recommendation": "2026-12-21",
    "com.hihonor.mmitest": "2026-12-21",
    "com.hihonor.pcassistant": "2026-12-23",
    "com.hihonor.printservice": "2026-12-23",
    "com.google.android.feedback": "2026-12-23",
    "com.hihonor.linktowindowsservice": "2026-12-23",
    "com.microsoftsdk.crossdeviceservicebroker": "2026-12-23",
    "com.hihonor.browserhomepage": "2026-12-25",
    "com.hihonor.mediamaterial": "2026-12-26",
    "com.hihonor.game.kitserver": "2026-12-25",
    "com.hihonor.android.projectmenu": "2026-12-26",
    "com.hihonor.magazine": "2026-12-26",
    "com.hihonor.android.mirrorshare": "2026-12-26",
    "com.hihonor.android.instantshare": "2026-12-27",
    "com.hihonor.nearby": "2026-12-27",
    "com.hihonor.airlink": "2026-12-29",
    "com.hihonor.iconnect": "2026-12-29",
    "com.hihonor.koBackup": "2026-12-31",
    "com.hihonor.autoinstallapkfrommcc": "2027-01-01",
    "com.hihonor.hndockbar": "2027-01-01",
}

# Paquets qui travaillent ensemble : à désactiver (et à restaurer) en bloc.
GROUPS = {
    "link_to_windows": (
        "com.hihonor.linktowindowsservice",
        "com.hihonor.pcassistant",
        "com.microsoftsdk.crossdeviceservicebroker",
    ),
}
GROUP_OF = {package: name for name, members in GROUPS.items() for package in members}

# Que vérifier APRÈS avoir désactivé un package (après un redémarrage). Ces consignes
# viennent du rôle déduit du nom, pas d'un essai : un résultat inattendu justifie de
# restaurer le package, puis de le signaler (formulaire « Valider un package »).
DEFAULT_CHECK = (
    "Redémarrez, puis vérifiez les appels, les SMS, le Wi-Fi, le Bluetooth, "
    "les notifications et l'appareil photo."
)
VERIFICATIONS = {
    "com.hihonor.autoinstallapkfrommcc": "Après redémarrage, aucune application d'opérateur ne doit s'installer toute seule.",
    "com.hihonor.browserhomepage": "Ouvrez le navigateur HONOR puis un autre navigateur : les pages web s'ouvrent ; un lien touché dans une application s'ouvre encore.",
    "com.hihonor.mediamaterial": "Galerie : ouvrez l'éditeur vidéo (moins de modèles possible, mais sans plantage) ; lisez une vidéo et prenez une photo.",
    "com.swiftkey.swiftkeyconfigurator": "Écrivez un message dans une application : le clavier s'affiche et fonctionne.",
    "com.hihonor.magazine": "Allumez l'écran puis déverrouillez-le (code ou empreinte) : l'écran de verrouillage affiche l'heure et les notifications.",
    "com.hihonor.hndockbar": "Faites glisser depuis le bord de l'écran : la barre latérale ne s'ouvre plus ; la navigation du téléphone reste normale.",
    "com.hihonor.android.FloatTasks": "Si vous utilisiez la bulle de navigation (NaviDot), elle disparaît : vérifiez que votre navigation système (gestes ou boutons) fonctionne, puis ouvrez l'aperçu des applications récentes.",
    "com.hihonor.game.kitserver": "Lancez un jeu installé (ou, sans jeu, le Play Store) : démarrage normal, sans message d'erreur.",
    "com.hihonor.android.mirrorshare": "Ouvrez les réglages d'affichage : la duplication d'écran peut disparaître ; l'écran, le Wi-Fi et le Bluetooth fonctionnent.",
    "com.hihonor.android.projectmenu": "Ouvrez « Plus de paramètres » : le bouton « Projection sans fil » ne répond plus (effet constaté, sans plantage) ; l'écran, le Wi-Fi et le Bluetooth fonctionnent.",
    "com.hihonor.airlink": "Rien de visible attendu : vérifiez le partage Bluetooth et le Wi-Fi.",
    "com.hihonor.iconnect": "Rien de visible attendu : branchez le téléphone à un PC en USB, le transfert de fichiers doit fonctionner.",
    "com.hihonor.android.instantshare": "Partagez une photo avec le menu Partager : Bluetooth et vos applications de messagerie sont proposés.",
    "com.hihonor.nearby": "Partagez une photo avec le menu Partager : Bluetooth et vos applications de messagerie sont proposés.",
    "com.android.apps.tag": "Si vous utilisez le NFC : approchez une étiquette, et testez un paiement sans contact.",
    "com.hihonor.HnMultiScreenShot": "Faites une capture d'écran normale, puis une capture défilante.",
    "com.hihonor.audioaccessorymanager": "Connectez des écouteurs Bluetooth : musique, volume et appels doivent fonctionner.",
    "com.google.android.gms.location.history": "Ouvrez Google Maps : la position actuelle s'affiche correctement.",
    "com.hihonor.koBackup": "Ouvrez les réglages de sauvegarde : l'écran s'affiche. Vous ne pourrez plus créer ni restaurer de sauvegarde HONOR : copiez vos données importantes avant (Google ou PC).",
    "com.hihonor.hnpanpayservice": "Dans les réglages NFC, l'application de paiement par défaut reste sélectionnée ; au premier paiement sans contact, gardez une carte physique au cas où.",
    "com.hihonor.brain": "Testez la recherche du téléphone et les suggestions d'applications.",
    "com.hihonor.aipluginengine": "Testez les fonctions d'intelligence artificielle de la galerie et de l'appareil photo.",
    "com.google.android.adservices.api": "Rien de visible attendu : vérifiez que le Play Store et Chrome fonctionnent. Si Android refuse la désactivation (module système), le programme affiche l'erreur et rien n'est modifié.",
    "com.google.mainline.adservices": "Rien de visible attendu : vérifiez que le Play Store et Chrome fonctionnent.",
    "com.google.android.ondevicepersonalization.services": "Rien de visible attendu : vérifiez le Play Store.",
    "com.google.android.federatedcompute": "Rien de visible attendu : vérifiez le Play Store.",
    "com.google.android.as.oss": "Testez les réponses suggérées dans les notifications.",
    "com.google.android.as": "Copiez un texte et vérifiez les suggestions ; testez les réponses suggérées dans les notifications.",
    "com.google.mainline.telemetry": "Déconseillé pour l'instant : aucun essai prévu.",
    "com.hihonor.android.chr": "Déconseillé pour l'instant. Si testé : appels entrants et sortants, SMS, historique des appels.",
    "com.hihonor.numberidentity": "Appelez-vous depuis un autre téléphone : l'écran d'appel entrant s'affiche ; testez aussi un appel sortant.",
    "com.google.android.tts": "À ne pas désactiver si vous utilisez la navigation vocale de Maps ou TalkBack.",
    "com.touchtype.swiftkey": "Vérifiez d'abord que ce n'est pas votre clavier par défaut ; écrivez ensuite un message.",
    "com.google.android.googlequicksearchbox": "Google Lens, « OK Google », le fil Discover et le widget de recherche ne fonctionneront plus : ne la désactivez pas si vous utilisez Google Lens. Pour seulement masquer Discover : application Google, Paramètres, Général. Vérifiez aussi la dictée vocale du clavier.",
    "com.hihonor.deskclock": "À ne pas désactiver : il sert aux alarmes (risque de réveil manqué).",
}


def check_for(package: str) -> str:
    """Consigne de vérification après désactivation ; vide pour un package protégé."""
    info = CLASSIFICATION.get(package)
    if info is not None and info["tier"] == KEEP:
        return ""
    return VERIFICATIONS.get(package, DEFAULT_CHECK)

for _package in set(VERIFIED_ON_DEVICE) | set(GROUP_OF) | set(VERIFICATIONS):
    if _package not in CLASSIFICATION:
        raise RuntimeError(f"{_package} : absent du classement.")
if any(CLASSIFICATION[p]["tier"] == KEEP for p in VERIFIED_ON_DEVICE):
    raise RuntimeError("Un paquet « À conserver » ne peut pas être marqué validé.")

# Raisons injectées dans protection.py : ces paquets deviennent non autorisables.
KEEP_REASONS = {
    package: f"À conserver : {info['role']}"
    for package, info in CLASSIFICATION.items()
    if info["tier"] == KEEP
}


def proposed_allowlist(already_disabled: set[str] | None = None) -> dict:
    """Liste d'autorisation prudente : uniquement le niveau « faible », désactivation seule."""
    already_disabled = already_disabled or set()
    packages = {}
    for package, info in sorted(CLASSIFICATION.items()):
        if info["tier"] != LOW or package in already_disabled:
            continue
        if "déjà désactivé" in info["role"]:
            continue
        entry = {
            "actions": ["disable"],
            "note": info["role"],
            "confidence": info["confidence"],
            "verified_on_device": package in VERIFIED_ON_DEVICE,
            "check": check_for(package),
        }
        if package in VERIFIED_ON_DEVICE:
            entry["verified_date"] = VERIFIED_ON_DEVICE[package]
        if package in GROUP_OF:
            entry["group"] = GROUP_OF[package]
        packages[package] = entry
    return {"schema_version": 1, "packages": packages}


def export(csv_path: Path | str, allowlist_path: Path | str) -> None:
    order = {KEEP: 3, MODERATE: 2, OPTIONAL: 1, LOW: 0}
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["niveau", "libelle_niveau", "confiance", "package", "role",
                         "groupe", "valide_appareil", "date_validation", "verification"])
        for package, info in sorted(
            CLASSIFICATION.items(), key=lambda kv: (order[kv[1]["tier"]], kv[0])
        ):
            writer.writerow([info["tier"], TIER_LABELS[info["tier"]],
                             info["confidence"], package, info["role"],
                             GROUP_OF.get(package, ""),
                             "oui" if package in VERIFIED_ON_DEVICE else "non",
                             VERIFIED_ON_DEVICE.get(package, ""), check_for(package)])
    Path(allowlist_path).write_text(
        json.dumps(proposed_allowlist(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    export("docs/classification_magic4lite.csv", "docs/allowlist.proposition.json")
