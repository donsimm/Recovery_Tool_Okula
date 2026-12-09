"""Befehlszeile der Test-Fernsteuerung: python3 -m okula_recovery.ctl <Befehl> [Argumente] [--json] [--confirm]."""

from __future__ import annotations

import json
import sys

from okula_recovery import control

USAGE = """Aufruf: python3 -m okula_recovery.ctl <Befehl> [Argumente] [--json] [--confirm]

  status                                   Version, NAS, Geräte, laufende Aufträge
  device <Gerät> [N]                       Inventar, Automatisierung, letzte N Verlaufseinträge
  jobs                                     alle Aufträge seit dem Start des Tools
  job <ID> [N]                             Auftrag mit den letzten N Protokollzeilen
  job cancel <ID>                          Auftrag abbrechen
  automation <Gerät> on|off|cancel         Automatisierung ein/aus (ein: mit --confirm), Lauf abbrechen
  vm <Gerät> start|start-agent|shutdown|poweroff
  vm <Gerät> snapshot list|create <Name>|revert <Name>
  log tail [N]                             Ende des Tool-Protokolls

Gerät: ID oder Name. --confirm bestätigt Rückfragen. --json gibt die Antwort roh aus."""

OFF_TEXT = ("Fernsteuerung nicht erreichbar – Tool läuft nicht oder die Fernsteuerung ist aus "
            "(Tool mit OKULA_STEUERUNG=1 starten bzw. \"remote_control\": true in config.json)")


class UsageError(Exception):
    pass


def _num(text: str, what: str) -> int:
    if not text.isdigit():
        raise UsageError(f"{what} muss eine Zahl sein: {text}")
    return int(text)


def parse(args: list[str]) -> dict:
    """Argumente → Anfrage. UsageError bei falschem Aufruf."""
    flags = {a for a in args if a.startswith("--")}
    rest = [a for a in args if not a.startswith("--")]
    unknown = flags - {"--json", "--confirm"}
    if unknown:
        raise UsageError(f"Unbekannte Option: {', '.join(sorted(unknown))}")
    if not rest:
        raise UsageError("Befehl fehlt")
    cmd, a = rest[0], rest[1:]
    req: dict = {"cmd": cmd}
    if "--confirm" in flags:
        req["confirm"] = True
    if cmd in ("status", "jobs") and not a:
        return req
    if cmd == "device" and 1 <= len(a) <= 2:
        req["device"] = a[0]
        if len(a) == 2:
            req["n"] = _num(a[1], "N")
        return req
    if cmd == "job" and a:
        if a[0] == "cancel" and len(a) == 2:
            return {**req, "action": "cancel", "id": _num(a[1], "Auftrags-ID")}
        if a[0] == "start":
            return {**req, "action": "start"}
        if len(a) <= 2:
            req.update(action="show", id=_num(a[0], "Auftrags-ID"))
            if len(a) == 2:
                req["n"] = _num(a[1], "N")
            return req
    if cmd == "automation" and len(a) == 2:
        return {**req, "device": a[0], "action": a[1]}
    if cmd == "vm" and len(a) >= 2:
        req.update(device=a[0], action=a[1])
        if a[1] == "snapshot" and len(a) in (3, 4):
            req["sub"] = a[2]
            if len(a) == 4:
                req["name"] = a[3]
            return req
        if len(a) == 2:
            return req
    if cmd == "log" and a and a[0] == "tail" and len(a) <= 2:
        req["action"] = "tail"
        if len(a) == 2:
            req["n"] = _num(a[1], "N")
        return req
    raise UsageError(f"Falscher Aufruf von „{cmd}“")


def _yes(flag: bool) -> str:
    return "ein" if flag else "aus"


def _job_line(j: dict) -> str:
    return (f"  #{j['id']}  {j['device'] or j['device_id']}  {j['label']}  {j['progress']} %  {j['state']}"
            + (f"  – {j['result']}" if j.get("result") else ""))


def _device_line(d: dict) -> str:
    where = d["vm_state"] if d["vm"] else ("verbunden " + d["ip"] if d["connected"] else "nicht verbunden")
    if d["vm"] and d["connected"]:
        where += f" · Agent {d['ip']}"
    flags = [f"Auto {_yes(d['automation'])}"]
    if d["automation_text"]:
        flags.append(d["automation_text"])
    if d["job"]:
        flags.append(d["job"])
    if not d["writable"]:
        flags.append("nur lesen")
    folder = f"{d['folder']}/" if d["folder"] else ""
    return f"  {folder}{d['name']}  [{d['id']}]  {where}  · " + " · ".join(flags)


def render(req: dict, data) -> str:
    """Antwort menschenlesbar (Deutsch)."""
    cmd = req["cmd"]
    if cmd == "status":
        nas = data["nas"]
        lines = [f"Recovery Tool {data['version']}",
                 "NAS: " + (f"verbunden ({nas['root']})" if nas["connected"] else "nicht verbunden")
                 + (f" – {nas['state']}" if nas.get("state") else ""),
                 "Automatisierung: " + ("pausiert" if data["automation_paused"] else "aktiv"),
                 f"Geräte ({len(data['devices'])}):"]
        lines += [_device_line(d) for d in data["devices"]]
        lines.append(f"Laufende Aufträge ({len(data['jobs'])}):")
        lines += [_job_line(j) for j in data["jobs"]]
        return "\n".join(lines)
    if cmd == "device":
        inv = data["inventory"]
        lines = [_device_line(data).strip(),
                 f"Hardware: {inv['hardware'] or '–'}", f"System: {inv['os'] or '–'}",
                 f"CPU: {inv['cpu'] or '–'} · RAM: {inv['memory_gb']} GB",
                 "Disks: " + (", ".join(inv["disks"]) or "–"),
                 f"Zuletzt gesehen: {inv['last_seen'] or '–'} ({inv['last_ip'] or 'keine IP'})",
                 "Automatisierung: " + json.dumps(data["automation_settings"], ensure_ascii=False),
                 "Verlauf:"]
        lines += [f"  {h.get('time', '')}  {h.get('text', '')}" for h in data["history"]]
        return "\n".join(lines)
    if cmd == "jobs":
        return "\n".join(["Aufträge:"] + [_job_line(j) for j in data]) if data else "Keine Aufträge"
    if cmd == "job" and "log" in data:
        return "\n".join([_job_line(data).strip(), f"Schritt: {data['phase'] or '–'} · {data['detail'] or ''}",
                          "Protokoll:"] + [f"  {line}" for line in data["log"]])
    if cmd == "job":
        return _job_line(data).strip()
    if cmd == "log":
        return "\n".join(data) or "Tool-Protokoll ist leer"
    if cmd == "automation":
        return f"{data['name']}: Auto {_yes(data['automation'])}" + \
            (f" · {data['automation_text']}" if data["automation_text"] else "")
    if cmd == "vm" and isinstance(data, list):
        return "\n".join(f"  {s['id']}  {s['title']}  {s['created']}" + ("  (aktuell)" if s["current"] else "")
                         + ("  (automatisch)" if s["auto"] else "") for s in data) or "Keine Snapshots"
    if isinstance(data, dict):
        return "\n".join(f"{k}: {v}" for k, v in data.items())
    return str(data)


def main(argv: list[str] | None = None, send=None, out=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    out = out or sys.stdout
    if not args or args[0] in ("-h", "--help", "hilfe"):
        print(USAGE, file=out)
        return 0 if args else 1
    try:
        req = parse(args)
    except UsageError as e:
        print(f"{e}\n\n{USAGE}", file=out)
        return 1
    try:
        answer = (send or control.request)(req)
    except (FileNotFoundError, ConnectionRefusedError):
        print(OFF_TEXT, file=out)
        return 1
    except (OSError, ValueError) as e:
        print(f"Fernsteuerung: keine gültige Antwort ({e})", file=out)
        return 1
    if "--json" in args:
        print(json.dumps(answer, ensure_ascii=False, indent=2), file=out)
    elif answer.get("ok"):
        print(render(req, answer.get("data")), file=out)
    else:
        print(f"Fehler: {answer.get('error', 'unbekannt')}", file=out)
    return 0 if answer.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
