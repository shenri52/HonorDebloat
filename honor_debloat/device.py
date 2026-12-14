"""Read-only device identification and conservative compatibility assessment."""
from .adb import AdbClient

TARGET_MODEL = "ANY-LX1"
TARGET_ANDROID = "13"
TARGET_BUILD = "7.1.0.250(C431E65R2P3)"
PROPERTIES = {
    "manufacturer": "ro.product.manufacturer",
    "model": "ro.product.model",
    "device": "ro.product.device",
    "product": "ro.product.name",
    "vendor_model": "ro.product.vendor.model",
    "android_version": "ro.build.version.release",
    "build": "ro.build.display.id",
}


def _build_matches(actual: str, expected: str) -> bool:
    """Accept an exact build token, even when the vendor prefixes a device code."""
    actual = actual.strip()
    expected = expected.strip()
    return actual == expected or actual.endswith(" " + expected)


def inspect_device(adb: AdbClient, serial: str) -> dict:
    values = {key: adb.getprop(serial, prop) for key, prop in PROPERTIES.items()}
    model_values = [values.get(k, "") for k in ("model", "device", "product", "vendor_model")]
    model_match = any(
        TARGET_MODEL == value or TARGET_MODEL == value.split("/")[-1]
        for value in model_values if value
    )
    build_match = _build_matches(values.get("build", ""), TARGET_BUILD)
    android_match = values.get("android_version") == TARGET_ANDROID
    if model_match and build_match and android_match:
        status, message = "compatible_exact", "Modèle, Android et identifiant de build correspondent au profil cible."
    elif not any(values.values()):
        status, message = "unknown", "Les propriétés de l'appareil n'ont pas pu être lues."
    else:
        status, message = "unverified", "Configuration différente ou incomplète : inventaire autorisé, profil non validé."
    return {
        **values,
        "compatibility": {
            "status": status,
            "message": message,
            "target_model": TARGET_MODEL,
            "target_android": TARGET_ANDROID,
            "target_build": TARGET_BUILD,
        },
    }
