"""Checking for and installing Tunelux updates (no GTK here).

Updates come from the project's GitHub releases. How an update is installed depends
on how Tunelux was installed:

- .rpm package      → the new .rpm is installed with dnf (via pkexec)
- .deb package      → the new .deb is installed with apt (via pkexec)
- Arch package      → the new .pkg.tar.zst is installed with pacman (via pkexec)
- from source       → the release page is opened; `git pull` updates the checkout

The package's SHA-256 is checked before it is handed to the package manager: GitHub's API
lists it, and each release also has a SHA256SUMS file for when the API refuses to answer.
Without a checksum, or with a different one, nothing is installed.

The check runs at most once a day: from tunelux-guncelleme.timer (a systemd user
timer that shows a desktop notification) and when the window opens. The GNOME
extension never checks by itself; it only shows what the last check found.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import ortak
from .ceviri import _

DEPO = "abdullahnil/tunelux"
API = f"https://api.github.com/repos/{DEPO}/releases/latest"
DURUM = ortak.DURUM_KLASORU / "guncelleme.json"
KONTROL_ARALIGI = 24 * 3600
PAKET_KOKU = Path(__file__).resolve().parent
UZANTILAR = {"rpm": ".rpm", "deb": ".deb", "arch": ".pkg.tar.zst"}


def surum_demeti(s: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", s)[:3])


def _istek(url: str, kabul: str = "application/vnd.github+json"):
    return urlopen(Request(url, headers={"User-Agent": f"tunelux/{ortak.SURUM}", "Accept": kabul}), timeout=30)


def son_surum() -> dict:
    """Latest release: {"surum", "notlar", "sayfa",
                     "paketler": {"rpm"|"deb"|"arch": {"ad","url","boyut","sha256"}}}.

    Asks GitHub's API first (it has the release notes and file sizes). Without a login the API
    allows 60 requests an hour per IP address, and VPNs such as Cloudflare WARP share one
    address between many people, so it often answers 403 "rate limit exceeded". Then the
    version is read from where github.com/…/releases/latest redirects to, which has no such
    limit; the package names follow from the version (the release workflow names them).
    """
    try:
        return _api_ile()
    except (HTTPError, URLError, OSError, ValueError, KeyError):
        return _yonlendirme_ile()


def _api_ile() -> dict:
    with _istek(API) as yanit:
        veri = json.load(yanit)
    paketler = {}
    for a in veri.get("assets", []):
        tur = next((t for t, u in UZANTILAR.items() if a["name"].endswith(u)), None)
        if tur:
            paketler[tur] = {"ad": a["name"], "url": a["browser_download_url"], "boyut": a.get("size", 0),
                             "sha256": (a.get("digest") or "").removeprefix("sha256:")}
    return {
        "surum": veri["tag_name"].lstrip("v"),
        "notlar": veri.get("body") or "",
        "sayfa": veri.get("html_url", f"https://github.com/{DEPO}/releases"),
        "paketler": paketler,
    }


def paket_adlari(surum: str) -> dict:
    """Sürüm iş akışının (.github/workflows/surum.yml) paketlere verdiği adlar."""
    return {"rpm": f"tunelux-{surum}-1.noarch.rpm", "deb": f"tunelux_{surum}_all.deb",
            "arch": f"tunelux-{surum}-1-any.pkg.tar.zst"}


def _yonlendirme_ile() -> dict:
    """github.com/<depo>/releases/latest → …/releases/tag/v1.2.3 (sorgu sınırı yok)."""
    istek = Request(f"https://github.com/{DEPO}/releases/latest", method="HEAD",
                    headers={"User-Agent": f"tunelux/{ortak.SURUM}"})
    with urlopen(istek, timeout=30) as yanit:
        adres = yanit.geturl()
    m = re.search(r"/releases/tag/v?(\d+\.\d+\.\d+)$", adres)
    if not m:
        raise RuntimeError(_("Couldn't find the latest release on GitHub."))
    surum = m.group(1)
    taban = f"https://github.com/{DEPO}/releases/download/v{surum}/"
    return {
        "surum": surum,
        "notlar": "",
        "sayfa": f"https://github.com/{DEPO}/releases/tag/v{surum}",
        "paketler": {t: {"ad": ad, "url": taban + ad, "boyut": 0} for t, ad in paket_adlari(surum).items()},
    }


def yeni_mi(surum: str) -> bool:
    return surum_demeti(surum) > surum_demeti(ortak.SURUM)


def durum_oku() -> dict:
    try:
        return json.loads(DURUM.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _durum_yaz(**alanlar) -> None:
    d = durum_oku()
    d.update(alanlar)
    DURUM.parent.mkdir(parents=True, exist_ok=True)
    DURUM.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def kontrol_et(zorla: bool = False) -> dict | None:
    """Checks GitHub (at most once a day unless zorla). Returns the release if it is newer, else None."""
    d = durum_oku()
    if not zorla and time.time() - d.get("son_kontrol", 0) < KONTROL_ARALIGI:
        bilgi = d.get("bilgi")
        return bilgi if bilgi and yeni_mi(bilgi["surum"]) else None
    bilgi = son_surum()
    _durum_yaz(son_kontrol=time.time(), bilgi=bilgi)
    return bilgi if yeni_mi(bilgi["surum"]) else None


def bekleyen_surum() -> str | None:
    """A newer version found by the last check, without contacting GitHub."""
    bilgi = durum_oku().get("bilgi")
    return bilgi["surum"] if bilgi and yeni_mi(bilgi["surum"]) else None


def bildirim_gonder() -> None:
    """For the timer: check, and show a notification once per new version.

    The notification has an "Update" button; clicking it opens the update dialog.
    notify-send waits for the click, so the timer's process ends when the
    notification is answered or dismissed.
    """
    if not ortak.ayar_oku().get("guncelleme_kontrol", True):
        return
    bilgi = kontrol_et()
    if not bilgi or durum_oku().get("bildirilen") == bilgi["surum"] or not shutil.which("notify-send"):
        return
    _durum_yaz(bildirilen=bilgi["surum"])
    r = subprocess.run(["notify-send", "-a", "Tunelux", "-i", ortak.UYGULAMA_KIMLIGI, "--wait",
                        "-A", "guncelle=" + _("Update"),
                        _("Tunelux {version} is available").format(version=bilgi["surum"]),
                        _("You have {current}.").format(current=ortak.SURUM)],
                       capture_output=True, text=True)
    if r.stdout.strip() == "guncelle":
        subprocess.Popen(["tunelux", "update"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def kurulum_turu() -> str:
    """'rpm', 'deb', 'arch' or 'kaynak'."""
    dosya = str(PAKET_KOKU / "ortak.py")
    if not dosya.startswith("/usr/"):
        return "kaynak"
    for tur, komut in (("rpm", ["rpm", "-qf", dosya]), ("deb", ["dpkg", "-S", dosya]),
                       ("arch", ["pacman", "-Qo", dosya])):
        if shutil.which(komut[0]) and subprocess.run(komut, capture_output=True).returncode == 0:
            return tur
    return "bilinmiyor"


def beklenen_ozet(paket: dict) -> str:
    """Paketin SHA-256'sı: GitHub'ın API'si verdiyse o, yoksa sürümle yayınlanan SHA256SUMS dosyasından.
    Bulunamazsa RuntimeError: denetlenemeyen paket kurulmaz."""
    if re.fullmatch(r"[0-9a-f]{64}", paket.get("sha256") or ""):
        return paket["sha256"]
    try:
        with _istek(paket["url"].rsplit("/", 1)[0] + "/SHA256SUMS", kabul="*/*") as yanit:
            liste = yanit.read(64 * 1024).decode("utf-8", errors="replace")
    except OSError:   # HTTPError ve URLError de OSError'dır
        liste = ""
    for satir in liste.splitlines():
        ozet, _bosluk, ad = satir.partition("  ")
        if ad == paket["ad"] and re.fullmatch(r"[0-9a-f]{64}", ozet):
            return ozet
    raise RuntimeError(_("Couldn't get the checksum of the new version, so nothing was installed. Try again "
                         "later, or download it from the releases page."))


def _indir(url: str, hedef: Path, ilerleme=None, beklenen: int = 0) -> str:
    """Dosyayı indirir; SHA-256'sını döndürür."""
    ozet = hashlib.sha256()
    with _istek(url, kabul="*/*") as yanit, open(hedef, "wb") as f:
        toplam = int(yanit.headers.get("Content-Length") or beklenen or 0)
        alinan = 0
        while parca := yanit.read(256 * 1024):
            f.write(parca)
            ozet.update(parca)
            alinan += len(parca)
            if ilerleme and toplam:
                ilerleme(min(1.0, alinan / toplam))
    if beklenen and hedef.stat().st_size != beklenen:
        raise RuntimeError(_("The download is incomplete. Please try again."))
    return ozet.hexdigest()


def kur(bilgi: dict, ilerleme=None, durum=None) -> None:
    """Downloads and installs the release. Raises RuntimeError on failure."""
    durum = durum or (lambda _m: None)
    tur = kurulum_turu()
    if tur not in UZANTILAR:
        raise RuntimeError(_("Tunelux was not installed from a package; update it with git pull, or download "
                             "the new version from the releases page."))
    paket = bilgi["paketler"].get(tur)
    if not paket:
        raise RuntimeError(_("This release has no package for your system."))
    is_klasoru = Path(tempfile.mkdtemp(prefix="tunelux-guncelleme-"))
    try:
        dosya = is_klasoru / paket["ad"]
        durum(_("Downloading {file}…").format(file=paket["ad"]))
        beklenen = beklenen_ozet(paket)
        if _indir(paket["url"], dosya, ilerleme, paket.get("boyut", 0)) != beklenen:
            raise RuntimeError(_("The download doesn't match its checksum, so nothing was installed. "
                                 "Please try again."))
        os.chmod(is_klasoru, 0o755)      # the package manager runs as root and must read it
        os.chmod(dosya, 0o644)
        durum(_("Installing… (you'll be asked for your password)"))
        komut = {"rpm": ["pkexec", "dnf", "install", "-y", str(dosya)],
                 "deb": ["pkexec", "apt-get", "install", "-y", str(dosya)],
                 "arch": ["pkexec", "pacman", "-U", "--noconfirm", str(dosya)]}[tur]
        r = subprocess.run(komut, capture_output=True, text=True)
        if r.returncode == 126:
            raise RuntimeError(_("Installation was cancelled."))
        if r.returncode != 0:
            cikti = (r.stderr or r.stdout).strip().splitlines()
            raise RuntimeError(cikti[-1] if cikti else _("The package manager reported an error."))
        _durum_yaz(bilgi=bilgi, kuruldu=bilgi["surum"])
    finally:
        shutil.rmtree(is_klasoru, ignore_errors=True)


def kurulu_surum() -> str:
    """Version of the files on disk (may be newer than the running process after an update)."""
    m = re.search(r'^SURUM = "([^"]+)"', (PAKET_KOKU / "ortak.py").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else ortak.SURUM
