# Stock USB application and public Audio API: scoped recovery

The selected profile contains 1434 original entries. This increment supplies
ordinary C for USB application 02043408 and seven Audio control procedures
(020882A4, 0208897E, 0208A120, 0208A8AA, 0208A916, 0208AA30, 0208AAC2),
covering 432 original instructions. The earlier DriverSetVolume provider is
reused. This is not a complete USB, Audio, or whole-system C acceptance.

The actual Audio table root at 0200020C points to the original 30-word table
at 02000234. Exact fields CloseAll +8, GetStatus +44 and SetVolume +64 now
refer to their linked C providers. RT_Audio.h is a genuine additional header
from the already pinned SDK commit 38dd15f810dc69e12d754aa4d40480650dc20b5e;
the existing 22 pinned headers are unchanged. Public BOOL is signed short and
AUDIOSTATUS is 24 bytes. Private codec Status uses a separate 68-byte local
output, and its ignored result does not establish the supplier's return ABI.

R4 fixes a private raw-register ABI detail: original ControlDelay starts by
truncating R6 to unsigned16. Its C entry accepts unsigned raw_units and makes
that conversion explicitly inside the function; a narrow formal parameter
alone lets the pinned compiler incorrectly assume the incoming high bits
are already zero. No fixed compiler binary or input pin is replaced.
The C delay preserves bounded loop behavior; exact physical timing is open.

The tests distinguish separate domains:

- test_audio_control_actual.py supplies quiescent component records and real
  heap allocations. It does not claim records produced by AudioOpen, active
  codec suppliers, AudioTask cooperation, or physical audio behavior.
- test_audio_api_actual.py compiles a genuine SDK macro consumer and loads
  three complete original, main and moved kernel images. It reads the real
  API root and never binds C implementation addresses or patches API cells.
- test_stock_usb_application_actual.py creates the real GUI/window/heap and
  uses real ROS sys_ini/vcre/sta/sus/rsm APIs to produce Task3 metadata while
  dispatch remains deferred by the real bootstrap state. Allocation failure
  returns and preserves the original disabled standby/alarm quirk. Normal
  close stops before the unselected 02068582 font/PEN reload body. That is an
  explicit open entry, not a complete successful exit. Task3's actual entry
  is guarded, and no physical IRQ is accepted in this scoped domain.

The old machine code remains in the image for unrecovered functions, so the
image is not a completed C system. Active codec callbacks, the actual audio
worker's flag progress, normal font/PEN reload with real files, Task3 runtime
cooperation and the full USB host session still require separate acceptance.
No physical machine or original NAND input is written by these tests.
