"""Le micro, par GStreamer. Le son reste en mémoire, jamais dans un fichier."""

from collections.abc import Callable

import gi

from michel.i18n import t

RATE = 16_000
MAX_BYTES = 65 * RATE * 2  # au cas où personne ne l'arrêterait
_PACKAGES = "gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good"
_SOURCE = "pulsesrc client-name=Michel"
_PIPELINE = (
    "{source} name=source ! audioconvert ! audioresample "
    f"! audio/x-raw,format=S16LE,rate={RATE},channels=1 "
    "! appsink name=sink emit-signals=true sync=false"
)


def _missing() -> OSError:
    return OSError(t("il manque des paquets pour le micro : {names}", names=_PACKAGES))


class Microphone:
    """S'ouvre à la création, et se ferme avec `close`, toujours."""

    def __init__(self, failed: Callable[[str], None], source: str = _SOURCE):
        """`failed` reçoit une erreur arrivée plus tard, dans le fil GTK."""
        try:
            gi.require_version("Gst", "1.0")
            from gi.repository import GLib, Gst
        except (ImportError, ValueError) as error:
            raise _missing() from error
        self._gst, self._glib = Gst, GLib
        self._failed = failed
        self._data = bytearray()
        self._open = True
        Gst.init(None)
        try:
            self._pipeline = Gst.parse_launch(_PIPELINE.format(source=source))
        except GLib.Error as error:
            raise _missing() from error
        self._source = self._pipeline.get_by_name("source")
        self._pipeline.get_by_name("sink").connect("new-sample", self._sample)
        self._bus = self._pipeline.get_bus()
        self._bus.add_signal_watch()
        self._bus.connect("message::error", self._error)
        if self._pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            self.close()
            raise OSError(t("micro introuvable, ou accès refusé"))

    def _sample(self, sink):
        """Appelé dans le fil de GStreamer."""
        buffer = sink.emit("pull-sample").get_buffer()
        if not self._data and self._listens_to_speakers():
            self._glib.idle_add(self._stop, t("aucun micro n'est branché"))
            return self._gst.FlowReturn.EOS
        if len(self._data) < MAX_BYTES:
            self._data += buffer.extract_dup(0, buffer.get_size())
        return self._gst.FlowReturn.OK

    def _listens_to_speakers(self) -> bool:
        """Sans micro, le système peut proposer ce que jouent les haut-parleurs."""
        if not self._source.find_property("current-device"):
            return False
        name = self._source.get_property("current-device") or ""
        return name.endswith(".monitor")

    def _error(self, _bus, _message) -> None:
        self._stop(t("micro introuvable, ou accès refusé"))

    def _stop(self, reason: str) -> None:
        if self._open:
            self.close()
            self._failed(reason)

    def close(self) -> bytes:
        """Coupe le micro et rend le son : 16 bits, une voie, `RATE` par seconde."""
        if self._open:
            self._open = False
            self._bus.remove_signal_watch()
            self._pipeline.set_state(self._gst.State.NULL)
        data, self._data = bytes(self._data), bytearray()
        return data
