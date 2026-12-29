"""Test-Fernsteuerung: Aufträge starten – Parameter prüfen und in die Werte übersetzen, die sonst der Dialog sammelt.

plan_*() läuft im Anfrage-Thread (liest Agent, NAS, libvirt), start_*() im Hauptthread über dieselben
Start-Funktionen wie die Dialoge (MainWindow.restore_starter, install_starter)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from okula_recovery import agentclient, archive, demostore, devices, fmt, oslib, vm, winunattend, wintweaks

LETTERS_PARAM = (f"Laufwerksbuchstaben zur Option {wintweaks.DRIVE_LETTERS}: Bezeichnung=Buchstabe, mit Komma "
                 "getrennt (z. B. Content=D)")

# Art → (Feld, Pflicht, erlaubte Werte); Reihenfolge = Anzeige in Fehlermeldungen
FIELDS: dict[str, list[tuple[str, bool, str]]] = {
    "restore": [
        ("image", True, "Pfad wie im Reiter Images & OS (relativ zum NAS oder absolut) – Liste: images"),
        ("target", True, "Zieldisk, z. B. sda oder /dev/sda"),
        ("source_disk", False, "nur Clonezilla mit mehreren Disks: Quelldisk, z. B. sda"),
        ("verify", False, "ja|nein (Standard ja: Image vorher prüfen)"),
        ("shutdown", False, "ja|nein (Standard nein: danach herunterfahren)"),
        ("snapshot", False, "ja|nein (nur VM, Standard ja: Snapshot vorher)"),
        ("way", False, "grow|adapt – Zieldisk kleiner: VM-Disk vergrössern bzw. Image anpassen"),
        ("customize", False, "ja|nein (Danach anpassen; Standard: ja bei Master-Image)"),
        ("account", False, "Benutzerkonto (Danach anpassen; leer = Windows fragt)"),
        ("swiss", False, "ja|nein (Region Schweiz, Standard ja)"),
        ("copy_profile", False, "ja|nein (Standard ja)"),
        ("software", False, "Namen aus der Software-Bibliothek, mit Komma getrennt – Liste: software"),
        ("tweak", False, "Vorlage „Windows anpassen“ – Liste: templates"),
        ("options", False, "Optionsschlüssel statt bzw. zusätzlich zur Vorlage, mit Komma getrennt"),
        ("letters", False, LETTERS_PARAM),
    ],
    "install": [
        ("iso", True, "ISO-Pfad wie unter „Betriebssysteme“ (relativ zum NAS, absolut oder Dateiname) – Liste: isos"),
        ("target", True, "Zieldisk, z. B. sda oder /dev/sda"),
        ("edition", False, "Windows: Index oder Name der Edition (Pflicht bei mehreren) – Liste: isos"),
        ("snapshot", False, "ja|nein (nur VM, Standard ja)"),
        ("swiss", False, "ja|nein (Region Schweiz, Standard ja)"),
        ("local_account", False, "Windows: ja|nein (lokales Konto statt Microsoft-Konto, Standard ja)"),
        ("account", False, f"Windows: Benutzername (Standard {winunattend.WinOptions.local_account}); Linux: "
                           "Benutzer (Standard benutzer)"),
        ("password", False, "Passwort (Windows: leer = beim ersten Anmelden; Linux: Pflicht, mind. 4 Zeichen)"),
        ("key", False, "Windows: ja|nein (hinterlegten Windows-Schlüssel verwenden, Standard ja, falls bekannt)"),
        ("privacy", False, "Windows: ja|nein (Datenschutz-Fragen überspringen, Standard ja)"),
        ("no_bitlocker", False, "Windows: ja|nein (keine automatische BitLocker-Verschlüsselung, Standard ja)"),
        ("audit", False, "Windows: ja|nein (für Master-Image, Audit-Modus, Standard nein)"),
        ("unsupported", False, "Windows 11: ja = trotzdem installieren, wenn das Gerät nicht tauglich ist"),
        ("software", False, "Windows: Namen aus der Software-Bibliothek, mit Komma getrennt – Liste: software"),
        ("tweak", False, "Windows: Vorlage „Windows anpassen“ – Liste: templates"),
        ("options", False, "Windows: Optionsschlüssel statt bzw. zusätzlich zur Vorlage, mit Komma getrennt"),
        ("letters", False, "Windows: " + LETTERS_PARAM),
        ("desktop", False, "Linux: ja|nein (Desktop, Standard ja)"),
        ("desktop_env", False, "Debian: " + ", ".join(("gnome", "kde", "xfce", "cinnamon", "mate", "lxde", "lxqt"))),
        ("ssh", False, "Linux: ja|nein (SSH-Server)"),
        ("web", False, "Debian: ja|nein (Webserver)"),
        ("standard", False, "Debian: ja|nein (Standard-Systemwerkzeuge, Standard ja)"),
        ("root_password", False, "Debian: Root-Passwort (leer = gesperrt)"),
        ("packages", False, "Linux: zusätzliche Pakete, mit Leerzeichen getrennt"),
    ],
}
OPEN_KINDS = ("image", "backup", "filerestore")       # folgen in einem späteren Abschnitt
SECRET_FIELDS = ("password", "root_password")
TRUE, FALSE = {"ja", "true", "1", "yes", "an", "ein"}, {"nein", "false", "0", "no", "aus"}


class ParamError(ValueError):
    """Parameter fehlen oder sind ungültig – Text geht als Fehler an den Aufrufer."""


@dataclass
class Context:
    """Im Hauptthread gesammelt: Gerät, Agent, Ablage (NAS bzw. Demo-Speicher) und was die Dialoge sonst lesen."""
    dev: object
    agent: object
    key: bytes
    root: str | None
    isos: list
    virsh: object = None


def field_help(kind: str) -> str:
    return "\n".join(f"  {name}{' (Pflicht)' if req else ''}: {text}" for name, req, text in FIELDS[kind])


def check_fields(kind: str, params: dict) -> None:
    """Unbekannte Felder und fehlende Pflichtangaben → ParamError mit Liste der Felder und erlaubten Werte."""
    known = {name for name, _r, _t in FIELDS[kind]}
    unknown = sorted(set(params) - known)
    missing = [name for name, req, _t in FIELDS[kind] if req and params.get(name) in (None, "")]
    if unknown or missing:
        head = []
        if missing:
            head.append("Pflichtangaben fehlen: " + ", ".join(missing))
        if unknown:
            head.append("Unbekannte Felder: " + ", ".join(unknown))
        raise ParamError("\n".join(head) + f"\nFelder für {kind}:\n" + field_help(kind))


def masked(params: dict) -> dict:
    """Parameter für Antworten und Protokoll – Passwörter durch „***“ ersetzt."""
    return {k: ("***" if k in SECRET_FIELDS and v else v) for k, v in params.items()}


def flag(params: dict, name: str, default: bool) -> bool:
    value = params.get(name)
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in TRUE:
        return True
    if text in FALSE:
        return False
    raise ParamError(f"„{name}“: ja oder nein erwartet, nicht „{value}“")


def names(params: dict, name: str) -> list[str]:
    value = params.get(name) or []
    items = value if isinstance(value, list) else str(value).split(",")
    return [str(v).strip() for v in items if str(v).strip()]


def find_disk(disks: list[dict], ref: str, dev=None) -> dict:
    ref = str(ref).strip()
    hit = next((d for d in disks if ref in (d.get("path"), d.get("name"), "/dev/" + str(d.get("name")))), None)
    if hit is None:
        have = ", ".join(f"{d.get('name')} ({d.get('path')}, {fmt.size(int(d.get('size') or 0))})" for d in disks)
        raise ParamError(f"Zieldisk „{ref}“ nicht gefunden – vorhanden: {have or 'keine'}")
    if dev is not None and devices.is_protected(dev, hit):
        raise ParamError(f"Zieldisk „{ref}“ ist geschützt – nichts gestartet")
    if any(p.get("mounted") for p in hit.get("partitions") or []):
        raise ParamError("Eine Partition der Zieldisk ist eingehängt.")
    return hit


def agent_disks(ctx: Context) -> list[dict]:
    try:
        return agentclient.get_info(ctx.agent.ip, ctx.key, ctx.agent.control_port).get("disks") or []
    except Exception as e:
        raise ParamError(f"Agent nicht erreichbar: {e}") from None


def _rel(path, root) -> str:
    try:
        return os.path.relpath(path, root) if root else str(path)
    except ValueError:
        return str(path)


def _pick(items: list, ref: str, root: str | None, what: str, listing: str):
    """Eintrag über absoluten Pfad, Pfad relativ zur Ablage oder eindeutigen Dateinamen."""
    ref = str(ref).strip()
    want = ref.strip("/")
    hits = [i for i in items if str(i.path) == ref or _rel(i.path, root) == want]
    if not hits:
        hits = [i for i in items if i.path.name == Path(want).name]
    if len(hits) == 1:
        return hits[0]
    names_ = sorted(_rel(i.path, root) for i in (hits or items))[:15]
    raise ParamError(f"{what} „{ref}“ {'mehrdeutig' if hits else 'nicht gefunden'} – "
                     f"{'Treffer' if hits else 'vorhanden'}: {', '.join(names_) or 'keine'} (Liste: {listing})")


def images(ctx: Context) -> list:
    """Images wie im Dialog „Image zurückspielen“: Demo-Images nur fürs Demo-Gerät, echte nie fürs Demo-Gerät."""
    if not ctx.root:
        raise ParamError("NAS ist nicht verbunden")
    return demostore.allowed_images(archive.scan(ctx.root).all_images(), ctx.dev)


def tweak_choice(params: dict, allowed: bool = True, why: str = "") -> dict | None:
    template = str(params.get("tweak") or "").strip()
    keys = names(params, "options")
    if not template and not keys:
        return None
    if not allowed:
        raise ParamError(why)
    if template and template not in wintweaks.TEMPLATE_NAMES:
        raise ParamError(f"Vorlage „{template}“ unbekannt – erlaubt: {', '.join(wintweaks.TEMPLATE_NAMES)}")
    bad = [k for k in keys if k not in wintweaks.BY_KEY]
    if bad:
        raise ParamError(f"Unbekannte Optionsschlüssel: {', '.join(bad)} – Liste: templates")
    chosen = set(wintweaks.embed_template_keys(template)) | set(keys)
    letters = "\n".join(names(params, "letters"))
    if wintweaks.DRIVE_LETTERS in chosen:
        try:
            wintweaks.parse_letters(letters)
        except wintweaks.TweakError as e:
            raise ParamError(str(e)) from None
    return wintweaks.choice(template or wintweaks.NO_TEMPLATE, chosen, letters)


def software_names(params: dict, root: str | None) -> list[str]:
    wanted = names(params, "software")
    if not wanted:
        return []
    from okula_recovery import software
    if not root:
        raise ParamError("Software: NAS ist nicht verbunden")
    missing = software.resolve(software.scan(root, write=False), wanted)[1]
    if missing:
        raise ParamError(f"Software nicht in der Bibliothek: {', '.join(missing)} – Liste: software")
    return wanted


# ---------- Image zurückspielen ----------

def _shrink_lines(path: str, size: int, source_disk: str | None):
    """Wie RestoreDialog._shrink_state: Plan-Zeilen oder Grund als Text."""
    from okula_recovery import shrink
    try:
        return shrink.plan(path, size, source_disk).lines()
    except shrink.ShrinkError as e:
        return str(e)
    except Exception as e:
        return f"Prüfung fehlgeschlagen: {e}"


def plan_restore(ctx: Context, params: dict) -> dict:
    """Werte wie RestoreDialog.on_response → Argumente für MainWindow.restore_starter(...)(**plan)."""
    check_fields("restore", params)
    img = _pick(images(ctx), params["image"], ctx.root, "Image", "images")
    source_disk = None
    if img.kind == "Disk-Image":
        try:
            meta = agentclient.load_image(img.path)
        except agentclient.AgentError as e:
            raise ParamError(f"Image nicht lesbar: {e}") from None
        info, machine = meta.get("disk", {}), meta.get("machine", "?")
    elif img.kind == "Clonezilla":
        from okula_recovery import clonezilla
        found = clonezilla.disks(img.path)
        source_disk = str(params.get("source_disk") or (found[0] if len(found) == 1 else ""))
        if source_disk not in found:
            raise ParamError(f"„source_disk“ fehlt oder ist falsch – erlaubt: {', '.join(found)}")
        try:
            info = clonezilla.build(img.path, source_disk)["source"]
        except (clonezilla.ClonezillaError, OSError) as e:
            raise ParamError(f"Nicht zurückspielbar: {e}") from None
        machine = img.path.name
    else:
        raise ParamError(f"„{img.name}“ ist kein zurückspielbares Image ({img.kind})")
    target = find_disk(agent_disks(ctx), params["target"], ctx.dev)
    need, size = int(info.get("size") or 0), int(target["size"])
    adapt = grow = None
    way = str(params.get("way") or "").strip()
    if way not in ("", "grow", "adapt"):
        raise ParamError(f"„way“: grow oder adapt erwartet, nicht „{way}“")
    if size < need:
        head = f"Zieldisk kleiner als das Image: {fmt.size(size)} < {fmt.size(need)}"
        if ctx.dev.is_vm:
            try:
                from okula_recovery import shrink
                grow_info = {"snapshots": ctx.virsh.snapshot_count(ctx.dev.vm["name"]),
                             "pool_free": ctx.virsh.pool_free(),
                             "image_used": shrink.used_bytes(str(img.path), source_disk)}
            except Exception as e:
                grow_info = f"Prüfung fehlgeschlagen: {e}"
            ways = vm.restore_ways(need, grow_info, _shrink_lines(str(img.path), size, source_disk))
            way = way or ways.default()
            if not ways.allowed(way):
                raise ParamError(f"{head} – Vergrössern: {ways.grow_why or 'möglich'}; "
                                 f"Anpassen: {ways.adapt_why or 'möglich'}")
            if way == "grow":
                grow = ways.grow_gb
            else:
                adapt = size
        else:
            lines = _shrink_lines(str(img.path), size, source_disk)
            if isinstance(lines, str):
                raise ParamError(f"{head} – Anpassen geht nicht: {lines}")
            if way != "adapt":
                raise ParamError(f"{head} – Image lässt sich anpassen (\"way\": \"adapt\"): " + "; ".join(lines))
            adapt = size
    custom = None
    if flag(params, "customize", bool(img.master)):
        custom = {"swiss": flag(params, "swiss", True), "account": str(params.get("account") or "").strip(),
                  "copy_profile": flag(params, "copy_profile", True),
                  "software": software_names(params, ctx.root), "tweak": tweak_choice(params)}
    elif any(params.get(k) not in (None, "") for k in ("account", "software", "tweak", "options", "letters")):
        raise ParamError("Danach-anpassen-Felder nur mit \"customize\": ja")
    plan = {"image": str(img.path), "source_disk": source_disk, "target": target["path"],
            "verify": flag(params, "verify", True), "shutdown": flag(params, "shutdown", False),
            "label": f"{machine} ({info.get('name', '?')})", "custom": custom, "adapt": adapt,
            "snapshot": ctx.dev.is_vm and flag(params, "snapshot", True)}
    if grow:
        plan["grow_gb"] = grow
    return plan


# ---------- OS installieren ----------

def _edition(iso, ref) -> int:
    editions = iso.meta.get("windows", {}).get("editions") or []
    listing = ", ".join(f"{e['index']}: {e['name']}" for e in editions)
    if ref in (None, ""):
        if len(editions) == 1:
            return int(editions[0]["index"])
        raise ParamError(f"„edition“ fehlt – erlaubt: {listing}")
    hit = next((e for e in editions if str(e["index"]) == str(ref).strip()
                or e["name"].lower() == str(ref).strip().lower()), None)
    if hit is None:
        raise ParamError(f"Edition „{ref}“ nicht auf dem Medium – erlaubt: {listing}")
    return int(hit["index"])


def plan_install(ctx: Context, params: dict) -> dict:
    """Werte wie InstallDialog._on_response → Argumente für MainWindow.install_starter(...)(**plan)."""
    check_fields("install", params)
    if not ctx.isos:
        raise ParamError("Keine ISO unter „Betriebssysteme“ (NAS verbunden?)")
    iso = _pick(ctx.isos, params["iso"], ctx.root, "ISO", "isos")
    if not oslib.installable(iso.meta):
        raise ParamError(f"„{iso.path.name}“ lässt sich nicht direkt installieren: {oslib.install_reason(iso.meta)}")
    windows = iso.family == "windows"
    disk = find_disk(agent_disks(ctx), params["target"], ctx.dev)
    need = 40 * 1000**3 if windows else 30 * 1000**3 + iso.size
    if int(disk["size"]) < need:
        raise ParamError(f"Disk zu klein: {fmt.size(int(disk['size']))} (mind. {fmt.size(need)})")
    dev = ctx.dev
    plan = {"iso": iso, "disk": disk, "index": None, "snapshot": dev.is_vm and flag(params, "snapshot", True)}
    if not windows:
        from okula_recovery import linuxsetup
        user, password = str(params.get("account") or "benutzer").strip(), str(params.get("password") or "")
        root_pw = str(params.get("root_password") or "")
        try:
            linuxsetup.username(user)
            packages = linuxsetup.parse_packages(str(params.get("packages") or ""))
        except linuxsetup.LinuxSetupError as e:
            raise ParamError(str(e)) from None
        if len(password) < 4:
            raise ParamError("Passwort: mindestens 4 Zeichen (\"password\")")
        if 0 < len(root_pw) < 4:
            raise ParamError("Root-Passwort: mindestens 4 Zeichen (oder leer lassen)")
        env = params.get("desktop_env")
        desktop = bool(env) if env is not None else flag(params, "desktop", True)
        plan["opts"] = linuxsetup.LinuxOptions(
            username=user, password=password, hostname=dev.name, swiss_region=flag(params, "swiss", True),
            desktop=desktop, desktop_env=str(env) if env is not None else "gnome",
            standard=flag(params, "standard", True), ssh=flag(params, "ssh", False), web=flag(params, "web", False),
            root_password=root_pw, packages=packages)
        return plan
    from okula_recovery import win11, winsetup
    w = iso.meta.get("windows", {})
    plan["index"] = _edition(iso, params.get("edition"))
    audit = flag(params, "audit", False)
    account_on = flag(params, "local_account", True) and not audit
    user = str(params.get("account", winunattend.WinOptions.local_account) or "").strip()
    if account_on:
        problem = winunattend.pruefe_kontoname(user)
        if problem:
            raise ParamError(problem)
    key = dev.windows_key[0]
    use_key = flag(params, "key", bool(key)) and not audit
    if use_key and not key:
        raise ParamError("Kein Windows-Schlüssel bekannt (im Gerätefenster hinterlegen) – \"key\": nein")
    unsupported = False
    if w.get("product") == "Windows 11":
        result = win11.check(dev.inventory)
        if result.status == "no":
            if not flag(params, "unsupported", False):
                raise ParamError("Gerät ist nicht Windows-11-tauglich: " + "; ".join(result.reasons)
                                 + " – trotzdem: \"unsupported\": ja")
            unsupported = True
    plan["opts"] = winunattend.WinOptions(
        bypass_requirements=False, local_account=user if account_on else "",
        password=str(params.get("password") or "") if account_on else "",
        skip_privacy=flag(params, "privacy", True), no_bitlocker=flag(params, "no_bitlocker", True),
        swiss_region=flag(params, "swiss", True), ui_language=(w.get("languages") or ["de-DE"])[0],
        computer_name="" if audit else dev.name, arch=w.get("arch") or "amd64", skip_network=True,
        product_key=key if use_key else "", unsupported_hardware=unsupported, audit_mode=audit)
    soft = software_names(params, ctx.root)        # Demo-Gerät: Beispiel-Installer im Demo-Speicher
    if soft:
        plan["software"] = soft
    tweak = tweak_choice(params, not audit, winsetup.TWEAK_AUDIT)
    if tweak:
        plan["tweak"] = tweak
    return plan


PLANS = {"restore": plan_restore, "install": plan_install}


# ---------- Listen für die Hilfs-Befehle ----------

def image_rows(ctx: Context, folder: str = "") -> list[dict]:
    want = str(folder or "").strip("/")
    rows = []
    for i in images(ctx):
        rel = _rel(i.path, ctx.root)
        if want and not (rel == want or rel.startswith(want + "/")):
            continue
        rows.append({"path": rel, "kind": i.kind, "size": i.size, "date": i.mtime.isoformat(timespec="minutes"),
                     "master": i.master, "check": (i.check or {}).get("status", "")})
    return sorted(rows, key=lambda r: r["path"])


def iso_rows(ctx: Context) -> list[dict]:
    rows = []
    for iso in ctx.isos:
        editions = iso.meta.get("windows", {}).get("editions") or []
        rows.append({"path": _rel(iso.path, ctx.root), "title": iso.title, "family": iso.family,
                     "installable": oslib.installable(iso.meta), "reason": oslib.install_reason(iso.meta),
                     "editions": [f"{e['index']}: {e['name']}" for e in editions]})
    return sorted(rows, key=lambda r: r["path"])


def template_rows() -> dict:
    return {"templates": {name: sorted(wintweaks.embed_template_keys(name)) for name in wintweaks.TEMPLATE_NAMES},
            "options": {o.key: o.label for o in wintweaks.OPTIONS}}


def software_rows(root: str | None) -> list[str]:
    from okula_recovery import software
    if not root:
        raise ParamError("NAS ist nicht verbunden")
    return sorted(e.name for e in software.scan(root, write=False))
