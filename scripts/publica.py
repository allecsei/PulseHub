#!/usr/bin/env python3
"""Copiază cele mai noi setupuri Pulse din repo-urile private în release-urile publice din PulseHub.

    publica.py            publică versiunile noi
    publica.py --test     doar descarcă și verifică, fără să publice

APPS_TOKEN: token fine-grained, doar citire (Contents: Read-only), pe repo-urile aplicațiilor. Nu ajunge în niciun fișier.
GH_TOKEN: tokenul propriu al rulării, pentru release-urile din PulseHub.

Setupurile sunt publice, deci orice setup care conține o cheie GitHub este refuzat. (PulseStudio se verifică la build: setupul Inno nu se poate desface aici.)
"""
import hashlib, json, os, pathlib, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

OWNER, HUB = "allecsei", "allecsei/PulseHub"
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN = os.environ.get("APPS_TOKEN", "").strip()
TEST = "--test" in sys.argv
KEY = re.compile(rb"github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{36}")
# de_la: cea mai veche versiune care se publică aici.
APPS = [
    dict(id="pulsemix", nume="PulseMix", repo="PulseMix", de_la="0.9.23", setup="PulseMix_Setup.exe", portabil="PulseMix.exe", extra=[], despre="Mixezi live și emiți la radio, din aceeași aplicație."),
    dict(id="pulserec", nume="PulseRec", repo="PulseRec", de_la="1.5.3", setup="PulseRec-Setup-x64.exe", portabil=None, ramura="updates", extra=[], despre="Înregistrezi, reiei momentul și transmiți live."),
    dict(id="pulsestudio", nume="PulseStudio", repo="PulseStudio", de_la="0.5.2", setup="PulseStudio_Setup.exe", portabil=None, ramura="updates", extra=[], despre="Montezi video, de la prima tăietură la export."),
    dict(id="pulseone", nume="PulseOne", repo="PulseOne", de_la="1.3.2", setup="PulseOneSetup.exe", portabil="PulseOnePortable.exe", extra=["PulseOneSetup.exe.blockmap", "latest.yml.sig", "latest.yml"], despre="Navighezi fără reclame și fără trackere."),
    dict(id="pulsemp", nume="PulseMP Launcher", repo="PulseMP-Launcher", de_la="1.3.1", setup="PulseMP_Setup.exe", portabil="PulseMP_Portable.zip", extra=[], despre="Intri pe SA-MP direct, fără samp.exe."),
]


class Refuzat(Exception):
    pass


def numar(v):
    if not re.fullmatch(r"v?\d+\.\d+\.\d+", v or ""):
        raise Refuzat(f"versiune neașteptată: {v!r}")
    return tuple(map(int, v.lstrip("v").split(".")))


class FaraToken(urllib.request.HTTPRedirectHandler):
    """Tokenul rămâne la api.github.com; nu pleacă mai departe la redirect."""
    def redirect_request(self, req, fp, code, msg, headers, url):
        r = super().redirect_request(req, fp, code, msg, headers, url)
        if r:
            r.remove_header("Authorization")
        return r


def cere(cale, accept="application/vnd.github+json"):
    q = urllib.request.Request("https://api.github.com/" + cale, headers={"Authorization": "Bearer " + TOKEN, "Accept": accept, "User-Agent": "PulseHub"})
    return urllib.request.build_opener(FaraToken).open(q, timeout=300)


def descarca(cale, accept, dest):
    with cere(cale, accept) as r, open(dest, "wb") as f:
        while b := r.read(1 << 20):
            f.write(b)


def sursa(app):
    """Versiunea, notele și o funcție care descarcă un fișier după nume."""
    if app.get("ramura"):
        baza = f"repos/{OWNER}/{app['repo']}/contents/"
        raw = "application/vnd.github.raw+json"
        j = json.load(cere(baza + "update.json?ref=" + app["ramura"], raw))
        def ia(nume, dest):
            descarca(baza + nume + "?ref=" + app["ramura"], raw, dest)
            if nume == app["setup"] and suma(dest) != j["sha256"].lower():
                raise Refuzat("suma de control nu se potrivește")
        return j["version"], j.get("notes", ""), ia
    j = json.load(cere(f"repos/{OWNER}/{app['repo']}/releases/latest"))
    fisiere = {a["name"]: a for a in j["assets"] if a["state"] == "uploaded"}
    def ia(nume, dest):
        if nume not in fisiere:
            raise Refuzat(f"release-ul nu conține {nume}")
        a = fisiere[nume]
        descarca(f"repos/{OWNER}/{app['repo']}/releases/assets/{a['id']}", "application/octet-stream", dest)
        if dest.stat().st_size != a["size"]:
            raise Refuzat(f"{nume} e incomplet")
        if (a.get("digest") or "").startswith("sha256:") and a["digest"][7:] != suma(dest):
            raise Refuzat(f"{nume}: suma de control nu se potrivește")
    return j["tag_name"], re.sub(r"<!--.*?-->", "", j.get("body") or "", flags=re.S).strip(), ia


def suma(f):
    h = hashlib.sha256()
    with open(f, "rb") as s:
        while b := s.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def fara_cheie(app, f, tmp):
    """Oprește publicarea dacă în fișier e o cheie GitHub. Dacă nu poate verifica, refuză."""
    d = f.read_bytes()
    if KEY.search(d) or b"PULSEREC-KEY:" in d[-1024:]:
        raise Refuzat(f"{f.name} conține o cheie")
    if app["id"] in ("pulsemix", "pulseone") and f.suffix == ".exe":
        x = tmp / ("x-" + f.stem)
        subprocess.run(["7z", "x", "-y", f"-o{x}", str(f), "resources/app.asar", "-r"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for a in list(x.rglob("*.7z")) if x.exists() else []:
            subprocess.run(["7z", "x", "-y", f"-o{x}", str(a), "resources/app.asar"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not list(x.rglob("app.asar")):
            subprocess.run(["7z", "x", "-y", f"-o{x}", str(f)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for a in x.rglob("*.7z"):
                subprocess.run(["7z", "x", "-y", f"-o{x}", str(a), "resources/app.asar"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        asar = list(x.rglob("app.asar"))
        if not asar:
            raise Refuzat(f"nu pot verifica {f.name}")
        for a in asar:
            t = a.read_bytes()
            # update-token.dat în lista de fișiere a pachetului (nu în cod)
            if KEY.search(t) or b'"update-token.dat":{' in t:
                raise Refuzat(f"{f.name} conține o cheie")


def gh(*a, **k):
    return subprocess.run(["gh", *a], check=True, text=True, **k)


def publicat(app):
    q = urllib.request.Request(f"https://github.com/{HUB}/releases/download/{app['id']}/update.json", headers={"User-Agent": "PulseHub"})
    try:
        with urllib.request.urlopen(q, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def publica(app):
    vechi = publicat(app)
    try:
        versiune, note, ia = sursa(app)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            sys.exit("::error::APPS_TOKEN a expirat sau nu e bun. Fă altul și înlocuiește secretul.")
        raise Refuzat(f"GitHub răspunde {e.code}. Are APPS_TOKEN acces la {app['repo']}?")
    versiune = versiune.lstrip("v")
    if numar(versiune) < numar(app["de_la"]):
        return vechi, f"aștept versiunea {app['de_la']} (în repo ultima e {versiune})"
    if vechi and numar(vechi["version"]) >= numar(versiune):
        return vechi, f"{vechi['version']} e deja publicat"
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        principale = [n for n in (app["setup"], app["portabil"]) if n]
        fisiere = []
        for n in principale + app["extra"]:
            ia(n, t / n)
            fisiere.append(t / n)
        for n in principale:
            fara_cheie(app, t / n, t)
        info = {n: {"size": (t / n).stat().st_size, "sha256": suma(t / n)} for n in principale}
        nou = {"version": versiune, **info[app["setup"]], "notes": note[:5000], "date": time.strftime("%Y-%m-%d"), "files": info}
        (t / "update.json").write_text(json.dumps(nou, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if TEST:
            return nou, f"{versiune} e bun de publicat"
        titlu = f"{app['nume']} {versiune}"
        (t / "note.md").write_text(f"{app['despre']}\n\n{note}\n\n**SHA-256**\n\n" + "\n".join(f"- `{n}`: `{i['sha256']}`" for n, i in info.items()) + "\n", encoding="utf-8")
        if subprocess.run(["gh", "release", "view", app["id"], "--repo", HUB], capture_output=True).returncode:
            gh("release", "create", app["id"], "--repo", HUB, "--title", titlu, "--notes-file", str(t / "note.md"), "--latest=false")
        # update.json la sfârșit: aplicațiile văd versiunea nouă abia când fișierele ei sunt la locul lor
        for f in [*fisiere, t / "update.json"]:
            gh("release", "upload", app["id"], str(f), "--repo", HUB, "--clobber")
        gh("release", "edit", app["id"], "--repo", HUB, "--title", titlu, "--notes-file", str(t / "note.md"))
        return nou, f"{versiune} publicat"


def pagina(stare):
    baza = f"https://github.com/{HUB}/releases"
    r = ["# PulseHub", "", "Setupurile aplicațiilor Pulse, pentru Windows 10 și 11 (64-bit). Fiecare buton descarcă mereu ultima versiune.", ""]
    gata = [a for a in APPS if stare.get(a["id"])]
    if gata:
        r += ["| Aplicație | Versiune | Descarcă |", "|:--|:--|:--|"]
        for a in gata:
            s = stare[a["id"]]
            alt = f" · [portabil]({baza}/download/{a['id']}/{a['portabil']})" if a["portabil"] else ""
            r.append(f"| **{a['nume']}**<br>{a['despre']} | [{s['version']}]({baza}/tag/{a['id']})<br>{round(s['size'] / 1e6)} MB | "
                     f"<a href=\"{baza}/download/{a['id']}/{a['setup']}\"><img src=\"assets/descarca-{a['id']}.svg\" alt=\"Descarcă {a['nume']}\" height=\"44\"></a>{alt} |")
        r += ["", "Aplicațiile nu au certificat Windows plătit, așa că SmartScreen poate afișa un avertisment la prima pornire. Suma de control SHA-256 a fiecărui fișier e pe pagina versiunii."]
    else:
        r += ["Primele versiuni apar aici în curând."]
    r += ["", "Făcute de [allecsei](https://github.com/allecsei).", ""]
    return "\n".join(r)


def main():
    if not TOKEN:
        print("::notice::Lipsește secretul APPS_TOKEN, deci nu e nimic de publicat. Pașii sunt în CONFIGURARE.md.")
        return
    stare, probleme = {}, 0
    for app in APPS:
        try:
            stare[app["id"]], mesaj = publica(app)
            print(f"{app['nume']}: {mesaj}")
        except (Refuzat, urllib.error.URLError, subprocess.CalledProcessError, KeyError, ValueError) as e:
            probleme += 1
            print(f"::error::{app['nume']}: {e}")
            try:
                stare[app["id"]] = publicat(app)
            except urllib.error.URLError:
                stare[app["id"]] = None
    if not TEST:
        (ROOT / "README.md").write_text(pagina(stare), encoding="utf-8")
    sys.exit(1 if probleme else 0)


if __name__ == "__main__":
    main()
