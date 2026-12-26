"""Fenêtre des réglages."""

import subprocess
import threading
import time
from dataclasses import replace
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, GObject, Gtk  # noqa: E402

from michel import __version__, icon, providers, settings, voice  # noqa: E402
from michel.catalog import Model  # noqa: E402
from michel.i18n import available, meta, t  # noqa: E402
from michel.journal import DETAILED, Journal  # noqa: E402
from michel.keys import Keys  # noqa: E402
from michel.llm import Brain  # noqa: E402
from michel.platforms import system  # noqa: E402
from michel.platforms.base import AI_KEY, SPEECH_KEY, VOICE_KEY  # noqa: E402
from michel.render import clean  # noqa: E402
from michel.speech import SPEEDS, Speech, local_voices  # noqa: E402
from michel.speech import language as speech_language  # noqa: E402
from michel.usage import Usage  # noqa: E402
from michel.usage_page import UsagePage  # noqa: E402


def _price_text(value: float) -> str:
    if not value:
        return ""
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return text.replace(".", meta("_decimal"))


class Preferences(Adw.PreferencesDialog):
    """Les réglages sont enregistrés à la fermeture et avant un test."""

    replaced = False  # refermés pour être rouverts dans une autre langue

    def __init__(
        self,
        brain: Brain,
        speech: voice.Voice,
        reader: Speech,
        keys: Keys,
        usage: Usage,
        log: Journal,
        data_dir: Path,
        on_language,
    ):
        super().__init__(title=t("Réglages"))
        self._brain = brain
        self._speech = speech
        self._reader = reader
        self._keys = keys
        self._journal = log
        current = settings.load()
        self._first_model = not current.model
        page = Adw.PreferencesPage(
            title=t("Réglages"), name="settings", icon_name="emblem-system-symbolic"
        )
        self.add(page)
        self.add(UsagePage(usage, data_dir))

        self._on_language = on_language
        self._codes = ["", *available()]
        names = [t("Celle du système"), *available().values()]
        self.language = Adw.ComboRow(
            title=t("Langue"), model=Gtk.StringList.new(names), use_markup=False
        )
        if current.language in self._codes:
            self.language.set_selected(self._codes.index(current.language))
        self.language.connect("notify::selected", self._language_chosen)
        general = Adw.PreferencesGroup()
        self.keep = Adw.SwitchRow(
            title=t("Garder les conversations"),
            subtitle=t("Sur ta machine, secrets reconnus masqués"),
            active=current.keep_chats,
        )
        general.add(self.language)
        general.add(self._icon_row(current.icon, data_dir))
        self.launcher = Adw.ActionRow(title=t("Michel dans la liste des applications"))
        self.launch_button = Gtk.Button(valign=Gtk.Align.CENTER)
        self.launch_button.connect("clicked", self._toggle_launcher)
        self.launcher.add_suffix(self.launch_button)
        self._show_launcher()
        general.add(self.launcher)
        self.startup = Adw.ActionRow(title=t("Lancer Michel avec la session"))
        self.startup_button = Gtk.Button(valign=Gtk.Align.CENTER)
        self.startup_button.connect("clicked", self._toggle_startup)
        self.startup.add_suffix(self.startup_button)
        self._show_startup()
        general.add(self.startup)
        general.add(self.keep)
        self.copies = Adw.ComboRow(
            title=t("Quand je copie une commande ou un lien"),
            subtitle=t("Lu sur ta machine. Rien n'est gardé ni envoyé."),
            model=Gtk.StringList.new([t(x) for x in settings.CLIPBOARD.values()]),
        )
        modes = list(settings.CLIPBOARD)
        if current.clipboard in modes:
            self.copies.set_selected(modes.index(current.clipboard))
        general.add(self.copies)
        self.watch = Adw.SwitchRow(
            title=t("Alerter si un processus est suspect"),
            subtitle=t("Ceux qui tournent déjà et les nouveaux. Rien n'est envoyé."),
            active=current.watch_processes,
        )
        general.add(self.watch)
        self.downloads = Adw.SwitchRow(
            title=t("Alerter si un téléchargement est suspect"),
            subtitle=t("Lit chaque nouveau fichier du dossier Téléchargements"),
            active=current.watch_downloads,
        )
        general.add(self.downloads)
        page.add(general)

        # Un prompt par défaut s'affiche traduit, mais s'enregistre sous sa forme
        # d'origine : il suivra la langue tant qu'on ne le modifie pas.
        prompts = (settings.ANALYSIS_PROMPT, settings.CHAT_PROMPT)
        self._defaults = {t(prompt): prompt for prompt in prompts}

        service = Adw.PreferencesGroup(
            title=t("Intelligence artificielle"),
            description=(
                t(
                    "Facultative. Elle reçoit les éléments douteux et tes questions, "
                    "secrets reconnus masqués. Le reste ne quitte pas ta machine."
                )
            ),
        )
        page.add(service)
        self.enabled = Adw.SwitchRow(title=t("Utiliser l'IA"), active=current.enabled)
        self.url = Adw.EntryRow(
            title=t("Adresse (compatible OpenAI)"), text=current.base_url
        )
        self.provider = Adw.ComboRow(title=t("Fournisseur"), use_markup=False)
        self.model = Adw.EntryRow(title=t("Modèle"), text=current.model)
        self.vision = Adw.EntryRow(
            title=t("Modèle pour les images (vide : le même)"),
            text=current.vision_model,
        )
        self.key = Adw.PasswordEntryRow(
            title=t("Nouvelle clé API (inutile pour un service local)")
        )
        # Valider l'adresse ou la clé propose aussitôt les modèles du service.
        for row in (self.url, self.key):
            row.set_show_apply_button(True)
            row.connect("apply", lambda _row: self.propose_models())
        self.choose = Gtk.Button(label=t("Choisir…"), valign=Gtk.Align.CENTER)
        self.choose.connect("clicked", lambda _button: self.propose_models())
        self.model.add_suffix(self.choose)
        for row in (
            self.enabled,
            self.provider,
            self.url,
            self.key,
            self.model,
            self.vision,
        ):
            service.add(row)

        prices = Adw.ExpanderRow(
            title=t("Prix du modèle"),
            subtitle=t("En dollars par million de tokens, pour estimer le coût"),
        )
        self.sent = Adw.EntryRow(
            title=t("Tokens envoyés"), text=_price_text(current.price_sent)
        )
        self.received = Adw.EntryRow(
            title=t("Tokens reçus"), text=_price_text(current.price_received)
        )
        for row in (self.sent, self.received):
            prices.add_row(row)
        service.add(prices)
        # L'ancien prix ne vaut plus rien pour un autre modèle.
        self.model.connect("changed", lambda _row: self._set_price(None))
        self._offer(
            self.provider,
            providers.CHATTING,
            self.url,
            self.key,
            (self.model, self.vision, self.sent, self.received),
        )

        note = Adw.ActionRow(
            title=t("Stockage de la clé"),
            subtitle=t(system().key_place),
        )
        delete = Gtk.Button(label=t("Supprimer"), valign=Gtk.Align.CENTER)
        delete.connect("clicked", self._on_delete, AI_KEY)
        note.add_suffix(delete)
        service.add(note)
        check = Adw.ActionRow(
            title=t("Vérifier la connexion"), subtitle=t("Un appel court")
        )
        self.test_button = Gtk.Button(label=t("Tester"), valign=Gtk.Align.CENTER)
        self.test_button.connect("clicked", self._on_test)
        check.add_suffix(self.test_button)
        service.add(check)
        page.add(self._voice_group(current))
        if system().speaks:
            page.add(self._reading_group(current))

        self.analysis = self._prompt(
            page,
            t("Prompt d'analyse"),
            t("Les règles de sécurité et le format de réponse sont toujours ajoutés."),
            t(current.analysis_prompt),
            t(settings.ANALYSIS_PROMPT),
        )
        self.chat = self._prompt(
            page,
            t("Prompt de conversation"),
            t("Pour les questions posées dans la barre."),
            t(current.chat_prompt),
            t(settings.CHAT_PROMPT),
        )
        about = Adw.PreferencesGroup()
        self.version = Adw.ActionRow(
            title=t("Version de Michel"),
            subtitle=__version__,
            subtitle_selectable=True,
            css_classes=["property"],
        )
        about.add(self.version)
        page.add(self._journal_group(current))
        page.add(about)
        self.connect("closed", self._on_closed)

    def _on_closed(self, _dialog) -> None:
        self._reader.stop()
        if not self.replaced:
            self.save()

    # Reconnaissance vocale

    def _voice_group(self, current: settings.Settings) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(
            title=t("Reconnaissance vocale"),
            description=t(
                "Facultative. Un micro apparaît dans la barre : ta voix ne part vers "
                "ce service que si tu cliques dessus."
            )
            if system().hears
            else t(
                "Facultative. Tu peux choisir le service et le tester, mais Michel ne "
                "sait pas encore ouvrir le micro sur {system}.",
                system=system().name,
            ),
        )
        # Coupée, elle reste repliée : le test n'est pas accessible.
        self.voice = Adw.ExpanderRow(
            title=t("Utiliser la reconnaissance vocale"),
            subtitle=t("Rien n'est envoyé tant qu'elle est coupée"),
            show_enable_switch=True,
            enable_expansion=current.voice_enabled,
            expanded=current.voice_enabled,
        )
        group.add(self.voice)
        self.voice_same = Adw.SwitchRow(
            title=t("Même adresse et même clé que l'IA"), active=current.voice_same
        )
        self.voice_provider = Adw.ComboRow(title=t("Fournisseur"), use_markup=False)
        self.voice_url = Adw.EntryRow(
            title=t("Adresse (compatible OpenAI)"), text=current.voice_url
        )
        self.voice_key = Adw.PasswordEntryRow(
            title=t("Nouvelle clé API (inutile pour un service local)")
        )
        self.voice_model = Adw.EntryRow(
            title=t("Modèle de reconnaissance vocale"), text=current.voice_model
        )
        self.voice_choose = Gtk.Button(label=t("Choisir…"), valign=Gtk.Align.CENTER)
        self.voice_choose.connect("clicked", lambda _button: self.propose_voices())
        self.voice_model.add_suffix(self.voice_choose)
        self._spoken = ["", voice.AUTO, *voice.LANGUAGES]
        names = [t("Celle de Michel"), t("Reconnue par le service")]
        self.voice_language = Adw.ComboRow(
            title=t("Langue parlée"),
            model=Gtk.StringList.new([*names, *voice.LANGUAGES.values()]),
            use_markup=False,
        )
        if current.voice_language in self._spoken:
            place = self._spoken.index(current.voice_language)
            self.voice_language.set_selected(place)
        stored = Adw.ActionRow(
            title=t("Stockage de la clé"), subtitle=t(system().key_place)
        )
        delete = Gtk.Button(label=t("Supprimer"), valign=Gtk.Align.CENTER)
        delete.connect("clicked", self._on_delete, VOICE_KEY)
        stored.add_suffix(delete)
        check = Adw.ActionRow(
            title=t("Vérifier la connexion"),
            subtitle=t("Envoie une seconde de son fabriqué, sans rien de privé"),
        )
        self.voice_test = Gtk.Button(label=t("Tester"), valign=Gtk.Align.CENTER)
        self.voice_test.connect("clicked", self._on_voice_test)
        check.add_suffix(self.voice_test)
        for row in (
            self.voice_same,
            self.voice_provider,
            self.voice_url,
            self.voice_key,
            self.voice_model,
            self.voice_language,
            stored,
            check,
        ):
            self.voice.add_row(row)
        for row in (self.voice_provider, self.voice_key, stored):
            self.voice_same.bind_property(
                "active",
                row,
                "visible",
                GObject.BindingFlags.SYNC_CREATE | GObject.BindingFlags.INVERT_BOOLEAN,
            )
        show = self._offer(
            self.voice_provider,
            providers.HEARING,
            self.voice_url,
            self.voice_key,
            (self.voice_model,),
            lambda: not self.voice_same.get_active(),
        )
        self.voice_same.connect("notify::active", show)
        return group

    # Journal de sécurité

    def _journal_group(self, current: settings.Settings) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(
            title=t("Journal de sécurité"),
            description=t(
                "Note ce que Michel analyse, ce que tu acceptes ou refuses, ce qu'il "
                "fait et ce qu'il envoie. Il reste sur ta machine. Les secrets "
                "reconnus y sont masqués, mais ce filtre peut en manquer."
            ),
        )
        self.journal = Adw.ExpanderRow(
            title=t("Garder un journal"),
            subtitle=str(self._journal.folder),
            use_markup=False,
            show_enable_switch=True,
            enable_expansion=current.journal_enabled,
            expanded=False,
        )
        group.add(self.journal)
        self.journal_days, self._days = self._choice(
            t("Durée"),
            [(n, t("{n} jours", n=n)) for n in (30, 90, 365)],
            current.journal_days,
        )
        self.journal_size, self._sizes = self._choice(
            t("Taille maximale"),
            [(n, t("{n} Mo", n=n)) for n in (10, 50, 200)],
            current.journal_size,
        )
        self._detailed, self._until = self._journal.detailed, None
        self.journal_detailed = Adw.SwitchRow(
            title=t("Garder aussi le contenu pendant 24 heures"),
            subtitle=t(
                "Les textes copiés, les fichiers lus par l'IA et les résultats des "
                "commandes. Se coupe tout seul."
            ),
            active=self._detailed,
        )
        for row in (self.journal_days, self.journal_size, self.journal_detailed):
            self.journal.add_row(row)
        check = Adw.ActionRow(
            title=t("Vérifier le journal"),
            subtitle=t("Cherche une ligne changée ou retirée"),
        )
        self.journal_check = Gtk.Button(label=t("Vérifier"), valign=Gtk.Align.CENTER)
        self.journal_check.connect("clicked", self._on_journal_check)
        check.add_suffix(self.journal_check)
        group.add(check)
        delete = Adw.ActionRow(
            title=t("Supprimer le journal"),
            subtitle=t("Le nouveau commencera par noter cette suppression"),
        )
        button = Gtk.Button(label=t("Supprimer…"), valign=Gtk.Align.CENTER)
        button.connect("clicked", self._on_journal_delete)
        delete.add_suffix(button)
        group.add(delete)
        return group

    @staticmethod
    def _choice(title: str, choices: list, chosen: int):
        """`choices` : valeur et texte. Garde aussi une valeur écrite à la main."""
        if chosen not in [value for value, _ in choices]:
            choices = [*choices, (chosen, str(chosen))]
        row = Adw.ComboRow(
            title=title, model=Gtk.StringList.new([text for _, text in choices])
        )
        values = [value for value, _ in choices]
        row.set_selected(values.index(chosen))
        return row, values

    def _journal_values(self) -> dict:
        found = {
            "journal_enabled": self.journal.get_enable_expansion(),
            "journal_days": self._days[self.journal_days.get_selected()],
            "journal_size": self._sizes[self.journal_size.get_selected()],
        }
        detailed = self.journal_detailed.get_active()
        if detailed != self._detailed:  # sinon, l'heure de fin ne bouge pas
            self._detailed = detailed
            self._until = time.time() + DETAILED if detailed else 0.0
        if self._until is not None:
            found["journal_detailed_until"] = self._until
        return found

    def _on_journal_check(self, _button) -> None:
        self.journal_check.set_sensitive(False)

        def check() -> str:
            report = self._journal.check()
            if not report.problems:
                return t("Journal intact : {n} entrées.", n=report.entries)
            first = report.problems[0]
            return t(
                "Attention, {n} anomalie(s). La première : {file}, ligne {line}.",
                n=len(report.problems),
                file=first.file,
                line=first.line,
            )

        self._background(check, "")

    def _on_journal_delete(self, _button) -> None:
        dialog = Adw.AlertDialog(
            heading=t("Supprimer le journal ?"),
            body=t("Un audit ne pourra plus voir ce qui s'est passé avant."),
        )
        dialog.add_response("keep", t("Annuler"))
        dialog.add_response("delete", t("Supprimer"))
        dialog.set_default_response("keep")
        dialog.set_close_response("keep")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)

        def answered(_dialog, response: str) -> None:
            if response == "delete":
                self._background(self._journal.delete, t("Journal supprimé."))

        dialog.connect("response", answered)
        dialog.present(self)
        self.dialog = dialog

    # Lecture à voix haute

    def _reading_group(self, current: settings.Settings) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(
            title=t("Lecture à voix haute"),
            description=t(
                "Facultative. Un haut-parleur apparaît sous chaque réponse de la "
                "barre. Avec la voix de ta machine, le texte n'en sort pas."
            ),
        )
        self.reading = Adw.ExpanderRow(
            title=t("Lire les réponses à voix haute"),
            show_enable_switch=True,
            enable_expansion=current.speech_enabled,
            expanded=current.speech_enabled,
        )
        group.add(self.reading)
        self.reading_auto = Adw.SwitchRow(
            title=t("Lire chaque réponse sans attendre un clic"),
            active=current.speech_auto,
        )
        self._tongues = ["", *voice.LANGUAGES]
        self.reading_language = Adw.ComboRow(
            title=t("Langue lue"),
            model=Gtk.StringList.new([t("Celle de Michel"), *voice.LANGUAGES.values()]),
            use_markup=False,
        )
        if current.speech_language in self._tongues:
            place = self._tongues.index(current.speech_language)
            self.reading_language.set_selected(place)
        self.reading_speed = Adw.ComboRow(
            title=t("Vitesse"),
            model=Gtk.StringList.new(
                [t("Lente"), t("Normale"), t("Rapide"), t("Très rapide")]
            ),
        )
        near = min(SPEEDS, key=lambda speed: abs(speed - current.speech_speed))
        self.reading_speed.set_selected(SPEEDS.index(near))
        self.reading_online = Adw.SwitchRow(
            title=t("Utiliser un service au lieu de la voix de ta machine"),
            subtitle=t("Souvent plus naturel, mais le texte lui est envoyé"),
            active=current.speech_online,
        )
        self._voices = ["", *filter(None, [current.speech_voice])]
        self.reading_voice = Adw.ComboRow(title=t("Voix"), use_markup=False)
        self._show_voices(self._voices, current.speech_voice)
        self.reading_provider = Adw.ComboRow(title=t("Fournisseur"), use_markup=False)
        self.reading_url = Adw.EntryRow(
            title=t("Adresse (compatible OpenAI)"), text=current.speech_url
        )
        self.reading_key = Adw.PasswordEntryRow(
            title=t("Nouvelle clé API (inutile pour un service local)")
        )
        self.reading_model = Adw.EntryRow(
            title=t("Modèle qui parle"), text=current.speech_model
        )
        self.reading_tone = Adw.EntryRow(title=t("Voix"), text=current.speech_tone)
        self.reading_buttons = []
        for row, find in (
            (self.reading_model, self._reader.models),
            (self.reading_tone, self._reader.tones),
        ):
            button = Gtk.Button(label=t("Choisir…"), valign=Gtk.Align.CENTER)
            button.connect("clicked", self._on_find, row, find)
            row.add_suffix(button)
            self.reading_buttons.append(button)
        stored = Adw.ActionRow(
            title=t("Stockage de la clé"), subtitle=t(system().key_place)
        )
        delete = Gtk.Button(label=t("Supprimer"), valign=Gtk.Align.CENTER)
        delete.connect("clicked", self._on_delete, SPEECH_KEY)
        stored.add_suffix(delete)
        check = Adw.ActionRow(
            title=t("Écouter un essai"), subtitle=t("Une courte phrase de Michel")
        )
        self.reading_test = Gtk.Button(label=t("Tester"), valign=Gtk.Align.CENTER)
        self.reading_test.connect("clicked", self._on_reading_test)
        check.add_suffix(self.reading_test)
        service = (
            self.reading_provider,
            self.reading_key,
            self.reading_model,
            self.reading_tone,
            stored,
        )
        for row in (
            self.reading_auto,
            self.reading_language,
            self.reading_speed,
            self.reading_online,
            self.reading_voice,
            self.reading_provider,
            self.reading_url,
            *service[1:],
            check,
        ):
            self.reading.add_row(row)
        sync = GObject.BindingFlags.SYNC_CREATE
        for row in service:
            self.reading_online.bind_property("active", row, "visible", sync)
        self.reading_online.bind_property(
            "active",
            self.reading_voice,
            "visible",
            sync | GObject.BindingFlags.INVERT_BOOLEAN,
        )
        show = self._offer(
            self.reading_provider,
            providers.SPEAKING,
            self.reading_url,
            self.reading_key,
            (self.reading_model, self.reading_tone),
            self.reading_online.get_active,
        )
        self.reading_online.connect("notify::active", show)
        self.reading_language.connect("notify::selected", self._find_voices)
        self.reading.connect("notify::enable-expansion", self._find_voices)
        self._find_voices()
        return group

    def _show_voices(self, names: list[str], chosen: str) -> None:
        self._voices = names
        shown = [t("Celle du système"), *names[1:]]
        self.reading_voice.set_model(Gtk.StringList.new(shown))
        self.reading_voice.set_selected(names.index(chosen) if chosen in names else 0)

    def _find_voices(self, *_args) -> None:
        """Demande à la machine ses voix pour cette langue, hors du fil GTK."""
        if not self.reading.get_enable_expansion():
            return
        code = self._tongues[self.reading_language.get_selected()]
        wanted = speech_language(replace(settings.load(), speech_language=code))

        def work() -> None:
            try:
                names, problem = local_voices(wanted), ""
            except OSError as error:
                names, problem = [], str(error)
            GLib.idle_add(found, names, problem)

        def found(names: list[str], problem: str) -> None:
            if code != self._tongues[self.reading_language.get_selected()]:
                return  # une autre langue a été choisie entre-temps
            if not names and not problem:
                problem = t("aucune voix pour cette langue")
            self.reading_voice.set_subtitle(clean(problem))
            chosen = self._voices[self.reading_voice.get_selected()]
            self._show_voices(["", *names], chosen)

        threading.Thread(target=work, daemon=True).start()

    def _on_find(self, _button, row: Adw.EntryRow, find) -> None:
        for button in self.reading_buttons:
            button.set_sensitive(False)
        self._target = row
        self.save(find)

    def _on_reading_test(self, _button) -> None:
        self.reading_test.set_sensitive(False)
        self.save(lambda: self._reader.test() or t("Lecture terminée."))

    @staticmethod
    def _offer(row, among, url, key, details, wanted=lambda: True):
        """Remplit la liste des fournisseurs. L'adresse reste celle de `url`."""
        names = [p.name for p in among]
        row.set_model(Gtk.StringList.new([*names, t("Autre adresse")]))
        known = providers.find(url.get_text(), among)
        row.set_selected(among.index(known) if known else len(among))
        row.set_subtitle_lines(0)
        kept: dict[str, list[str]] = {}

        def show(*_args) -> None:
            place = row.get_selected()
            other = place >= len(among)
            url.set_visible(other and wanted())
            row.set_subtitle(
                t("Compatible avec le format d'OpenAI") if other else among[place].about
            )

        def chosen(*_args) -> None:
            place = row.get_selected()
            if place < len(among):
                kept[url.get_text()] = [detail.get_text() for detail in details]
                url.set_text(among[place].address)
                # Une clé pas encore enregistrée était pour le fournisseur précédent.
                key.set_text("")
                texts = kept.get(url.get_text(), [""] * len(details))
                for detail, text in zip(details, texts, strict=True):
                    detail.set_text(text)
            show()

        row.connect("notify::selected", chosen)
        show()
        return show

    def _on_voice_test(self, _button) -> None:
        self.voice_test.set_sensitive(False)
        self.save(lambda: self._speech.test() or t("Connexion réussie."))

    # Icône

    def _icon_row(self, chosen: str, data_dir: Path) -> Adw.PreferencesRow:
        self._data_dir = data_dir
        self._icon = chosen if chosen in icon.ICONS else ""
        self.icons: dict[str, Gtk.ToggleButton] = {}
        choices = Adw.WrapBox(child_spacing=6, line_spacing=6)
        for name, title in icon.ICONS.items():
            button = Gtk.ToggleButton(
                child=Gtk.Box(
                    halign=Gtk.Align.CENTER,
                    valign=Gtk.Align.CENTER,
                    css_classes=["orb"],
                ),
                tooltip_text=t(title),
                valign=Gtk.Align.CENTER,
                css_classes=["flat", "circular", "icon-choice"],
            )
            button.update_property([Gtk.AccessibleProperty.LABEL], [t(title)])
            button.set_group(self.icons.get(""))
            icon.fill(button.get_child(), name, data_dir)
            self.icons[name] = button
            choices.append(button)
        browse = Gtk.Button(label=t("Choisir une image…"), valign=Gtk.Align.CENTER)
        browse.connect("clicked", self._browse)
        choices.append(browse)

        missing = icon.picture(icon.OWN, data_dir) is None
        self.icons[icon.OWN].set_visible(not missing)
        self.icon_problem = Gtk.Label(
            label=t("Ton image est introuvable ou abîmée : la pastille la remplace."),
            visible=missing and self._icon == icon.OWN,
            xalign=0,
            wrap=True,
            css_classes=["warning", "caption"],
        )
        if self.icon_problem.get_visible():
            self._icon = ""
        self.icons[self._icon].set_active(True)
        for name, button in self.icons.items():
            button.connect("toggled", self._icon_chosen, name)

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        content.append(Gtk.Label(label=t("Icône de Michel"), xalign=0))
        content.append(choices)
        content.append(self.icon_problem)
        return Adw.PreferencesRow(
            title=t("Icône de Michel"), child=content, activatable=False
        )

    def _show_launcher(self) -> None:
        launcher = system().launcher
        self.launcher.set_visible(bool(launcher and launcher.offered()))
        if not launcher:
            return
        present = launcher.installed()
        self.launch_button.set_label(t("Retirer") if present else t("Ajouter"))
        self.launcher.set_subtitle(t(launcher.PRESENT if present else launcher.ABSENT))

    def _toggle_launcher(self, _button) -> None:
        launcher = system().launcher
        try:
            if launcher.installed():
                launcher.remove()
            else:
                launcher.add(icon.file(self._icon, self._data_dir))
        except OSError as error:
            self._toast(t("Échec : {error}", error=error))
        self._show_launcher()

    def _show_startup(self) -> None:
        startup = system().startup
        self.startup.set_visible(startup is not None)
        if startup:
            self.startup.set_subtitle(t(startup.ABOUT))
            present = startup.installed()
            self.startup_button.set_label(t("Retirer") if present else t("Ajouter"))

    def _toggle_startup(self, _button) -> None:
        startup = system().startup
        try:
            if startup.installed():
                startup.uninstall()
            else:
                startup.install()
        except (OSError, subprocess.SubprocessError) as error:
            self._toast(t("Échec : {error}", error=error))
        self._show_startup()

    def _icon_chosen(self, button: Gtk.ToggleButton, name: str) -> None:
        if button.get_active():
            self._icon = name
            self.icon_problem.set_visible(False)

    def _browse(self, _button) -> None:
        def done(dialog, result):
            try:
                file = dialog.open_finish(result)
            except GLib.Error:  # fermé sans choisir
                return
            self.use_image(file.get_path())

        images = Gtk.FileFilter(name=t("Images PNG, JPEG ou SVG"))
        for kind in ("image/png", "image/jpeg", "image/svg+xml"):
            images.add_mime_type(kind)
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(images)
        dialog = Gtk.FileDialog(title=t("Icône de Michel"), filters=filters)
        dialog.open(self.get_root(), None, done)

    def use_image(self, path: str | None) -> None:
        try:
            if not path:
                raise icon.Refused(t("ce n'est pas un fichier"))
            icon.adopt(Path(path), self._data_dir)
        except icon.Refused as error:
            self._toast(t("Image refusée : {reason}.", reason=error))
            return
        own = self.icons[icon.OWN]
        icon.fill(own.get_child(), icon.OWN, self._data_dir)
        own.set_visible(True)
        own.set_active(True)

    def _language_chosen(self, *_args) -> None:
        self.save()
        # Plus tard : le menu qui vient de servir doit d'abord se refermer.
        GLib.idle_add(self._on_language)

    def _prompt(self, page, title, description, value, default) -> Gtk.TextBuffer:
        group = Adw.PreferencesGroup(title=title, description=description)
        reset = Gtk.Button(label=t("Par défaut"), valign=Gtk.Align.CENTER)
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

    def ask_key(self) -> None:
        """Place le curseur sur le fournisseur, juste au-dessus de la clé."""
        self.provider.grab_focus()
        self._toast(t("Choisis un fournisseur, colle ta clé, puis choisis un modèle."))

    # Choix du modèle

    def propose_models(self) -> None:
        if self.choose.get_sensitive():
            self.choose.set_sensitive(False)
            self._target = self.model
            self.save(self._brain.models)

    def propose_voices(self) -> None:
        self.voice_choose.set_sensitive(False)
        self._target = self.voice_model
        self.save(self._speech.models)

    def _show_models(self, models: list[Model]) -> None:
        target = self._target
        self.search = Gtk.SearchEntry(
            placeholder_text=t("Filtrer"),
            margin_top=6,
            margin_bottom=6,
            margin_start=12,
            margin_end=12,
        )
        self.models = Gtk.ListBox(
            css_classes=["boxed-list"],
            selection_mode=Gtk.SelectionMode.NONE,
            valign=Gtk.Align.START,
            margin_top=6,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        for model in models:
            row = Adw.ActionRow(use_markup=False, activatable=True, subtitle_lines=0)
            row.set_title(clean(model.name))
            about = [text for text in (model.facts, model.description) if text]
            row.set_subtitle(clean("\n".join(about)))
            if model.name == target.get_text().strip():
                row.add_suffix(Gtk.Image(icon_name="object-select-symbolic"))
            self.models.append(row)

        def matches(row):
            model = models[row.get_index()]
            text = f"{model.name} {model.facts} {model.description}"
            return self.search.get_text().casefold() in text.casefold()

        self.models.set_filter_func(matches)
        self.search.connect(
            "search-changed", lambda *_: self.models.invalidate_filter()
        )

        def chosen(_listbox, row):
            model = models[row.get_index()]
            if target is self.model and self._first_model:
                self.enabled.set_active(True)  # premier modèle : l'IA est prête
            if model.name != target.get_text():
                target.set_text(model.name)
            if model.price and target is self.model:
                self._set_price(model.price)
            self.pop_subpage()

        self.models.connect("row-activated", chosen)
        view = Adw.ToolbarView(
            content=Gtk.ScrolledWindow(child=Adw.Clamp(child=self.models))
        )
        view.add_top_bar(Adw.HeaderBar())
        view.add_top_bar(self.search)
        tones = system().speaks and target is self.reading_tone
        title = t("Choisir une voix") if tones else t("Choisir un modèle")
        self.push_subpage(Adw.NavigationPage(title=title, child=view))

    def _set_price(self, price: tuple[float, float] | None) -> None:
        sent, received = price or (0.0, 0.0)
        self.sent.set_text(_price_text(sent))
        self.received.set_text(_price_text(received))

    def values(self) -> settings.Settings:
        def text(buffer, default):
            value = buffer.get_text(*buffer.get_bounds(), False).strip()
            return self._defaults.get(value, value) or default

        return replace(
            settings.load(),
            enabled=self.enabled.get_active(),
            base_url=self.url.get_text().strip() or settings.OPENAI_URL,
            model=self.model.get_text().strip(),
            vision_model=self.vision.get_text().strip(),
            analysis_prompt=text(self.analysis, settings.ANALYSIS_PROMPT),
            chat_prompt=text(self.chat, settings.CHAT_PROMPT),
            price_sent=settings.read_price(self.sent.get_text()),
            price_received=settings.read_price(self.received.get_text()),
            keep_chats=self.keep.get_active(),
            clipboard=list(settings.CLIPBOARD)[self.copies.get_selected()],
            watch_processes=self.watch.get_active(),
            watch_downloads=self.downloads.get_active(),
            language=self._codes[self.language.get_selected()],
            icon=self._icon,
            voice_enabled=self.voice.get_enable_expansion(),
            voice_same=self.voice_same.get_active(),
            voice_url=self.voice_url.get_text().strip(),
            voice_model=self.voice_model.get_text().strip(),
            voice_language=self._spoken[self.voice_language.get_selected()],
            **self._reading_values(),
            **self._journal_values(),
        )

    def _reading_values(self) -> dict:
        if not system().speaks:
            return {}
        return {
            "speech_enabled": self.reading.get_enable_expansion(),
            "speech_auto": self.reading_auto.get_active(),
            "speech_language": self._tongues[self.reading_language.get_selected()],
            "speech_speed": SPEEDS[self.reading_speed.get_selected()],
            "speech_online": self.reading_online.get_active(),
            "speech_voice": self._voices[self.reading_voice.get_selected()],
            "speech_url": self.reading_url.get_text().strip(),
            "speech_model": self.reading_model.get_text().strip(),
            "speech_tone": self.reading_tone.get_text().strip(),
        }

    def save(self, then=None) -> None:
        """Enregistre, puis lance `then` hors du fil GTK."""
        keys = {}
        rows = [(self.key, AI_KEY), (self.voice_key, VOICE_KEY)]
        if system().speaks:
            rows.append((self.reading_key, SPEECH_KEY))
        for row, name in rows:
            if key := row.get_text().strip():
                keys[name] = key
            row.set_text("")

        values = self.values()

        def work():
            for name, key in keys.items():
                self._keys.store(name, values, key)
            return then() if then else None

        try:
            settings.save(values)
        except OSError as error:
            self._ready()
            self._toast(t("Réglages non enregistrés : {error}", error=error))
            return
        if keys or then:
            self._background(work, t("Clé enregistrée.") if keys and not then else "")

    def _on_test(self, _button) -> None:
        self.test_button.set_sensitive(False)
        self.save(lambda: self._brain.test() and t("Connexion réussie."))

    def _on_delete(self, _button, name: str) -> None:
        values = self.values()
        self._background(lambda: self._keys.delete(name, values), t("Clé supprimée."))

    def _background(self, work, message: str) -> None:
        def target():
            try:
                result = work()
            except Exception as error:  # affiché tel quel à l'utilisateur
                result = t("Échec : {error}", error=error)
            GLib.idle_add(finish, result)

        def finish(result):
            self._ready()
            if isinstance(result, list):
                self._show_models(result)
            else:
                text = message if result is None else result
                self._toast(text or t("Réponse vide du service."))

        threading.Thread(target=target, daemon=True).start()

    def _ready(self) -> None:
        self.test_button.set_sensitive(True)
        self.voice_test.set_sensitive(True)
        self.choose.set_sensitive(True)
        self.voice_choose.set_sensitive(True)
        self.journal_check.set_sensitive(True)
        if system().speaks:
            for button in (self.reading_test, *self.reading_buttons):
                button.set_sensitive(True)

    def _toast(self, text: str) -> None:
        toast = Adw.Toast(use_markup=False)
        toast.set_title(clean(text))
        self.add_toast(toast)
