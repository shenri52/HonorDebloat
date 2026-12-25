import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from honor_debloat.actions import (
    enable_package, package_state, restore_package, restore_to_state,
)
from honor_debloat import cleaner as cleaner_module
from honor_debloat.adb import AdbError
from honor_debloat.cleaner import (
    SelectionError, eligible_rows, group_warnings, offered_actions, parse_selection,
    run_clean_mode, run_restore_mode, unverified_warning,
)
from honor_debloat.session import Session
from tests.fake_adb import MultiFakeAdb, make_device, make_inventory

ALLOW = {
    "com.example.a": frozenset({"disable", "uninstall"}),
    "com.example.b": frozenset({"disable"}),
    "com.example.user": frozenset({"disable", "uninstall"}),
}
ENTRIES = [
    ("com.example.a", "system", True),
    ("com.example.b", "system", True),
    ("com.example.user", "user", True),
    ("com.example.notlisted", "system", True),
    ("com.android.phone", "system", True),
]


def scripted(*answers):
    it = iter(answers)
    return lambda _="": next(it)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.adb = MultiFakeAdb({n: {} for n, _, _ in ENTRIES})
        self.inv = make_inventory(ENTRIES)
        self.out = []

    def clean(self, *answers, device=None, allowlist=ALLOW, **kw):
        return run_clean_mode(
            self.adb, "S", device or make_device(), self.inv, allowlist, self.tmp.name,
            input_fn=scripted(*answers), print_fn=self.out.append, **kw)

    def sessions(self):
        return sorted(Path(self.tmp.name).glob("*"))


class OfferedActionsTests(Base):
    def test_only_allowlisted_actions_and_never_protected(self):
        rows = {r["package"]: r["actions"] for r in eligible_rows(self.inv, ALLOW)}
        self.assertEqual(set(rows), {"com.example.a", "com.example.b", "com.example.user"})
        self.assertEqual(rows["com.example.a"], ["disable", "uninstall"])
        self.assertEqual(rows["com.example.b"], ["disable"])

    def test_user_installed_apps_cannot_be_uninstalled(self):
        self.assertEqual(rows_for(self.inv, "com.example.user"), ["disable"])

    def test_already_disabled_is_not_offered_disable(self):
        entry = {"package": "com.example.a", "kind": "system", "enabled": False}
        self.assertEqual(offered_actions(entry, ALLOW), ["uninstall"])

    def test_empty_allowlist_offers_nothing(self):
        self.assertEqual(eligible_rows(self.inv, {}), [])


def rows_for(inv, package):
    return {r["package"]: r["actions"] for r in eligible_rows(inv, ALLOW)}[package]


class ParseSelectionTests(Base):
    def setUp(self):
        super().setUp()
        self.rows = eligible_rows(self.inv, ALLOW)  # a, b, user

    def test_valid_selection_and_ranges(self):
        plan = parse_selection("1u 2d", self.rows)
        self.assertEqual([(r["package"], a) for r, a in plan],
                         [("com.example.a", "uninstall"), ("com.example.b", "disable")])
        self.assertEqual(len(parse_selection("1-3d", self.rows)), 3)

    def test_last_choice_wins(self):
        plan = parse_selection("1u 1d", self.rows)
        self.assertEqual([a for _, a in plan], ["disable"])

    def test_invalid(self):
        for bad in ("x", "4d", "0d", "3-1d", "1", "1x"):
            with self.subTest(bad=bad), self.assertRaises(SelectionError):
                parse_selection(bad, self.rows)

    def test_action_not_offered(self):
        with self.assertRaises(SelectionError):
            parse_selection("2u", self.rows)   # b : disable seulement
        with self.assertRaises(SelectionError):
            parse_selection("3u", self.rows)   # application utilisateur


class CleanModeTests(Base):
    def test_incompatible_device_is_refused_before_any_prompt(self):
        code = self.clean(device=make_device(status="unverified"))
        self.assertEqual(code, 2)
        self.assertEqual(self.adb.calls, [])

    def test_empty_allowlist_changes_nothing(self):
        self.assertEqual(self.clean(allowlist={}), 0)
        self.assertEqual(self.adb.mutations(), [])
        self.assertEqual(self.sessions(), [])

    def test_dry_run_changes_nothing(self):
        self.assertEqual(self.clean("1d", dry_run=True), 0)
        self.assertEqual(self.adb.mutations(), [])
        self.assertEqual(self.sessions(), [])

    def test_wrong_confirmation_changes_nothing(self):
        self.assertEqual(self.clean("1d", "confirmer 1 action"), 0)
        self.assertEqual(self.adb.mutations(), [])
        self.assertEqual(self.sessions(), [])

    def test_invalid_selection_changes_nothing(self):
        self.assertEqual(self.clean("9d"), 1)
        self.assertEqual(self.adb.mutations(), [])

    def test_successful_run_is_journaled_with_before_state(self):
        self.assertEqual(self.clean("1u 2d", "CONFIRMER 2 ACTIONS"), 0)
        self.assertFalse(self.adb.pkgs["com.example.a"]["installed"])
        self.assertTrue(self.adb.pkgs["com.example.b"]["disabled"])
        (session_dir,) = self.sessions()
        all_entries = Session.load(session_dir).entries()
        # Chaque action est annoncée (« pending ») avant d'être exécutée, puis conclue.
        self.assertEqual([e["status"] for e in all_entries],
                         ["pending", "done", "pending", "done"])
        entries = [e for e in all_entries if e["status"] == "done"]
        self.assertEqual([e["package"] for e in entries], ["com.example.a", "com.example.b"])
        self.assertTrue(all(e["ok"] for e in entries))
        self.assertEqual(entries[0]["before"], {"installed": True, "enabled": True})
        self.assertEqual(entries[0]["after"]["installed"], False)

    def test_run_stops_at_first_failure_and_logs_it(self):
        self.adb.fail_disable.add("com.example.b")
        code = self.clean("2d 3d", "CONFIRMER 2 ACTIONS")  # b échoue, user jamais touché
        self.assertEqual(code, 1)
        self.assertFalse(self.adb.pkgs["com.example.user"]["disabled"])
        (session_dir,) = self.sessions()
        all_entries = Session.load(session_dir).entries()
        self.assertEqual([e["status"] for e in all_entries], ["pending", "failed"])
        entries = [e for e in all_entries if e["status"] == "failed"]
        self.assertEqual(len(entries), 1)
        self.assertFalse(entries[0]["ok"])
        self.assertIn("error", entries[0])

    def test_failure_prints_exact_recovery_summary(self):
        self.adb.fail_disable.add("com.example.b")
        code = self.clean("1d 2d 3d", "CONFIRMER 3 ACTIONS")  # a ok, b échoue, user non exécuté
        self.assertEqual(code, 1)
        text = "\n".join(self.out)
        self.assertIn("ARRÊT à l'action 2/3 : com.example.b", text)
        self.assertIn("Appliquées avant l'erreur : com.example.a", text)
        self.assertIn("Non exécutées : com.example.user", text)
        (session_dir,) = self.sessions()
        self.assertIn(
            f'--restore-session "{session_dir}" --package com.example.b', text)

    def test_successful_run_prints_the_after_disable_checklist(self):
        self.assertEqual(self.clean("1d", "CONFIRMER 1 ACTION"), 0)
        text = "\n".join(self.out)
        self.assertIn("À vérifier après redémarrage", text)
        self.assertIn("com.example.a : Redémarrez, puis vérifiez les appels", text)

    def test_no_checklist_when_nothing_was_applied(self):
        self.adb.fail_disable.add("com.example.a")
        self.assertEqual(self.clean("1d", "CONFIRMER 1 ACTION"), 1)
        self.assertNotIn("À vérifier après redémarrage", "\n".join(self.out))

    def test_success_prints_no_stop_summary(self):
        self.assertEqual(self.clean("1d", "CONFIRMER 1 ACTION"), 0)
        self.assertNotIn("ARRÊT", "\n".join(self.out))

    def test_protected_packages_are_never_touched(self):
        self.clean("1u", "CONFIRMER 1 ACTION")
        touched = {c[-1] for c in self.adb.mutations()}
        self.assertNotIn("com.android.phone", touched)
        self.assertNotIn("com.example.notlisted", touched)


GROUP = ["com.hihonor.linktowindowsservice", "com.hihonor.pcassistant",
         "com.microsoftsdk.crossdeviceservicebroker"]


class FixedVerification:
    """Fige la liste des packages validés : ces tests ne doivent pas dépendre des données
    réelles, qui changent à chaque validation sur l'appareil."""

    def setUp(self):
        super().setUp()
        patcher = patch.object(
            cleaner_module, "VERIFIED_ON_DEVICE", {"com.android.egg": "2026-12-19"}
        )
        patcher.start()
        self.addCleanup(patcher.stop)


class WarningTests(FixedVerification, unittest.TestCase):
    def inventory(self, enabled=None):
        enabled = enabled or {}
        names = GROUP + ["com.android.egg", "com.example.inconnu"]
        return make_inventory([(n, "system", enabled.get(n, True)) for n in names])

    def test_validated_package_has_no_unverified_warning(self):
        self.assertIsNone(unverified_warning("com.android.egg"))

    def test_classified_but_unverified_package_mentions_confidence(self):
        text = unverified_warning("com.hihonor.pcassistant")
        self.assertIn("non validé sur appareil", text)
        self.assertIn("moyenne", text)

    def test_unclassified_package_is_flagged(self):
        self.assertIn("absent du classement", unverified_warning("com.example.inconnu"))

    def test_partial_group_warns_and_names_the_remaining_members(self):
        (text,) = group_warnings({GROUP[0]}, self.inventory())
        self.assertIn(GROUP[0], text)
        self.assertIn(GROUP[1], text)
        self.assertIn(GROUP[2], text)

    def test_complete_group_or_untouched_group_is_silent(self):
        self.assertEqual(group_warnings(set(GROUP), self.inventory()), [])
        self.assertEqual(group_warnings({"com.android.egg"}, self.inventory()), [])

    def test_members_already_disabled_do_not_count_as_remaining(self):
        inv = self.inventory({GROUP[1]: False, GROUP[2]: False})
        self.assertEqual(group_warnings({GROUP[0]}, inv), [])


class PreviewWarningTests(FixedVerification, Base):
    def setUp(self):
        super().setUp()
        entries = [(n, "system", True) for n in GROUP + ["com.android.egg"]]
        self.adb = MultiFakeAdb({n: {} for n, _, _ in entries})
        self.inv = make_inventory(entries)
        self.allow = {n: frozenset({"disable"}) for n, _, _ in entries}

    def run_clean(self, *answers, **kw):
        return self.clean(*answers, allowlist=self.allow, **kw)

    def rows(self):
        return [r["package"] for r in eligible_rows(self.inv, self.allow)]

    def test_dry_run_shows_warnings_and_changes_nothing(self):
        index = self.rows().index(GROUP[0]) + 1
        self.assertEqual(self.run_clean(f"{index}d", dry_run=True), 0)
        text = "\n".join(self.out)
        self.assertIn("Avertissements", text)
        self.assertIn("non validé sur appareil", text)
        self.assertIn("Groupe « link_to_windows »", text)
        self.assertEqual(self.adb.mutations(), [])

    def test_warnings_never_block_the_action(self):
        index = self.rows().index(GROUP[0]) + 1
        self.assertEqual(self.run_clean(f"{index}d", "CONFIRMER 1 ACTION"), 0)
        self.assertTrue(self.adb.pkgs[GROUP[0]]["disabled"])

    def test_uninstall_preview_always_warns_about_data_loss(self):
        self.allow[GROUP[0]] = frozenset({"disable", "uninstall"})
        index = self.rows().index(GROUP[0]) + 1
        self.assertEqual(self.run_clean(f"{index}u", dry_run=True), 0)
        text = "\n".join(self.out)
        self.assertIn("jamais été validée sur un téléphone réel", text)
        self.assertIn("données de l'application seront perdues", text)

    def test_validated_package_alone_shows_no_warning(self):
        index = self.rows().index("com.android.egg") + 1
        self.assertEqual(self.run_clean(f"{index}d", dry_run=True), 0)
        self.assertNotIn("Avertissements", "\n".join(self.out))

    def test_whole_group_shows_no_group_warning(self):
        numbers = " ".join(f"{self.rows().index(n) + 1}d" for n in GROUP)
        self.assertEqual(self.run_clean(numbers, dry_run=True), 0)
        self.assertNotIn("Groupe", "\n".join(self.out))


class RestoreTests(Base):
    def do_clean(self, *answers):
        self.assertEqual(self.clean(*answers), 0)
        return self.sessions()[0]

    def restore(self, session_dir, *answers, device=None, inventory=None, **kw):
        return run_restore_mode(
            self.adb, "S", device or make_device(), inventory or self.inv, session_dir,
            input_fn=scripted(*answers), print_fn=self.out.append, **kw)

    def test_full_roundtrip(self):
        session_dir = self.do_clean("1u 2d", "CONFIRMER 2 ACTIONS")
        self.assertEqual(self.restore(session_dir, "CONFIRMER RESTAURER 2"), 0)
        for name in ("com.example.a", "com.example.b"):
            self.assertEqual(package_state(self.adb, "S", 0, name),
                             {"installed": True, "enabled": True})

    def test_previously_disabled_package_is_redisabled(self):
        self.adb.pkgs["com.example.a"]["disabled"] = True
        self.inv["packages"][0]["enabled"] = False
        session_dir = self.do_clean("1u", "CONFIRMER 1 ACTION")
        self.assertEqual(self.restore(session_dir, "CONFIRMER RESTAURER 1"), 0)
        self.assertEqual(package_state(self.adb, "S", 0, "com.example.a"),
                         {"installed": True, "enabled": False})

    def test_dry_run_and_wrong_phrase_change_nothing(self):
        session_dir = self.do_clean("1d", "CONFIRMER 1 ACTION")
        before = len(self.adb.mutations())
        self.assertEqual(self.restore(session_dir, dry_run=True), 0)
        self.assertEqual(self.restore(session_dir, "oui"), 0)
        self.assertEqual(len(self.adb.mutations()), before)

    def test_package_filter(self):
        session_dir = self.do_clean("1d 2d", "CONFIRMER 2 ACTIONS")
        self.assertEqual(
            self.restore(session_dir, "CONFIRMER RESTAURER 1", only=["com.example.a"]), 0)
        self.assertFalse(self.adb.pkgs["com.example.a"]["disabled"])
        self.assertTrue(self.adb.pkgs["com.example.b"]["disabled"])

    def test_refused_on_another_build_or_user(self):
        session_dir = self.do_clean("1d", "CONFIRMER 1 ACTION")
        self.assertEqual(self.restore(session_dir, device=make_device(build="AUTRE")), 2)
        self.assertEqual(self.restore(session_dir, inventory=make_inventory(ENTRIES, 10)), 2)

    def test_missing_session(self):
        self.assertEqual(self.restore(Path(self.tmp.name) / "absent"), 1)


class RecoveryIsNotGatedTests(Base):
    """Réactiver / restaurer ne doivent jamais être bloqués par la politique."""

    def test_enable_and_restore_work_on_protected_packages(self):
        self.adb.pkgs["com.android.phone"]["disabled"] = True
        enable_package(self.adb, "S", 0, "com.android.phone")
        self.assertFalse(self.adb.pkgs["com.android.phone"]["disabled"])
        self.adb.pkgs["com.android.phone"]["installed"] = False
        restore_package(self.adb, "S", 0, "com.android.phone")
        self.assertTrue(self.adb.pkgs["com.android.phone"]["installed"])

    def test_restore_to_state_validation(self):
        for bad in (None, {}, {"installed": True}, {"installed": "oui", "enabled": True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                restore_to_state(self.adb, "S", 0, "com.example.a", bad)
        with self.assertRaises(ValueError):
            restore_to_state(self.adb, "S", 0, "com.example.a; pm clear",
                             {"installed": True, "enabled": True})
        with self.assertRaises(ValueError):
            restore_to_state(self.adb, "S", 0, "com.example.a",
                             {"installed": False, "enabled": False})

    def test_restore_to_state_fails_loudly_if_not_confirmed(self):
        self.adb.pkgs["com.example.a"]["installed"] = False
        original = self.adb.shell

        def no_effect(serial, *args):
            if args[:3] == ("cmd", "package", "install-existing"):
                self.adb.calls.append(args)
                return "Failure"
            return original(serial, *args)
        self.adb.shell = no_effect
        with self.assertRaises(AdbError):
            restore_to_state(self.adb, "S", 0, "com.example.a",
                             {"installed": True, "enabled": True})


if __name__ == "__main__":
    unittest.main()
