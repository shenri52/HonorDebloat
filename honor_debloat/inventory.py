"""Read-only package inventory using Android package-manager listing commands."""
from .adb import AdbClient, AdbError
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

def collect_inventory(adb: AdbClient, serial: str, device: dict) -> dict:
    # Resolve the foreground Android user instead of assuming user 0.
    user_id = adb.shell(serial, "am", "get-current-user").strip()
    if not user_id.isdigit():
        raise AdbError("Impossible de déterminer l'utilisateur Android courant.")
    user_args = ["--user", user_id]
    all_packages = parse_package_list(adb.shell(serial, "pm", "list", "packages", *user_args))
    user_packages = parse_package_list(adb.shell(serial, "pm", "list", "packages", "-3", *user_args))
    system_packages = parse_package_list(adb.shell(serial, "pm", "list", "packages", "-s", *user_args))
    disabled_packages = parse_package_list(adb.shell(serial, "pm", "list", "packages", "-d", *user_args))
    packages = []
    for name in sorted(all_packages):
        kind = "user" if name in user_packages else "system" if name in system_packages else "unknown"
        disabled = name in disabled_packages
        description, description_source = describe_package(name)
        packages.append({"package": name,
                         "app_label": None,
                         "app_label_source": "not_collected",
                         "display_name": name,
                         "display_name_source": "package_id_fallback",
                         "entry_type": "package",
                         "description": description,
                         "description_source": description_source,
                         "kind": kind, "enabled": not disabled,
                         "state": "disabled" if disabled else "enabled_or_default",
                         "risk": "unassessed", "selected": False})
    return {"schema_version": 1, "tool": "HonorDebloat", "tool_version": "0.1.0",
            "mode": "read_only_inventory", "android_user_id": int(user_id),
            "device": device, "package_count": len(packages), "packages": packages,
            "safety": {"modifications_performed": False, "serial_exported": False,
                       "automatic_selection": False, "risk_assessment": "not_implemented"}}
