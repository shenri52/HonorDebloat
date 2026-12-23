"""Fail-closed protection policy for packages observed on the target inventory.

This is a precautionary classification, not a claim that the target firmware has
been fully validated. Unknown packages are blocked just like protected packages.
No package is currently declared safe to disable.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .classification import KEEP_REASONS


class ProtectionLevel(str, Enum):
    STRICT = "strict"
    PREVENTIVE = "preventive"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ProtectionRule:
    package: str
    level: ProtectionLevel
    reason: str


_STRICT_REASONS = {
    # Android framework, user interface, settings and package/permission control.
    "android": "Framework Android central.",
    "com.android.systemui": "Interface système Android.",
    "com.android.settings": "Paramètres système.",
    "com.google.android.permissioncontroller": "Gestionnaire des permissions Android.",
    "com.google.android.packageinstaller": "Installation et gestion des applications.",
    "com.google.android.packageinstaller.overlay": "Overlay associé à l'installation système.",
    "com.android.providers.settings": "Fournisseur des paramètres système.",
    "com.android.externalstorage": "Accès au stockage externe.",
    "com.android.shell": "Environnement shell système utilisé notamment par ADB.",
    # Telephony, SIM, emergency and carrier configuration.
    "com.android.phone": "Services de téléphonie Android.",
    "com.android.server.telecom": "Infrastructure des appels Android.",
    "com.android.incallui": "Interface des appels en cours.",
    "com.android.providers.telephony": "Fournisseur de données de téléphonie.",
    "com.android.carrierconfig": "Configuration opérateur.",
    "com.android.simappdialog": "Dialogue des applications SIM.",
    "com.android.stk": "SIM Toolkit.",
    "com.android.ons": "Service de sélection réseau/opérateur.",
    "com.android.emergency": "Fonctions d'urgence Android.",
    "com.android.mms.service": "Service de messagerie opérateur.",
    # Network, Wi-Fi, Bluetooth, NFC and location.
    "com.android.bluetooth": "Pile Bluetooth Android.",
    "com.android.bluetoothmidiservice": "Service MIDI Bluetooth.",
    "com.android.nfc": "Pile NFC Android.",
    "com.android.location.fused": "Fournisseur de localisation fusionnée.",
    "com.android.networkstack.overlay": "Overlay de la pile réseau Android.",
    "com.android.networkstack.tethering.overlay": "Overlay du partage de connexion.",
    "com.android.wifi.dialog": "Dialogue système Wi-Fi.",
    "com.android.wifi.resources": "Ressources système Wi-Fi.",
    "com.android.wifi.resources.overlay": "Overlay des ressources Wi-Fi.",
    "com.android.vpndialogs": "Dialogues système VPN.",
    "com.android.hotspot2.osulogin": "Connexion/inscription Hotspot 2.0.",
    # Credentials, certificates, secure element and provisioning.
    "com.android.keychain": "Gestion des clés et certificats.",
    "com.android.certinstaller": "Installation des certificats.",
    "com.android.se": "Service lié au Secure Element.",
    "com.android.remoteprovisioner": "Provisionnement distant de composants de sécurité.",
    # Google system infrastructure used by Android services.
    "com.google.android.gms": "Services Google Play et API système associées.",
    "com.google.android.gsf": "Google Services Framework.",
    "com.google.android.networkstack": "Pile réseau Google/Android.",
    "com.google.android.networkstack.tethering": "Partage de connexion réseau.",
    "com.google.android.connectivity.resources": "Ressources de connectivité système.",
    "com.google.android.captiveportallogin": "Authentification des portails captifs Wi-Fi.",
    "com.google.android.webview": "Moteur WebView utilisé par les applications.",
    "com.google.android.setupwizard": "Assistant de configuration initiale.",
    # Qualcomm / IMS telephony and radio infrastructure.
    "com.qualcomm.qcrilmsgtunnel": "Tunnel de communication RIL Qualcomm.",
    "com.qualcomm.qti.telephonyservice": "Service de téléphonie Qualcomm.",
    "org.codeaurora.ims": "Service IMS (voix et services opérateur).",
    "vendor.qti.iwlan": "Composant IWLAN Qualcomm.",
    "vendor.qti.hardware.cacert.server": "Service matériel Qualcomm lié aux certificats.",
}

_PREVENTIVE_REASONS = {
    "androidhnext": "Composant système HONOR/Android dont le rôle exact n'est pas isolé.",
    "com.hihonor.android.launcher": "Lanceur et écran d'accueil HONOR.",
    "com.hihonor.camera": "Application et fonctions appareil photo.",
    "com.hihonor.dsdscardmanager": "Gestion double SIM.",
    "com.hihonor.ddmp": "Composant HONOR associé à des services système et téléphoniques.",
    "com.hihonor.phoneservice": "Services HONOR liés au téléphone.",
    "com.hihonor.omacp": "Provisionnement opérateur et paramètres réseau.",
    "com.hihonor.wifieapsimplmn": "Composant lié à l'authentification Wi-Fi EAP.",
    "com.hihonor.keychain": "Identifiants et authentification.",
    "com.hihonor.securityserver": "Infrastructure de sécurité HONOR.",
    "com.hihonor.securitypluginbase": "Infrastructure de plugins de sécurité.",
    "com.hihonor.deviceauth": "Authentification d'appareils.",
    "com.hihonor.trustcircle": "Relations de confiance entre appareils.",
    "com.hihonor.fido.uafclient": "Client d'authentification FIDO UAF.",
    "com.hihonor.hnasm": "Composant associé à FIDO UAF ASM.",
    "com.hihonor.coauthservice": "Authentification coopérative.",
    "com.hihonor.powergenie": "Gestion de l'énergie et des applications.",
    "com.hihonor.systemserver": "Composant système HONOR, rôle précis non isolé.",
    "com.hihonor.systemmanager": "Gestionnaire système HONOR.",
    "com.hihonor.permissioncontroller.overlay": "Overlay HONOR du contrôleur de permissions.",
    "com.hihonor.bluetooth": "Composant HONOR associé à des fonctions Bluetooth.",
    "com.hihonor.iaware": "Service HONOR iAware, dépendances exactes non établies.",
    "com.hihonor.hiview": "Infrastructure de diagnostic/journalisation HONOR.",
    "com.hihonor.hiviewtunnel": "Acheminement de données HiView.",
    "com.hihonor.devicegroupmanage": "Gestion des groupes d'appareils et coopération.",
    "com.hihonor.synergy": "Services de coopération entre appareils.",
    "com.hihonor.android.hnaps": "Composant HONOR associé à la résolution et à l'affichage.",
    "com.hihonor.android.wfdft": "Composant associé à Wi-Fi Direct.",
    "com.hihonor.android.internal.app": "Composant interne HONOR lié à des fonctions système.",
    "com.hihonor.android.pushagent": "Agent de notifications/push HONOR.",
    "com.hihonor.assetsyncservice": "Service de synchronisation HONOR.",
    "com.qti.dpmserviceapp": "Service Qualcomm de gestion des données/politiques.",
    "com.qti.qcc": "Composant Qualcomm dont le rôle exact dépend de la plateforme.",
    "com.qualcomm.qti.cne": "Moteur de connectivité Qualcomm.",
    "com.qualcomm.location": "Service de localisation Qualcomm.",
}


def _build_rules() -> dict[str, ProtectionRule]:
    rules: dict[str, ProtectionRule] = {}
    for package, reason in _STRICT_REASONS.items():
        rules[package] = ProtectionRule(package, ProtectionLevel.STRICT, reason)
    for package, reason in _PREVENTIVE_REASONS.items():
        if package in rules:
            raise RuntimeError(f"Package présent dans deux niveaux de protection : {package}")
        rules[package] = ProtectionRule(package, ProtectionLevel.PREVENTIVE, reason)
    # Paquets classés « à conserver » après analyse de l'inventaire du Magic4 Lite.
    for package, reason in KEEP_REASONS.items():
        if package in rules:
            raise RuntimeError(f"Package présent dans deux niveaux de protection : {package}")
        rules[package] = ProtectionRule(package, ProtectionLevel.PREVENTIVE, reason)
    return rules


PROTECTION_RULES = _build_rules()


def get_protection(package: str) -> ProtectionRule:
    """Return the rule for a package; unknown packages fail closed."""
    rule = PROTECTION_RULES.get(package)
    if rule is not None:
        return rule
    return ProtectionRule(
        package=package,
        level=ProtectionLevel.UNKNOWN,
        reason="Package non évalué : aucune désactivation ne peut être autorisée.",
    )


def is_protected(package: str) -> bool:
    """True si le package a une règle de protection stricte ou préventive."""
    return get_protection(package).level in {ProtectionLevel.STRICT, ProtectionLevel.PREVENTIVE}


def is_action_blocked(package: str, action: str | None = None, allowlist=None) -> bool:
    """Return whether an action must be blocked for this package.

    Fail closed: without an allowlist, every level blocks every action.
    STRICT and PREVENTIVE packages are blocked even if an allowlist names them.
    An UNKNOWN package is unblocked only when the user's allowlist explicitly
    contains this exact action for it. There is no built-in allowlist.
    """
    level = get_protection(package).level
    if level in {ProtectionLevel.STRICT, ProtectionLevel.PREVENTIVE}:
        return True
    if allowlist is not None and action is not None:
        allowed = allowlist.get(package)
        if allowed and action in allowed:
            return False
    return True
