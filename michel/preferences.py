"""Fenêtre des réglages."""

import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from michel import settings  # noqa: E402
from michel.llm import Brain  # noqa: E402
from michel.render import clean  # noqa: E402


class Preferences(Adw.PreferencesDialog):
    """Les réglages sont enregistrés à la fermeture et avant un test."""

    def __init__(self, brain: Brain, keyring):
        super().__init__(title="Réglages")
        self._brain = brain
        self._keyring = keyring
        current = settings.load()
        page = Adw.PreferencesPage()
        self.add(page)

        service = Adw.PreferencesGroup(
            title="Intelligence artificielle",
            description=(
                "Facultative. Elle reçoit les éléments douteux et tes questions, "
                "secrets reconnus masqués. Le reste ne quitte pas ta machine."
            ),
        )
        page.add(service)
        self.enabled = Adw.SwitchRow(title="Utiliser l'IA", active=current.enabled)
        self.url = Adw.EntryRow(
            title="Adresse (compatible OpenAI)", text=current.base_url
        )
        self.model = Adw.EntryRow(title="Modèle", text=current.model)
        self.key = Adw.PasswordEntryRow(title="Nouvelle clé API")
        for row in (self.enabled, self.url, self.model, self.key):
            service.add(row)

        note = Adw.ActionRow(
            title="Stockage de la clé",
            subtitle="Gardée dans le trousseau GNOME, jamais dans un fichier",
        )
        delete = Gtk.Button(label="Supprimer", valign=Gtk.Align.CENTER)
        delete.connect("clicked", self._on_delete)
        note.add_suffix(delete)
        service.add(note)
        check = Adw.ActionRow(title="Vérifier la connexion", subtitle="Un appel court")
        self.test_button = Gtk.Button(label="Tester", valign=Gtk.Align.CENTER)
        self.test_button.connect("clicked", self._on_test)
        check.add_suffix(self.test_button)
        service.add(check)

        self.analysis = self._prompt(
            page,
            "Prompt d'analyse",
            "Les règles de sécurité et le format de réponse sont toujours ajoutés.",
            current.analysis_prompt,
            settings.ANALYSIS_PROMPT,
        )
        self.chat = self._prompt(
            page,
            "Prompt de conversation",
            "Pour les questions posées dans la barre.",
            current.chat_prompt,
            settings.CHAT_PROMPT,
        )
        self.connect("closed", lambda *_: self.save())

    def _prompt(self, page, title, description, value, default) -> Gtk.TextBuffer:
        group = Adw.PreferencesGroup(title=title, description=description)
        reset = Gtk.Button(label="Par défaut", valign=Gtk.Align.CENTER)
        reset.add_css_class("flat")
        group.set_header_suffix(reset)
        view = Gtk.TextView(
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            top_margin=12,
            bottom_margin=12,
            left_margin=12,
            right_margin=12,
            css_classes=["card"],
        )
        view.set_size_request(-1, 110)
        buffer = view.get_buffer()
        buffer.set_text(value)
        reset.connect("clicked", lambda _button: buffer.set_text(default))
        group.add(view)
        page.add(group)
        return buffer

    def values(self) -> settings.Settings:
        def text(buffer, default):
            value = buffer.get_text(*buffer.get_bounds(), False).strip()
            return value or default

        return settings.Settings(
            enabled=self.enabled.get_active(),
            base_url=self.url.get_text().strip() or settings.OPENAI_URL,
            model=self.model.get_text().strip(),
            analysis_prompt=text(self.analysis, settings.ANALYSIS_PROMPT),
            chat_prompt=text(self.chat, settings.CHAT_PROMPT),
        )

    def save(self, then=None) -> None:
        """Enregistre, puis lance `then` hors du fil GTK."""
        key = self.key.get_text().strip()
        self.key.set_text("")

        def work():
            if key:
                self._keyring.store(key)
            return then() if then else None

        try:
            settings.save(self.values())
        except OSError as error:
            self._toast(f"Réglages non enregistrés : {error}")
            return
        if key or then:
            self._background(work, "Clé enregistrée." if key and not then else "")

    def _on_test(self, _button) -> None:
        self.test_button.set_sensitive(False)
        self.save(lambda: self._brain.test() and "Connexion réussie.")

    def _on_delete(self, _button) -> None:
        self._background(self._keyring.delete, "Clé supprimée.")

    def _background(self, work, message: str) -> None:
        def target():
            try:
                text = work()
                text = text if isinstance(text, str) else message
            except Exception as error:  # affiché tel quel à l'utilisateur
                text = f"Échec : {error}"
            GLib.idle_add(finish, text or "Réponse vide du service.")

        def finish(text):
            self.test_button.set_sensitive(True)
            self._toast(text)

        threading.Thread(target=target, daemon=True).start()

    def _toast(self, text: str) -> None:
        toast = Adw.Toast(use_markup=False)
        toast.set_title(clean(text))
        self.add_toast(toast)
