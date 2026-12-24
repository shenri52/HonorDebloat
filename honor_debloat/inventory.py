"""Read-only package inventory using Android package-manager listing commands."""
from .adb import AdbClient, AdbError
from .classification import CLASSIFICATION
from .descriptions import describe_package


def parse_package_list(output: str) -> set[str]:
    packages = set()
    for line in output.splitlines():
        line = line.strip()
        if line.startswith("package:"):
            package = line[len("package:"):].strip()
            if "=" in package:
                package = package.rsplit("=", 1)[-1]
            if package and " " not in package:
                packages.add(package)
    return packages


def classify_package(name: str, user_packages: set[str],
                     system_packages: set[str]) -> dict:
    is_user = name in user_packages
    is_system = name in system_packages

    if is_system and not is_user:
        kind = "system"
        preinstalled = True
        origin = "preinstalled_system"
    elif is_user and not is_system:
        kind = "user"
        preinstalled = False
        origin = "user_installed"
    else:
        kind = "unknown"
        preinstalled = None
        origin = "unknown"

    brand_family = (
        "honor_namespace_candidate"
        if name.startswith("com.hihonor.")
        else "unknown"
    )

    if kind == "user":
        debloat_scope = "excluded_user_installed"
    elif kind == "system" and brand_family == "honor_namespace_candidate":
        debloat_scope = "honor_preinstalled_review"
    elif kind == "system":
        debloat_scope = "other_preinstalled_review"
    else:
        debloat_scope = "unknown_review"

    return {
        "kind": kind,
        "preinstalled": preinstalled,
        "origin": origin,
        "brand_family": brand_family,
        "debloat_scope": debloat_scope,
    }


_RISK_NAMES = {"L": "low", "M": "moderate", "K": "keep"}


def risk_of(package: str) -> str:
    """Niveau de risque issu du classement fourni (docs/classification_magic4lite.csv).

    « unassessed » = package absent du classement. Ce n'est qu'une analyse documentaire.
    """
    info = CLASSIFICATION.get(package)
    return _RISK_NAMES.get(info["tier"], "unassessed") if info else "unassessed"


def collect_inventory(adb: AdbClient, serial: str, device: dict) -> dict:
    user_id = adb.shell(serial, "am", "get-current-user").strip()
    if not user_id.isdigit():
        raise AdbError("Impossible de déterminer l'utilisateur Android courant.")

    user_args = ["--user", user_id]

    all_packages = parse_package_list(
        adb.shell(serial, "pm", "list", "packages", *user_args)
    )
    user_packages = parse_package_list(
        adb.shell(serial, "pm", "list", "packages", "-3", *user_args)
    )
    system_packages = parse_package_list(
        adb.shell(serial, "pm", "list", "packages", "-s", *user_args)
    )
    disabled_packages = parse_package_list(
        adb.shell(serial, "pm", "list", "packages", "-d", *user_args)
    )

    packages = []
    for name in sorted(all_packages):
        classification = classify_package(name, user_packages, system_packages)
        disabled = name in disabled_packages
        description, description_source = describe_package(name)

        packages.append({
            "package": name,
            "app_label": None,
            "app_label_source": "not_collected",
            "display_name": name,
            "display_name_source": "package_id_fallback",
            "entry_type": "package",
            "description": description,
            "description_source": description_source,
            **classification,
            "enabled": not disabled,
            "state": "disabled" if disabled else "enabled_or_default",
            "risk": risk_of(name),
            "selected": False,
        })

    return {
        "schema_version": 1,
        "tool": "HonorDebloat",
        "tool_version": "0.1.0",
        "mode": "read_only_inventory",
        "android_user_id": int(user_id),
        "device": device,
        "package_count": len(packages),
        "packages": packages,
        "safety": {
            "modifications_performed": False,
            "serial_exported": False,
            "automatic_selection": False,
            "risk_assessment": "classification_file",
        },
    }
