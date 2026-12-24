"""Faux ADB multi-packages : simule les commandes `pm` / `cmd package` utilisées."""
from honor_debloat.adb import AdbError


class MultiFakeAdb:
    MUTATING = ("disable-user", "enable", "uninstall", "install-existing")

    def __init__(self, packages):
        # packages: {nom: {"installed": bool, "disabled": bool}}
        # system=False simule une application installée par l'utilisateur
        self.pkgs = {n: {**dict(installed=True, disabled=False, system=True), **p}
                     for n, p in packages.items()}
        self.empty_list = False  # simule une réponse vide de « pm list packages »
        self.calls = []
        self.fail_disable = set()  # disable-user sans effet (échec de vérification)

    def mutations(self):
        return [c for c in self.calls if (c[:1] == ("pm",) and c[1] in self.MUTATING)
                or c[:3] == ("cmd", "package", "install-existing")]

    def shell(self, serial, *args):
        self.calls.append(args)
        if args == ("pm", "help"):
            return "clear [--user USER_ID] PACKAGE"  # pas de --cache-only
        if args[:3] == ("pm", "list", "packages"):
            if self.empty_list:
                return ""
            names = [n for n, p in sorted(self.pkgs.items()) if p["installed"]]
            if "-d" in args:
                names = [n for n in names if self.pkgs[n]["disabled"]]
            if "-s" in args:
                names = [n for n in names if self.pkgs[n]["system"]]
            return "\n".join(f"package:{n}" for n in names)
        if args[:2] == ("pm", "disable-user"):
            if args[-1] not in self.fail_disable:
                self.pkgs[args[-1]]["disabled"] = True
            return "Package new state: disabled-user"
        if args[:2] == ("pm", "enable"):
            self.pkgs[args[-1]]["disabled"] = False
            return "Package new state: enabled"
        if args[:2] == ("pm", "uninstall"):
            self.pkgs[args[-1]]["installed"] = False
            return "Success"
        if args[:3] == ("cmd", "package", "install-existing"):
            self.pkgs[args[-1]]["installed"] = True
            return "Package installed for user"
        raise AssertionError(f"Commande ADB inattendue : {args}")


def make_device(status="compatible_exact", model="ANY-LX1", build="TEST.1"):
    return {
        "manufacturer": "HONOR", "model": model, "device": "d", "product": "p",
        "android_version": "13", "build": build,
        "compatibility": {"status": status, "message": "test"},
    }


def make_inventory(entries, user_id=0):
    """entries: [(package, kind, enabled)]"""
    return {
        "android_user_id": user_id,
        "packages": [
            {"package": p, "display_name": p, "kind": k, "enabled": e, "description": ""}
            for p, k, e in entries
        ],
    }
