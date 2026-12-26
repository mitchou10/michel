"""Joue un son gardé en mémoire, par GStreamer."""

import gi

from michel.i18n import t

_PACKAGES = "gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good"
_PIPELINE = (
    "giostreamsrc name=source ! wavparse ! audioconvert ! audioresample ! {sink}"
)


def _missing() -> OSError:
    return OSError(t("il manque des paquets pour le son : {names}", names=_PACKAGES))


class Player:
    """Un son. `play` attend la fin, `stop` l'arrête depuis un autre fil."""

    def __init__(self, sink: str = "autoaudiosink"):
        self._sink = sink
        self._stopped = False

    def play(self, sound: bytes) -> None:
        """`sound` : au format WAV."""
        try:
            gi.require_version("Gst", "1.0")
            from gi.repository import Gio, GLib, Gst
        except (ImportError, ValueError) as error:
            raise _missing() from error
        Gst.init(None)
        try:
            pipeline = Gst.parse_launch(_PIPELINE.format(sink=self._sink))
        except GLib.Error as error:
            raise _missing() from error
        stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(sound))
        pipeline.get_by_name("source").set_property("stream", stream)
        over = Gst.MessageType.EOS | Gst.MessageType.ERROR
        pipeline.set_state(Gst.State.PLAYING)
        try:
            message = None
            while not message and not self._stopped:
                message = pipeline.get_bus().timed_pop_filtered(50 * Gst.MSECOND, over)
            if message and message.type == Gst.MessageType.ERROR:
                raise OSError(t("je n'arrive pas à jouer ce son"))
        finally:
            pipeline.set_state(Gst.State.NULL)

    def stop(self) -> None:
        self._stopped = True
