"""Befehlszeile der Test-Fernsteuerung: python3 -m okula_recovery.ctl <Befehl> [Argumente] [--json] [--confirm]."""

from __future__ import annotations

import json
import sys
import time

from okula_recovery import control, fmt

USAGE = """Aufruf: python3 -m okula_recovery.ctl <Befehl> [Argumente] [--json] [--confirm]

  status                                   Version, NAS, Geräte, laufende Aufträge
  device <Gerät> [N]                       Inventar, Automatisierung, letzte N Verlaufseinträge
  jobs                                     alle Aufträge seit dem Start des Tools
  job <ID> [N]                             Auftrag mit den letzten N Protokollzeilen
  job <ID> --wait [--timeout s]            bis zum Ende warten; Exit 0 nur bei Erfolg
  job cancel <ID>                          Auftrag abbrechen
  job start install|restore <Gerät> --feld wert … | --json '{…}'  [--wait [--timeout s]]
                                           Auftrag starten (ohne Felder: Liste der Felder)
  images [Ordner]                          Images wie im Reiter Images (Pfade für restore)
  isos                                     ISOs mit Editionen (für install)
  templates                                Vorlagen „Windows anpassen“ und Optionsschlüssel
  software                                 Namen der Software-Bibliothek
  automation <Gerät> on|off|cancel         Automatisierung ein/aus (ein: mit --confirm), Lauf abbrechen
  vm <Gerät> start|start-agent|shutdown|poweroff
  vm <Gerät> snapshot list|create <Name>|revert <Name>
  log tail [N]                             Ende des Tool-Protokolls

Gerät: ID oder Name. --confirm bestätigt Rückfragen. --json gibt die Antwort roh aus.
Felder ja/nein als ja|nein, Listen mit Komma: --software "VLC,7-Zip"."""

FLAGS = {"--json", "--confirm", "--wait"}
WAIT_POLL = 5          # s zwischen zwei Abfragen bei --wait
WAIT_DEFAULT = 4 * 3600
START_TIMEOUT = 300

OFF_TEXT = ("Fernsteuerung nicht erreichbar – Tool läuft nicht oder die Fernsteuerung ist aus "
            "(Tool mit OKULA_STEUERUNG=1 starten bzw. \"remote_control\": true in config.json)")


class UsageError(Exception):
    pass


def _num(text: str, what: str) -> int:
    if not text.isdigit():
        raise UsageError(f"{what} muss eine Zahl sein: {text}")
    return int(text)


def split(args: list[str]) -> tuple[list[str], set[str], dict]:
    """(Wörter, Schalter, --feld wert). --json mit folgendem {…} sind Felder, sonst Rohausgabe."""
    rest, flags, opts = [], set(), {}
    i = 0
    while i < len(args):
        a = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None
        if a == "--json" and nxt is not None and nxt.lstrip().startswith("{"):
            try:
                fields = json.loads(nxt)
            except ValueError as e:
                raise UsageError(f"--json: kein gültiges JSON ({e})") from None
            if not isinstance(fields, dict):
                raise UsageError("--json: JSON-Objekt {…} erwartet")
            opts.update(fields)
            i += 2
        elif a in FLAGS:
            flags.add(a)
            i += 1
        elif a.startswith("--"):
            if nxt is None or nxt.startswith("--"):
                raise UsageError(f"Wert fehlt: {a}")
            opts[a[2:].replace("-", "_")] = nxt
            i += 2
        else:
            rest.append(a)
            i += 1
    return rest, flags, opts


def parse(args: list[str]) -> dict:
    """Argumente → Anfrage. UsageError bei falschem Aufruf."""
    rest, flags, opts = split(args)
    timeout = opts.pop("timeout", None)
    if timeout is not None and "--wait" not in flags:
        raise UsageError("--timeout nur mit --wait")
    if opts and rest[:2] != ["job", "start"]:
        raise UsageError(f"Unbekannte Option: {', '.join('--' + k for k in sorted(opts))}")
    if not rest:
        raise UsageError("Befehl fehlt")
    cmd, a = rest[0], rest[1:]
    req: dict = {"cmd": cmd}
    if "--confirm" in flags:
        req["confirm"] = True
    if "--wait" in flags:
        if cmd != "job" or not a or a[0] == "cancel":
            raise UsageError("--wait nur mit job <ID> bzw. job start")
        req["wait"] = _num(str(timeout), "--timeout") if timeout is not None else WAIT_DEFAULT
    if cmd in ("status", "jobs", "isos", "templates", "software") and not a:
        return req
    if cmd == "images" and len(a) <= 1:
        if a:
            req["folder"] = a[0]
        return req
    if cmd == "device" and 1 <= len(a) <= 2:
        req["device"] = a[0]
        if len(a) == 2:
            req["n"] = _num(a[1], "N")
        return req
    if cmd == "job" and a:
        if a[0] == "cancel" and len(a) == 2:
            return {**req, "action": "cancel", "id": _num(a[1], "Auftrags-ID")}
        if a[0] == "start" and len(a) == 3:
            return {**req, "action": "start", "kind": a[1], "device": a[2], "params": opts}
        if a[0] == "start":
            raise UsageError("Aufruf: job start install|restore <Gerät> --feld wert …")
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
    if cmd == "job" and req.get("action") == "start":
        return (f"Auftrag {data['id']} gestartet: {data.get('title', '')}" if data.get("id") is not None
                else f"Auftrag angefordert – {data.get('hint', '')}")
    if cmd == "images":
        return "\n".join(f"  {r['path']}  [{r['kind']}]  {fmt.size(r['size'])}  {r['date']}"
                         + ("  ★ Master" if r["master"] else "") + (f"  Prüfung: {r['check']}" if r["check"] else "")
                         for r in data) or "Keine Images"
    if cmd == "isos":
        return "\n".join(f"  {r['path']}  {r['title']}" + ("" if r["installable"] else f"  (nicht installierbar: "
                                                                                       f"{r['reason']})")
                         + "".join(f"\n      Edition {e}" for e in r["editions"]) for r in data) or "Keine ISOs"
    if cmd == "templates":
        return "\n".join(["Vorlagen:"] + [f"  {n}: {', '.join(keys) or '–'}" for n, keys in data["templates"].items()]
                         + ["Optionsschlüssel:"] + [f"  {k}  {label}" for k, label in data["options"].items()])
    if cmd == "software":
        return "\n".join(f"  {n}" for n in data) or "Software-Bibliothek ist leer"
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


def wait(job_id: int, timeout: float, send, out, raw: bool, sleep=time.sleep, clock=time.monotonic) -> int:
    """Auftrag abfragen, bis er nicht mehr läuft; Ergebnis und Log-Ende ausgeben. Exit 0 nur bei „fertig“."""
    req = {"cmd": "job", "action": "show", "id": job_id, "n": control.LOG_N}
    deadline = clock() + timeout
    while True:
        answer = send(req)
        if not answer.get("ok"):
            print(f"Fehler: {answer.get('error', 'unbekannt')}", file=out)
            return 1
        data = answer["data"]
        if data["state"] != RUNNING or clock() >= deadline:
            break
        sleep(min(WAIT_POLL, max(0.0, deadline - clock())))
    if raw:
        print(json.dumps(answer, ensure_ascii=False, indent=2), file=out)
    else:
        print(render(req, data), file=out)
        if data["state"] == RUNNING:
            print(f"Zeitüberschreitung: Auftrag {job_id} läuft nach {timeout:g} s noch", file=out)
        elif data.get("error"):
            print(f"Fehler: {data['error']}", file=out)
    return 0 if data["state"] == DONE else 1


RUNNING, DONE = "läuft", "fertig"         # wie jobs.RUNNING/DONE (ctl bleibt ohne Abhängigkeiten zum Tool)


def main(argv: list[str] | None = None, send=None, out=None, sleep=time.sleep) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    out = out or sys.stdout
    if not args or args[0] in ("-h", "--help", "hilfe"):
        print(USAGE, file=out)
        return 0 if args else 1
    try:
        req = parse(args)
        raw = "--json" in split(args)[1]
    except UsageError as e:
        print(f"{e}\n\n{USAGE}", file=out)
        return 1
    timeout = req.pop("wait", None)
    # job start liest vor dem Start Agent und NAS (Image anpassen prüfen) – darum länger warten
    send = send or (lambda r: control.request(r, timeout=START_TIMEOUT if r.get("action") == "start"
                                              else control.MAIN_TIMEOUT + 10))
    try:
        if timeout is not None and req.get("action") == "show":
            return wait(req["id"], timeout, send, out, raw, sleep)
        answer = send(req)
        if timeout is not None and answer.get("ok") and answer["data"].get("id") is not None:
            if not raw:
                print(render(req, answer["data"]), file=out)
            return wait(answer["data"]["id"], timeout, send, out, raw, sleep)
    except (FileNotFoundError, ConnectionRefusedError):
        print(OFF_TEXT, file=out)
        return 1
    except (OSError, ValueError) as e:
        print(f"Fernsteuerung: keine gültige Antwort ({e})", file=out)
        return 1
    if raw:
        print(json.dumps(answer, ensure_ascii=False, indent=2), file=out)
    elif answer.get("ok"):
        print(render(req, answer.get("data")), file=out)
    else:
        print(f"Fehler: {answer.get('error', 'unbekannt')}", file=out)
    return 0 if answer.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
