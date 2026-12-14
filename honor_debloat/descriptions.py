"""Conservative, manually reviewed package descriptions.

Unknown packages deliberately remain unidentified. Descriptions are informational
only and never imply that a package is safe to disable or uninstall.
"""

PACKAGE_DESCRIPTIONS = {
    "android": "Composant central du système Android.",
    "com.android.bluetooth": "Service système Bluetooth : gestion des connexions et fonctions Bluetooth.",
    "com.android.bluetoothmidiservice": "Service Bluetooth MIDI pour les périphériques et applications musicales compatibles.",
    "com.android.emergency": "Fonctions d'urgence Android.",
    "com.android.externalstorage": "Fournisseur d'accès au stockage partagé et aux fichiers.",
    "com.android.incallui": "Interface système affichée pendant les appels téléphoniques.",
    "com.android.location.fused": "Fournisseur de localisation fusionnée utilisant plusieurs sources de position.",
    "com.android.mms.service": "Service de prise en charge de la messagerie SMS/MMS.",
    "com.android.nfc": "Service système NFC.",
    "com.android.phone": "Services de téléphonie Android.",
    "com.android.providers.calendar": "Fournisseur de données du calendrier Android.",
    "com.android.providers.contacts": "Fournisseur de données des contacts Android.",
    "com.android.providers.downloads": "Gestionnaire système des téléchargements.",
    "com.android.providers.telephony": "Fournisseur de données de téléphonie et de messagerie.",
    "com.android.settings": "Application Paramètres d'Android.",
    "com.android.systemui": "Interface système Android : barre d'état, navigation et éléments système.",
    "com.android.vending": "Google Play Store : installation et mise à jour des applications.",
    "com.google.android.apps.maps": "Google Maps : cartes, navigation et recherche de lieux.",
    "com.google.android.apps.messaging": "Google Messages : SMS et MMS.",
    "com.google.android.apps.photos": "Google Photos : galerie, sauvegarde et gestion des photos.",
    "com.google.android.apps.walletnfcrel": "Google Wallet : portefeuille numérique et paiements compatibles.",
    "com.google.android.gm": "Gmail : application de messagerie électronique.",
    "com.google.android.gms": "Services Google Play : services partagés utilisés par de nombreuses applications.",
    "com.google.android.googlequicksearchbox": "Application Google : recherche et fonctions associées.",
    "com.google.android.tts": "Moteur de synthèse vocale Google.",
    "com.google.android.webview": "Composant Android System WebView utilisé pour afficher du contenu web dans des applications.",
    "com.google.android.youtube": "Application YouTube : lecture et consultation de vidéos.",
    "com.hihonor.screenrecorder": "Enregistreur d'écran HONOR.",
    "com.hihonor.smartshot": "Fonctions de capture d'écran intelligente HONOR.",
}

UNKNOWN_DESCRIPTION = "À identifier : rôle non encore documenté pour cette version du firmware."


def describe_package(package: str) -> tuple[str, str]:
    description = PACKAGE_DESCRIPTIONS.get(package)
    if description:
        return description, "catalogue"
    return UNKNOWN_DESCRIPTION, "unknown"
