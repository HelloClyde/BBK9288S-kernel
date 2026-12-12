"""Only actual body-entry/lifetime observers; no synthetic returns."""
from gui_fillbox_trace import CopyRemote, CopyGuest
from test_c_recovery import STOP
NEW = ('native_gui_FillBoxWithBitmap', 'native_gui_gal_BytesPerPixel', 'native_gui_gal_PutBox', 'native_gui_gal_PutBoxMask', 'native_gui_gal_ScaleBox', 'native_gui_bitmap_Scale', 'native_gui_fb2_PutBox', 'native_gui_fb2_PutBoxMask')

class BitmapRemote(CopyRemote):

    def __init__(self, remote, lookup, frame, prior=()):
        self.prior = set(prior) - {STOP}
        self.borrowed = set()
        try:
            super().__init__(remote, lookup, frame)
            for name in NEW + ('native_gui_button_DrawContent',):
                self.positive[lookup[name]] = name
                self.add(lookup[name])
        except BaseException:
            for at in tuple(getattr(self, 'owned', set())):
                self.unown(at)
            raise

    def add(self, at):
        if at in self.prior and at not in self.external:
            self.owned.add(at)
            self.borrowed.add(at)
        else:
            super().add(at)

    def unown(self, at):
        if at in self.borrowed:
            self.owned.discard(at)
        else:
            super().unown(at)

class BitmapGuest(CopyGuest):

    def __init__(self, g, lookup, frame, prior=()):
        self.remote = BitmapRemote(g.remote, lookup, frame, prior)
        self.void_entries = set(getattr(g, 'void_entries', set()))
