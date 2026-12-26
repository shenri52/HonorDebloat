"""Script de récupération d'urgence (PowerShell), généré à partir des sessions.

Si le programme ne se lance plus (Python absent, dossier du projet perdu, mise à jour
cassée), ce script autonome réactive ou réinstalle les packages que HonorDebloat a
modifiés, avec ADB seul. Il est généré HORS LIGNE : aucun téléphone n'est nécessaire.

Principes :
- Le script ne sait que réactiver (`pm enable`) et réinstaller (`pm install-existing`) :
  il ne contient aucune commande qui désactive ou désinstalle.
- Chaque nom de package et chaque identifiant utilisateur est validé par la règle du
  programme avant d'être écrit dans le script : un journal falsifié ne peut pas y glisser
  de commande.
- La cible est l'ÉTAT D'ORIGINE le plus ancien enregistré : un package déjà désactivé
  ou absent avant HonorDebloat n'est pas « récupéré ».
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from .actions import _validate_target
from .session import Session, SessionError


def collect_targets(sessions_dir: Path | str) -> dict:
    """Lit toutes les sessions et retourne ce que le script doit récupérer.

    Retourne {"targets": [...], "notes": [...], "warnings": [...], "sessions": n}.
    """
    base = Path(sessions_dir)
    result = {"targets": [], "notes": [], "warnings": [], "sessions": 0}
    if not base.is_dir():
        return result

    originals: dict[str, dict] = {}   # package -> {"before": ..., "user": ...} (le plus ancien)
    reinstall: set[str] = set()
    for path in sorted(p for p in base.iterdir() if p.is_dir()):
        try:
            session = Session.load(path)
            states = session.original_states()
            entries = session.entries()
        except SessionError as exc:
            result["warnings"].append(f"Session ignorée ({path.name}) : {exc}")
            continue
        result["sessions"] += 1
        default_user = session.meta.get("android_user_id")
        for entry in entries:
            package = entry.get("package")
            if isinstance(package, str) and entry.get("action") == "uninstall":
                reinstall.add(package)
        users = {
            e["package"]: e.get("user_id", default_user)
            for e in entries if isinstance(e.get("package"), str)
        }
        for package, before in states.items():
            originals.setdefault(package, {"before": before, "user": users.get(package, default_user)})

    for package in sorted(originals):
        info = originals[package]
        try:
            user = _validate_target(info["user"], package)
        except ValueError:
            result["warnings"].append(
                f"Entrée refusée (nom de package ou utilisateur invalide) : {package!r}"
            )
            continue
        before = info["before"]
        if before.get("installed") is not True:
            result["notes"].append(f"{package} : absent à l'origine, rien à récupérer.")
        elif before.get("enabled") is not True:
            result["notes"].append(
                f"{package} : déjà désactivé avant HonorDebloat, volontairement laissé tel quel."
            )
        else:
            result["targets"].append(
                {"package": package, "user": int(user), "reinstall": package in reinstall}
            )
    return result


def build_script(targets: list[dict], generated_at: datetime | None = None) -> str:
    """Texte du script PowerShell pour les cibles données (déjà validées)."""
    stamp = (generated_at or datetime.now(timezone.utc)).strftime("%Y-%m-%d %H:%M UTC")
    rows = ",\n".join(
        "    @{ Package = '%s'; User = %d; Reinstall = $%s }"
        % (t["package"], t["user"], "true" if t["reinstall"] else "false")
        for t in targets
    )
    return _TEMPLATE.replace("@@DATE@@", stamp).replace("@@ROWS@@", rows)


def _unique_path(output_dir: Path, stamp: str) -> Path:
    candidate = output_dir / f"recuperation_urgence_{stamp}.ps1"
    number = 1
    while candidate.exists():
        number += 1
        candidate = output_dir / f"recuperation_urgence_{stamp}-{number}.ps1"
    return candidate


def run_recovery_script_mode(sessions_dir, output_dir, print_fn=print) -> int:
    print_fn("\n===== SCRIPT DE RÉCUPÉRATION D'URGENCE =====")
    data = collect_targets(sessions_dir)
    for warning in data["warnings"]:
        print_fn(f"ATTENTION : {warning}")
    print_fn(f"Sessions lues : {data['sessions']}")
    if not data["targets"]:
        for note in data["notes"]:
            print_fn(f"  - {note}")
        print_fn("Aucun package à récupérer : aucun script généré.")
        return 2

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    path = _unique_path(output_dir, now.strftime("%Y%m%dT%H%M%SZ"))
    # BOM UTF-8 : PowerShell 5.1 lit ainsi correctement les accents ; fins de ligne Windows.
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as handle:
        handle.write(build_script(data["targets"], now))

    print_fn(f"Packages à réactiver : {len(data['targets'])}")
    for target in data["targets"]:
        suffix = " (réinstallation puis réactivation)" if target["reinstall"] else ""
        print_fn(f"  - {target['package']}{suffix}")
    for note in data["notes"]:
        print_fn(f"  - ignoré : {note}")
    print_fn(f"\nScript : {path}")
    print_fn("Essai sans rien modifier :")
    print_fn(f'  powershell -ExecutionPolicy Bypass -File "{path}" -Simulation')
    print_fn("Récupération réelle (téléphone branché et déverrouillé) :")
    print_fn(f'  powershell -ExecutionPolicy Bypass -File "{path}"')
    print_fn("Gardez ce fichier hors de GitHub : il révèle des applications de votre téléphone.")
    return 0


_TEMPLATE = r"""# =====================================================================
# HonorDebloat - RECUPERATION D'URGENCE (genere le @@DATE@@)
#
# Reactive ou reinstalle les packages que HonorDebloat a modifies.
# Utilise uniquement ADB : ni Python ni le programme ne sont necessaires.
# Ce script ne sait QUE reactiver : il ne desactive et ne desinstalle rien.
#
#  1) Branchez le telephone, deverrouillez-le, activez le debogage USB.
#  2) Essai sans rien modifier :
#       powershell -ExecutionPolicy Bypass -File .\ce_script.ps1 -Simulation
#  3) Recuperation reelle :
#       powershell -ExecutionPolicy Bypass -File .\ce_script.ps1
#
# Options : -Adb "C:\chemin\adb.exe"   -Serial NUMERO   -Simulation
# N'executez ce script que s'il a ete genere sur VOTRE ordinateur.
# =====================================================================
param(
    [string]$Adb = "",
    [string]$Serial = "",
    [switch]$Simulation
)

$Packages = @(
@@ROWS@@
)

# --- Trouver adb
if (-not $Adb) {
    $trouve = Get-Command adb -ErrorAction SilentlyContinue
    if ($trouve) { $Adb = $trouve.Source }
    elseif (Test-Path 'C:\platform-tools\adb.exe') { $Adb = 'C:\platform-tools\adb.exe' }
}
if ((-not $Adb) -or (-not (Test-Path $Adb))) {
    Write-Host "adb introuvable. Relancez avec : -Adb C:\chemin\vers\adb.exe" -ForegroundColor Red
    exit 2
}
Write-Host "ADB utilise : $Adb"

$Prefixe = @()
if ($Serial) { $Prefixe = @('-s', $Serial) }

function Invoke-Adb {
    param([string[]]$Arguments)
    $sortie = & $Adb @Prefixe @Arguments 2>&1
    $codeRetour = $LASTEXITCODE
    $texte = $sortie | Out-String
    if ($codeRetour -ne 0) {
        throw ("ADB a echoue (code $codeRetour) : adb $($Arguments -join ' ')" + [Environment]::NewLine + $texte)
    }
    if ($texte -match '(?im)^\s*(Failure|Error|Exception)\b') {
        throw ("ADB a retourne une erreur : adb $($Arguments -join ' ')" + [Environment]::NewLine + $texte)
    }
    return $texte
}

# --- Verifier qu'un telephone est pret
try {
    $sortieAppareils = Invoke-Adb @('devices')
}
catch {
    Write-Host "Impossible de verifier les appareils ADB : $_" -ForegroundColor Red
    exit 2
}
$appareils = $sortieAppareils -split '\r?\n' | Where-Object { $_ -match '\tdevice' }
if (-not $appareils) {
    Write-Host "Aucun telephone autorise. Branchez-le, deverrouillez-le et acceptez le debogage USB." -ForegroundColor Red
    exit 2
}
if ((-not $Serial) -and (@($appareils).Count -gt 1)) {
    Write-Host "Plusieurs appareils detectes : relancez avec -Serial NUMERO." -ForegroundColor Red
    exit 2
}

if ($Simulation) { Write-Host "SIMULATION : aucune commande n'est envoyee au telephone." -ForegroundColor Yellow }

$echecs = 0
foreach ($p in $Packages) {
    $nom = $p.Package
    $utilisateur = [string]$p.User
    Write-Host ""
    Write-Host "== $nom"

    try {
        if ($p.Reinstall) {
            $cmd = @('shell', 'pm', 'install-existing', '--user', $utilisateur, $nom)
            Write-Host "   adb $($cmd -join ' ')"
            if (-not $Simulation) { Invoke-Adb $cmd | Out-Null }
        }

        $cmd = @('shell', 'pm', 'enable', '--user', $utilisateur, $nom)
        Write-Host "   adb $($cmd -join ' ')"
        if ($Simulation) { continue }
        Invoke-Adb $cmd | Out-Null

        # Verification : les deux commandes doivent reussir avant de conclure.
        $sortieInstalles = Invoke-Adb @('shell', 'pm', 'list', 'packages', '--user', $utilisateur)
        $sortieDesactives = Invoke-Adb @('shell', 'pm', 'list', 'packages', '-d', '--user', $utilisateur)
        $installes = @($sortieInstalles -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        $desactives = @($sortieDesactives -split '\r?\n' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        if (@($installes | Where-Object { $_ -notmatch '^package:' }).Count -gt 0 -or
            @($desactives | Where-Object { $_ -notmatch '^package:' }).Count -gt 0) {
            throw "Reponse ADB inattendue pendant la verification."
        }
        if (-not ($installes -contains "package:$nom")) {
            throw "Le package est toujours absent."
        }
        if ($desactives -contains "package:$nom") {
            throw "Le package est toujours desactive."
        }
        Write-Host "   OK" -ForegroundColor Green
    }
    catch {
        Write-Host "   ECHEC : $_" -ForegroundColor Red
        $echecs++
    }
}

Write-Host ""
if ($Simulation) {
    Write-Host "Simulation terminee. Relancez sans -Simulation pour reactiver."
    exit 0
}
if ($echecs -gt 0) {
    Write-Host "$echecs package(s) n'ont pas pu etre recuperes. Redemarrez le telephone et relancez, ou envoyez le message d'erreur." -ForegroundColor Red
    exit 1
}
Write-Host "Tous les packages ont ete recuperes. Redemarrez le telephone." -ForegroundColor Green
exit 0
"""
 }
if (-not $appareils) {
    Write-Host "Aucun telephone autorise. Branchez-le, deverrouillez-le et acceptez le debogage USB." -ForegroundColor Red
    exit 2
}
if ((-not $Serial) -and (@($appareils).Count -gt 1)) {
    Write-Host "Plusieurs appareils detectes : relancez avec -Serial NUMERO." -ForegroundColor Red
    exit 2
}

if ($Simulation) { Write-Host "SIMULATION : aucune commande n'est envoyee au telephone." -ForegroundColor Yellow }

$echecs = 0
foreach ($p in $Packages) {
    $nom = $p.Package
    $utilisateur = [string]$p.User
    Write-Host ""
    Write-Host "== $nom"

    if ($p.Reinstall) {
        $cmd = @('shell', 'pm', 'install-existing', '--user', $utilisateur, $nom)
        Write-Host "   adb $($cmd -join ' ')"
        if (-not $Simulation) { Invoke-Adb $cmd | Out-Null }
    }

    $cmd = @('shell', 'pm', 'enable', '--user', $utilisateur, $nom)
    Write-Host "   adb $($cmd -join ' ')"
    if ($Simulation) { continue }
    Invoke-Adb $cmd | Out-Null

    # Verification : le package doit etre installe et ne plus etre desactive
    $installes = ((Invoke-Adb @('shell', 'pm', 'list', 'packages', '--user', $utilisateur)) -split "`r?`n") | ForEach-Object { $_.Trim() }
    $desactives = ((Invoke-Adb @('shell', 'pm', 'list', 'packages', '-d', '--user', $utilisateur)) -split "`r?`n") | ForEach-Object { $_.Trim() }
    if (-not ($installes -contains "package:$nom")) {
        Write-Host "   ECHEC : le package est toujours absent." -ForegroundColor Red
        $echecs++
    }
    elseif ($desactives -contains "package:$nom") {
        Write-Host "   ECHEC : le package est toujours desactive." -ForegroundColor Red
        $echecs++
    }
    else {
        Write-Host "   OK" -ForegroundColor Green
    }
}

Write-Host ""
if ($Simulation) {
    Write-Host "Simulation terminee. Relancez sans -Simulation pour reactiver."
    exit 0
}
if ($echecs -gt 0) {
    Write-Host "$echecs package(s) n'ont pas pu etre recuperes. Redemarrez le telephone et relancez, ou envoyez le message d'erreur." -ForegroundColor Red
    exit 1
}
Write-Host "Tous les packages ont ete recuperes. Redemarrez le telephone." -ForegroundColor Green
exit 0
"""
