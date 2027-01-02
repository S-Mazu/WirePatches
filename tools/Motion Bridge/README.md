# Motion Bridge

Motion Bridge is a tool: it reads a 2D lidar (LDROBOT STL-27L or STL-19P) and sends patches a Spout texture, 30 times per second, that says where in a defined area something is and where something moves. In Arena the texture is a clip, and a patch sits on that clip as a clip effect.

Last updated: 2027-01-02

## Purpose

Makes projections react to motion in the room. The bridge learns the empty room and treats everything closer than the room as foreground. It maps the foreground onto the **area**, a free polygon in the room; one edge of the area is the **base line**, row 0 of the texture: along it (`x`) and away from it into the area (`depth`). Patches get one thing: the **field**, a grid over the area, as a texture. *Occupancy* says where something is, *motion* says where the occupancy changes, so standing still fades out, *visibility* says where a sensor sees at all: behind a body and behind a barrier lies shadow, where occupancy 0 means "unknown", not "empty". The field knows nothing about people: an arm, a group or a running child all just change cells.

The bridge interprets nothing for a patch: what a value means in the picture is up to the patch.

Everything happens in one room map seen from above, in metres. Several sensor positions (several sensors, or one sensor moved around) are aligned in this map; the area with its base line, exclusions and barriers are drawn into it with the mouse and can be edited afterwards. Rooms and areas of any size and shape work: nothing assumes a rectangle. Patches only receive the normalized texture, so they work on any surface and with any sensor that delivers it.

Patches using it: [Motion Bridge - Autumn Wind](../../effects/Motion%20Bridge%20-%20Autumn%20Wind/), [Motion Bridge - Fabric Wind](../../effects/Motion%20Bridge%20-%20Fabric%20Wind/), [Motion Bridge - Fireflies](../../effects/Motion%20Bridge%20-%20Fireflies/). The example [Field Viewer](../../examples/Field%20Viewer/) shows the field as it arrives.

## How it works and why

1. **Read the lidar** (`lidar.py`): about 10 turns per second, about 2160 (STL-27L) or 500 (STL-19P) distances per turn, checked by CRC. Both models send the same packets at different baud rates; the reader listens at each rate and takes the one that delivers valid packets, so the bridge needs no setting for the model, and a sensor can be swapped on a port while the bridge runs. The reader reconnects by itself after a cable pull, so a show survives a loose plug.
2. **Learn the empty room** (`scene.py`): per position, the median distance and the noise per 0.5° direction while nobody is in the scan plane. A direction counts as "no return" when fewer than half of its own measurements returned. Everything clearly closer than this background is foreground; a point is compared with the nearest empty-room distance within ±1° around it. Why: walls, columns and furniture never count as motion, without drawing them by hand; and at the edge of a fixed object the beam hits the object in one turn and the wall behind it in the next, so measured against its own direction only, such a point flickered as foreground (4 flickering directions in 20 s in the test room before, 0 after, 2026-11-22). Why per direction's own measurements: the STL-19P measures every 0.72°, and its start angle shifts little between turns, so some 0.5° directions get 7 measurements in 50 turns and others about 50; against the average they counted as "no return", and anything there would have counted as foreground (5 % of the directions on the desk, 2026-11-30).
3. **Put all positions into one room map** (`room.py`): each position has a place and a rotation in a top view in metres; the scans are aligned automatically (`align.py`: the scan of one position is turned and moved until its walls lie on the scans of the others; a coarse search over all turns finds the placement without a starting point, ICP refines it), or by eye, by dragging, rotating and an optional reference object. Why: several sensors, or one sensor measured from several places, must describe the same room.
4. **Filter** (`room.py`): per position a near field (*Ignore closer than*, 6 cm by default), barriers (a sensor does not look through them), the area (only inside it counts) and exclusions (never inside them). Why: rooms are irregular; the person setting up decides what is relevant, not a rectangle in the code.
5. **Map onto the base line** (`room.py`, `field.py`): the area is the polygon that counts, one of its edges the base line. The field is the smallest rectangle aligned with the base line that holds the whole area: `x` runs along the base line from the left end of the rectangle to its right end, as seen from the area looking at the base line; `depth` from the base line to the point of the area farthest from it. Nothing of the area is cut off; parts of the rectangle outside the area stay 0. Why: the bridge does not know where and how the projection lies (a curtain, a floor); it hands over the area as it is, without distortion, and a patch turns and places it. The bridge never adapts to a patch.
6. **Field** (`field.py`): the field covers the rectangle in square cells of about *Cell size* (0.1 m): one metre is the same number of cells in both directions. The cells shrink by up to a fifth so that the rows end exactly at the far side (the row count is a multiple of 15 for the status band). Occupancy = share of a cell covered by foreground surface; motion = how fast the occupancy changes, with a threshold against sensor noise and a fade. Why: projections should react to motion, not to "people"; a field carries any motion (an arm, a group, a run) without interpreting it.
7. **Visibility** (`visibility.py`): per position and revolution, the seen region is, for each 0.5° direction, the distance up to the nearest point hit (without a return beyond the near field: nothing; only what was measured counts), at most up to the first barrier; a sensor whose turn was left out or that is lost sees nothing. A direction that got no measurement in this turn (STL-19P: a point every 0.72°, so about a third of the 0.5° directions) takes the nearer of its two neighbours; otherwise it would fall back to the empty room and let the sensor see through a body in narrow stripes. Behind lies shadow. Several positions add up. A field cell counts as seen when its centre lies in a seen region. Why: a lidar sees only the first surface of each ray; the person setting up must see where the shadows are (a further sensor belongs there), and a patch must be able to tell "empty" from "not seen".
8. **Send** (`field.py`, `spout_out.py`): the field is rendered as an RGBA image and shared as a Spout texture 30 times per second; motion fades between measurements, so the frames are smooth. A status band at the top counts up every frame, so a patch can tell a live field from a frozen one. Why a texture: a field is an image, and a texture is what Wire and Arena read natively. Any resolution, one frame per update, nothing to reassemble in the patch. Why not OSC: a list of numbers forces every patch to hard-wire the grid size and to rebuild the image. Why a band and not a pixel: everything that passes through Arena is resampled (clip resize, interpolation); a band of one sixteenth survives that, a single pixel does not.

9. **Watch each sensor** (`revwatch.py`, `localize.py`, `drift.py`, `roommap.py`): every turn is compared with the sensor's last 3 s (a ring buffer). Per 0.5° direction the buffer gives a mean, a spread (at least the datasheet's standard deviation for that distance) and a share of returns; a point within 2.5 spreads of its direction or of a neighbour within the sensor's angle error (1°, datasheet) is the same, a direction without a return is the same only where the buffer had none. A turn of which half or more differs is left out: covered, fallen, carried away. No turn accepted for 3 s: the sensor is lost and left out. Every accepted turn is placed in the room map (likelihood field: each point scored by a bell curve around the nearest wall, its width the datasheet's scatter at that distance; the map's distances interpolated between cells). The offsets over the last 3 s, when steady, give a move: corrected (with *Auto-correct*, else reported with *Correct*) from a turn of the sensor's angle step or a shift of 1 mm, when it is 2.5 standard errors from zero. A sensor whose live fit falls below half of its normal fit (the fit of its empty-room measurement where it stands, then a slow mean as in Augmented MCL) is lost too. A lost sensor that sees something steady again for 3 s is searched in the whole room map; found with at least half of its normal fit, and with no other place scoring more than 80 % of it (Lowe's ratio test), it is followed from there and back in the field once 3 s of turns fitted there (its empty room read from the map, or moved with it when it is near its old place; the measured one on disk is kept). Read from the map, a ray of its empty room ends at the first cell not known to be free; space the sensors see through during the show is carved free (free-space carving, as change detection against a map does it), so its empty room grows as it sees: foreground is what lies in space known to be free, unknown space is not decided until a ray has passed there. Corrections use the effective number of samples of the last 3 s, since successive turns are not independent. The room map itself stays as measured; what stays changed for 10 s (a box, a chair) goes into a change layer beside it, written only by sensors that fit. Known weakness: sensors are also located on this layer, so a sensor at rest can creep (#180, see Known issues). Why: the room is never empty or clean, sensors get bumped, covered and moved during a show, and every threshold comes from the sensors' datasheets, a published method (Stauffer and Grimson's 2.5 sigma; Thrun, Burgard and Fox's likelihood field and Augmented MCL; Olson's correlative scan matching; long-term mapping with a fixed base map) or a choice of the user (3 s, 50 %, 10 s, 6 cm), not from trial.

Foreground blobs are also merged into *objects* (`scene.py`) for the window (*Foreground points*). Patches do not get them; a tracker in fixed slots was tried and dropped, it is the wrong model for dancing.

## Status (2027-01-02)

Two resting sensors in a new room, show machine, 2027-01-02 (STL-27L and STL-19P on cardboard boxes about 23 cm apart, about 70 % of the directions closer than 1 m):
- **Known weakness: sensors at rest creep** (#180). With *Auto-correct* the bridge moved one sensor by about 20 mm and the other by about 14 mm in about 3 minutes; raw scans over 90 s show that both stood still within about 0.1 mm. What happens over hours is not known.
- Reading, 33 s: about 320 turns each, 0 CRC errors, 0 dropouts.
- Measuring and aligning: 99 % and 100 % of the directions covered; the second sensor was aligned automatically, 82 % of its view shared, shared walls 9 mm apart.
- Arena: the Spout clip arrives (62 × 48), the status band counts, and Fabric Wind with *Show Field* shows the field. Nothing moved in this test.
- Load over about 4 minutes: about 110 % of one processor core, about 156 MB of memory, no dropouts.
- Not tested in this version: a long run (stopped after about 4 minutes), the reaction to motion in Arena, and everything that needs sensors to be moved: covered, pushed, laid down, carried to another place, someone standing right in front.

Second sensor model, STL-19P, tested on the show machine on 2026-11-30 (sensors on the desk, not mounted in a room):
- Wiring checked against the datasheets (see Hardware) and by tracing the wires on a photo; then both sensors ran, one after the other, on the same CP2102 adapter with the same cable.
- Reading, 30 s each: STL-27L 9.93 turns/s, about 2170 points per turn, 0 CRC errors; STL-19P 9.93 turns/s, about 504 points per turn (one every 0.71°), 0 CRC errors, 98 % of the points with a return. The STL-19P packets are the same as the STL-27L's (47 bytes, same CRC), at 230400 baud.
- In the bridge: the status shows `STL-19P running, 0 CRC errors`, 9.9 rev/s, 495 points/rev, all green; *Find sensor* lists `COM19  STL-19P, 10 turns/s` after 3 s; the empty room learned from 50 turns covers 98 % (before the fix in "How it works", step 2: 95 %).
- Swapping the sensor while the bridge runs (cable moved from the STL-19P to the STL-27L): the reader logged "no valid STL-19P data", listened at both baud rates while the motor started and took up the STL-27L 7 s after the swap.
- The LDROBOT board that came with the STL-19P (`LD_CONTROL_SPEED_BOARD_V1.0`, micro-USB, push button) is a CP2102 USB adapter too. At the first try Windows saw no device on it (cause unknown); later it appeared as a second CP210x port and reads the STL-19P like the red adapter.
- Both sensors at the same time, each on its own adapter, 20 cm apart at the same height, facing the same way: 30 s each alone and together. Together nothing changed: 0 CRC errors, the same turns/s, valid share and noise per direction; stray points 1.13 % vs 1.09 % (STL-19P) and 0.60 % vs 0.43 % (STL-27L), within the scatter between runs.
- Sensor identity: both adapters report the same serial number (`0001`), and Windows numbers them in the order they are plugged in. Replugged in reverse order, the STL-27L moved from COM20 to COM19 and the STL-19P from COM19 to COM21; each position kept its sensor (it holds the USB socket), the room file was not touched and no model warning came. An older room with COM numbers was converted on loading (`position A: COM19 is now held as usb@1-3`).
- Two sensors in one room (about 0.95 m apart, the most the USB cables allowed): both learned the empty room at once (98 % coverage, 3 mm noise each). *Align automatically* placed B from three wrong starting points, and from the window, at the same spot (x 0.67 m, y 0.65 m, -115.8°) in about 6 s; 73 % of B's wall points lie within 5 cm of A's, the rest is room only B sees. Walk test, 60 s: where both sensors saw the body, their two centres lay 81 mm apart (median, 90 % below 134 mm: each sees another side of the body) and always merged into one object; in 72 turns only B saw it (shadow of A).
- Alignment check with the scans of 2026-11-30 (two sensors about 1 m apart): walls both sensors see lie 1 to 3 cm apart (median 1.3 cm at 3 to 5 m); the 65 % "fit" shown then mixed in room only one sensor sees and the clutter right next to the sensors (stands, cables, the other sensor), which each sensor sees from another side (median 8 cm apart at under 1 m). Now the 1 m around each sensor is left out and the message says what matters: 81 % of B's view shared, shared walls 1.1 cm apart. A circle drawn at the wrong place is refused (10 % fit) instead of placing the sensor wrongly.
- Setup along the work at a venue (2026-12-01, show machine, people moving in the room, so nothing was measured): the sensors were detected at start, one step open at a time, hover names a sensor, a click shows it alone with its shadows, Fireflies in Arena on the floor with *Show Field* received the field of both sensors.
- Performance (2026-12-01, show machine, venue measured and set up by the user): *Start performance* listed `2 sensors with data, room measured, area set, output reaching Arena`, hid steps 1 to 4 and the handles, showed the time in the map; *Stop performance* gave `Sensor A: ran throughout, 109 turns. Sensor B: ran throughout, 109 turns. Output reached Arena throughout.`, both in the log too. Dropouts, no data and output failures in the summary are covered by unit tests, not yet seen live.
- Moved sensors (2026-12-01, show machine, people in the room): over 60 s the untouched sensor A stayed at 0.05 degrees and 1 to 2 mm, so no false report; B, turned by hand earlier, was reported as `turned 4.9 degrees to the left` in every check (19 % of its live walls on the measured ones as it stood, 65 % after correcting). *Correct B* put it right; small shifts were followed by *Auto-correct* too, also during a performance. A turn by 90 degrees was not found (the search covered about 25 degrees); locating in the room map has replaced this method since (see "How it works", 9).
- Not tested yet: *Reset* and *Delete* from the window (covered by unit tests).

Output watch (#139), tested on the show machine on 2026-11-22 with the live sensor and Arena:
- On 2026-11-22 the output once stopped without a trace: the process ran, Arena got a black texture, the window showed frames sent and the log was empty. The cause is not known yet.
- Now the bridge checks itself: frames count only when `sendImage` reports success; a receiver in the bridge reads its own sender once per second like Arena and checks that the status band changes; an error in the engine loop is logged with its traceback and the loop goes on; a thread that dies is logged. When sending or the check fails for 2 s, the sender is released and created again (at most every 5 s). Once per minute `logs/bridge.log` gets a line with frames sent, the check, the sensor's revolutions, recreations and loop errors.
- The status line *Output* and a red line in the top left corner of the map (seen also with the settings column closed) say when nothing goes out or nothing can be read.
- Tested: the check reads the live sender (state ok, Arena receives); with sending made to fail on purpose, the map and the status turned red and the sender was recreated twice, each logged. Tried as triggers without effect: a second sender with the same name, opening a patch with a Spout `Texture In` in Wire, minimising the bridge window, triggering the Arena clip again, pulling the sensor's USB cable for about 20 s (twice; the output and the check stayed ok, the sensor connected again by itself after about 27 s, both logged: "sensor on COM19 lost", "connected"). A long run with the minute log is running to find the cause.

Tested on the show machine on 2026-11-22 with the live sensor and a moving simulated object (base line and editing, #135):
- The room `Default` with the old front was converted on load: the area edge along the front became the base line; field 3.15 × 4.85 m, cells 0.08 m, texture 39 × 64.
- In the window: *Choose base line* on another edge (field 4.90 × 4.50 m, texture 49 × 48, the 0 at the correct end, the arrow into the area), Ctrl+Z back; a corner added and deleted by double click (10 → 11 → 10 corners) and both undone, a corner dragged and the drag undone; the settings column closed and opened (strip, F2); *Foreground points* on and off; the field (red = occupied, green = moving) over the map follows the object; the texture preview shows the field with the band on top and the base line at the bottom.
- Arena 7.29 received the new texture as a Spout clip (39 × 64, band at the top, the area in blue, the object in it), like the preview.
- Edge flicker against the empty room, 20 s live, the same revolutions with both tests: directions that flicker (foreground in 2 to 60 % of the turns) 4 before, 0 after.

Tested in Arena 7.29.0 on 2026-11-17 with the live sensor, two simulated objects, the example [Field Viewer](../../examples/Field%20Viewer/) and Bulging Lines (now [Motion Bridge - Fabric Wind](../../effects/Motion%20Bridge%20-%20Fabric%20Wind/)) as clip effects on the Spout clip (composition 1920 × 1080, texture 19 × 48; setup as under "In Arena"):
- The field arrives in the patch stretched over the frame (input = render size, 1920 × 1080), pixel for pixel the same picture as the Spout clip without the patch.
- With `FLIP = True` the band arrives at the top: row 0 (the front) at the bottom, as the contract says.
- The band's counter reaches the patch at 29 steps per second.
- Bridge stopped: the patch gets a black frame of the composition size, no NaN and no frozen picture. Arena takes the sender up again by itself when the bridge restarts.
- The clip must have the texture's own size and the layer *Auto Size* must be *Stretch*; then the clip's Transform scales the field to the composition and a clip effect after the Transform gets it at full size. With the clip at composition size (1920 × 1080) the field stays small and unstretched in the middle (2026-11-16). Clip *Resize* is a one-time button, not a setting (Resolume manual, Clips). A freshly loaded Spout clip takes the texture's size by itself.
- Several clips of the same Spout source, each with its own effect settings, in different columns: each gets the field (Field Viewer and Bulging Lines measured one after the other in the same layer).
- A Wire patch loaded as a source does not receive Spout inside Arena: `Texture In` gives a black 1 × 1 image (2026-11-16).
- python.exe of the venv and Arena.exe must run on the same graphics adapter (Windows graphics settings, "high performance"); before, Arena knew the sender's size but showed no image (2026-11-16).

Tested on the show machine on 2026-11-20: visibility with the live sensor. The room map tints what the sensor sees; an object next to the sensor shaded most of the area, further objects in the room cast narrow shadow wedges, and the field image *Seen* showed the same. Unit tests cover shadows behind objects and barriers, the fan and the B channel. Not checked yet: barriers with the live sensor, several physical sensors.

Tested in Arena on 2026-11-20: the B channel in a patch. [Motion Bridge - Fabric Wind](../../effects/Motion%20Bridge%20-%20Fabric%20Wind/) holds the state of cells the sensor does not see (`Shadow Hold`); its `Show Field` showed the held shadows where the room map showed them, with the live sensor at 1920 × 1080.

Tested on the show machine on 2026-11-20: *Find sensor* (Sensor section) with nine serial ports. It found the STL-27L on COM19 (958 valid packets in 0.5 s, 10 turns/s), listed only that port, and was done in 2.5 s although four Bluetooth ports (COM11 to COM14) did not answer. With the port in use by the bridge it shows "in use" without opening it.

Tested on the show machine on 2026-11-15, before these changes:
- Reading the STL-27L: 9.9–10 turns/s, 0 CRC errors over minutes.
- Room map with one sensor: empty room, fan, barrier, areas (live sensor and simulation); room files and the takeover of the older single-sensor setup.
- Fields with the live sensor (walk test): walking gives motion 0.5 to 1 over 5 to 13 cells, still objects stay below 0.3, so the default *Motion threshold* is 0.3.

Not tested:
- Whether the clip follows when the texture size changes (another area or cell size); the clip keeps its *Width* and *Height*.
- Whether column 0 arrives at the left (needs an object at a known place).
- Other composition sizes.
- The archived Kinect tool once delivered 0 × 0 pixels during a performance, cause unknown; the status band would expose a frozen texture.
- Exclusions and barriers: corners and ends were not edited in the test of 2026-11-22 (the code is shared with the area).

Learned the hard way (2026-11-15):
- A field sent as OSC rows (one `Read OSC` with 16 instances, `Join`, `Texture from Data`) rendered correctly in Wire with a test pattern but did not react to real motion in Arena; the cause was not found. That path is replaced by the texture.
- Wire crashed or hung three times while a `.fs` with different inputs was swapped under an existing ISF node: the `.wire` keeps a copy of the shader's input list. Safe way: a fresh ISF node for a new shader, connect its image inputs first, save and reload the patch as a test. Wire also compiles an ISF shader only if images are read directly in `main()`, and reads shader pass targets flipped vertically.
- 2026-11-17: I first concluded, without measuring, that a clip effect renders only at the clip's 19 × 48 and documented a layer effect, then a Video Router construction, as the recipe. Both were impractical for a performance and the conclusion was wrong: measured, a clip effect on the Spout clip gets the field at full size. Claims about Arena are measured with the Field Viewer before they are written down.
- 2026-11-17: the first Field Viewer was written as JSON by hand and missed `Texture In` in the patch's input list; Arena then gave it a black 1 × 1 texture, which looked like a Spout problem. Patches are built in Wire.
- Working method: changes were made before they were thought through. The bridge was first built around "people" instead of motion, and a patch-specific format was proposed before the interface was defined. The field, the contract below and this README are the result of correcting that.

## Hardware

Two models work; the bridge finds out which one is on a port by itself.

| | LDROBOT **STL-27L** (also sold as WayPonDEV FHL-LD19 Plus) | LDROBOT **STL-19P** |
|---|---|---|
| Range | 0.03–25 m (black targets up to 10 m) | 0.03–12 m (black targets up to 8 m) |
| Measurements | 21600 per second: about 2160 per turn, every 0.17° | 5000 per second: about 500 per turn, every 0.72° |
| Turns | 10 per second (6 to 13) | 10 per second (6 to 13) |
| Serial | 921600 baud, 8N1, sends only | 230400 baud, 8N1, sends only |
| Power | 5 V (4.5–5.5), 290 mA, 540 mA at start | 5 V (4.5–5.5), 290 mA |

Sources: the LDROBOT datasheets (STL-27L V0.3, STL-19P), checked on 2026-11-30. Vendor wikis disagree with them in places (PWM, range); the datasheets count.

Connector: ZH 1.5 mm, 4 pins, the same on both. Seen from the front of the connector with the dome up, pin 1 is on the left. Datasheet pinout and the kit cable of the STL-27L (black, white, green, red; traced on a photo on 2026-11-30, the colours do **not** follow the usual scheme):

| Pin | Signal | Kit cable | CP2102 adapter |
|---|---|---|---|
| 1 | Tx (data out, 3.3 V) | black | RXD |
| 2 | PWM (motor speed in) | white | GND, see below |
| 3 | GND | green | GND |
| 4 | +5 V | red | +5V |

- **PWM**: both datasheets say: "When external speed control is not used, the PWM pin must be grounded." The kit cable has been used with PWM not connected (the adapter has only one GND pin); both sensors then ran at 10 turns/s. For lasting use, connect PWM to GND.
- USB adapter: CP2102 module from the STL-27L kit (`CP2102 MODULES USB TO TTL`, pins 3V3, TXD, RXD, GND, +5V). It reads both models. The cable from the STL-27L kit fits the STL-19P too.
- Each sensor needs its own adapter (or later its own ESP32) to run at the same time.

- Mount the sensor at the height that should be detected, typically 1.2 to 1.5 m on a stand, with a free view, out of reach of people.

## Requirements

- OS: Windows 11 (Spout and the signal tones need Windows; everything else is portable, then without output)
- Runtime: Python 3.13
- Packages: see `requirements.txt` (pyserial, numpy, dearpygui, SpoutGL)
- Resolume Wire 7.29 / Arena 7.29; the bridge and Arena on the same computer and the same graphics adapter (Spout)

## Files

| File | Purpose |
|---|---|
| `bridge.py` | Start here: command-line options, logging, window or `--headless` |
| `ui/` | The window: `window.py` (layout, frame loop), `view.py` (room map, handles, live points), `panel.py` (controls), `status.py` (status lines), `drafting.py` (drawing shapes with clicks), `help.py` (all help texts), `theme.py` |
| `engine.py` | Processing thread: readers per position, foreground, objects, field, texture frames, room and port management |
| `connections.py` | Where a sensor is connected: a position holds the USB socket of its adapter (`usb@1-3`), not the COM number, which can change on replugging |
| `settings.py` | Detection and field settings: defaults, limits, `settings.json`, command-line overrides |
| `field.py` | The grid over the field rectangle; occupancy, motion and visibility, and the texture with the status band |
| `visibility.py` | What each position sees (up to the first point of each ray, barriers) and which field cells are seen |
| `spout_out.py` | Spout sender around SpoutGL; counts only frames really sent, can recreate the sender; without SpoutGL the bridge runs and says so |
| `spout_check.py` | Reads the bridge's own sender like Arena once per second and checks that the status band changes |
| `port_scan.py` | *Detect sensors*: lists the serial ports with their description and finds the ones that deliver lidar packets, with the model |
| `calibration.py` | Guided measurement with countdown and tones: learn the empty room |
| `quality.py` | Scan quality statistics and the optional CSV log |
| `revwatch.py` | The ring buffer per sensor: every turn against its last 3 s; a turn of which half or more differs is left out; no accepted turn for 3 s: lost; collects what it sees meanwhile until it is steady again |
| `drift.py` | Following each sensor in the room map: the offsets of the last 3 s give a move to correct (by a click, or by *Auto-correct*); how well it fits (normal fit and Augmented MCL means), lost when it no longer fits |
| `roommap.py` | Room map: one fixed map of the venue from the empty-room scans of all positions (25 mm cells: free, occupied, unknown, and the distance to the nearest wall, interpolated), built after measuring and aligning, saved as `map.npz` with the venue; a change layer for what stays changed for 10 s; used to locate sensors and to read the empty room of a sensor found elsewhere |
| `localize.py` | Locating a sensor in the room map from its live scan (likelihood field, correlative scan matching): following it from turn to turn, and a search of the whole map for a sensor carried elsewhere |
| `performance.py` | *Start* and *Stop performance*: the check list, what is counted while it runs (dropouts, time without data, CRC errors, output, errors) and the summary |
| `align.py` | Alignment: places a position by matching its empty-room scan against the others' walls (scans as line segments, without the 1 m around each sensor; search over all turns by FFT, inside a circle if one is drawn, then ICP to the nearest wall); says how much of its view is shared and how far apart the shared walls are; keeps the current placement when it fits as well |
| `room.py` | Room map: sensor positions, reference position, circles where sensors stand, near field, area with base line and corner editing, field rectangle, exclusions, barriers, reference snap, saving, conversion of older room files |
| `scene.py` | Empty-room background (with the edge reference against flicker), foreground points, blobs, objects |
| `lidar.py` | Serial reader for the STL-27L and STL-19P (model by baud rate, packets, CRC, revolutions, reconnect) |
| `requirements.txt` | Python packages with versions |
| `tests/` | Unit tests with synthetic data (room map, field and texture, foreground at edges, empty room and visibility with the STL-19P's spacing, settings, measurements, drafting, engine steps and undo, reader and port scan with both models, positions held by USB socket with swapped COM numbers, a second sensor's position, automatic alignment in synthetic rooms with partial overlap, a symmetric room and unrelated scans) |

Created at runtime and not committed: `.venv/`, `settings.json` (detection and field settings), `rooms/<name>/` (one folder per room: `room.json` and a scan per position, `scan_<id>.npy`), `logs/` (`bridge.log` with what the bridge did and what failed, and the quality logs). On the first start an older `background.npy` and surface ends are taken over into the room `Default`. Older room files are converted when the room is loaded: before 2026-11-22 a front line, whose nearest area edge becomes the base line; before 2026-11-16 a screen, Depth Ranges and include areas (the first include area, or else the screen trapezoid, becomes the area, the screen its base line).

## Installation

1. Copy this whole folder to any location.
2. Install the CP210x driver from Silicon Labs; the adapter then appears as `Silicon Labs CP210x USB to UART Bridge (COMx)` in the Device Manager.
3. In this folder:
   ```
   py -3.13 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. Windows Settings > System > Display > Graphics: add `.venv\Scripts\python.exe` of this folder and `Arena.exe`, both set to *High performance*. Spout shares textures only between programs on the same graphics adapter; on a laptop with two adapters the Python process otherwise lands on the integrated one and Arena sees the sender's name and size but no image. Nothing to switch on in Arena or Wire: Spout sources are always listed.
5. Copy the patches that use the bridge (e.g. [Motion Bridge - Fabric Wind](../../effects/Motion%20Bridge%20-%20Fabric%20Wind/)) and, for checking, the example [Field Viewer](../../examples/Field%20Viewer/) into the Wire patches folder (`Documents/Resolume Wire/Patches/`). Set them up in Arena as under Usage, "In Arena".

## Usage

```
.venv\Scripts\python.exe bridge.py
```

The window shows the room map on the left and the settings column on the right. The thin strip between them (or F2) closes the column: during the performance the map fills the window, the bridge keeps sending. The column follows the work at a venue in five steps; only one step is open at a time. A step that is one action has a wide blue main button; what a step rarely needs is folded under *Advanced* in it. Below the steps, *Advanced and tests* holds the view options, the simulation and the detection settings. Every control explains itself when you hover over it; `(?) the view` explains the picture. F11 or the button switches fullscreen; the mouse wheel zooms the map, right-drag pans it, left-drag moves handles.

In the map, the mouse over a sensor names it (`A: STL-27L on USB 1-3 (COM19), reference`). A click on a sensor selects it and shows it alone: only its scan, its live points and what it sees, so you can judge where it stands and what it cannot see. A click on an empty spot shows all again.

1. **Sensors**: the bridge detects the sensors when it starts; *Detect sensors* does it again, e.g. after plugging one in. It listens half a second on every serial port (it only reads; nothing is sent to any device) and gives every sensor found that no position holds yet a position of its own: first a position that has neither a sensor nor a scan (as in a new venue), else a new one. The text below lists each sensor with its position, model and USB socket, e.g. `B: STL-19P on USB 1-1.2 (COM22)`. A position remembers the USB socket of its adapter, not the COM number: as long as each adapter goes back into the same socket, each position keeps its sensor. *Advanced*: *Show all ports*, the sensor of the selected position (change it when the sensors were put at other places, or `none` for a place where a sensor stood), the quality log.
2. **Venue**: pick a venue or create one (*New venue* takes over the sensors). *Reset this venue* starts it over: it forgets where the sensors stand, their measurements, where they look, the area, base line, exclusions, barriers and circles, and keeps which sensor is plugged in where. *Delete this venue* removes it. Both ask for a second click.
3. **Measure room**: set the countdown, click *Measure room, then leave it*, leave the scan planes of all sensors before the first tone and stay out until the second tone. All sensors measure at once; then they are aligned with each other by themselves. One line per sensor says when it was measured and how well it fits, e.g. `B: measured 30.11. 20:35, aligned, 81 % of its view shared, walls 1.1 cm apart`. A sensor that delivers nothing is left out and named.
   - *Mark where a sensor stands (optional)*: click where another sensor stands and click again at the edge of a circle around it (roughly is enough). The sensor is then searched for only inside the circle, which rules out most wrong placements, also the mirror images of a very regular room. Which sensor stands there is found out by the alignment; it can also be chosen in the list. Circles can be drawn before or after measuring.
   - *Advanced*: the positions; *Reference* (the position the others are aligned to; it never moves; default A); *Align again* (aligns the selected position's measurement with the others again, e.g. after moving it by hand; it does not follow a sensor that was moved in the room: measure again); the position by hand (X, Y, *Rotation*, fine steps, *Mirrored*); a reference object (*Place marker*, *Snap position to marker*, *Turn around reference*); *Sensor moved: new position* (one sensor measured from several places) and *Remove position*.
4. **Set up room**:
   - a) What each sensor ignores right next to it: click it in the map, set *Ignore closer than* (6 cm by default; raise it where a stand or a wall right at the sensor is seen).
   - b) *Draw area*: click the corners, then *Finish* or click the first corner. The edge from the first to the second corner becomes the base line.
   - c) *Choose base line*: click another edge of the area. The white line is the base line, `0` marks its left end (seen from the area), the arrow points into the area; the thin grey outline is the texture rectangle.
   - Edit afterwards in the map: drag a corner, double-click an edge to add a corner, double-click a corner to delete it. *Undo* or Ctrl+Z takes back each change.
   - Without area and base line, a black field is sent; the status says what is missing. After changing the area or the cell size, reload the Spout clip in Arena (Usage, "In Arena", step 2): the texture has a new size.
   - *Advanced*: *Remove area*, *Move corners*, exclusions (nothing inside counts) and barriers (sensors do not look through them), each removable in the list; cell size and motion settings (see Configuration).
5. **Performance**: *Start performance* before the show. The bridge checks that every sensor delivers data, the room is measured and aligned, the area and base line are set and the output reaches Arena, and lists what is missing in red (it starts anyway). While it runs, steps 1 to 4 are hidden, the map cannot be edited and shows `Performance m:ss` in its corner (also with the settings column closed). *Stop performance* after the show: a few lines say what stood out, e.g. `Sensor B: dropped out 1x, no data for 15 s` or `Output did not reach Arena for 10 s`, else `ran throughout`. Start, check list and summary also go into `logs/bridge.log`; *Open log folder* opens it. Closing the window during a performance stops it and logs the summary. *Advanced*: the texture as it is sent, enlarged, base line at the bottom.

**Check**: the status lines at the top should be green (yellow = keep an eye on it, red = act); hover over a line to see what it means and which values are good. They also say per position what is missing (`Position B: no sensor. Step 1: Detect sensors`, `Empty room not learned at B. Step 3: Measure room`). The map shows the measured room as solid lines, the live scan as dots and the field as it is sent: red = occupied, green = moving, yellow = both; with *Show what the sensors see* (on by default) everything that stays dark is shadow: behind people and objects, behind barriers, outside the fans.

**Simulation**: *Add object* creates a yellow point in the view that you drag with the mouse. It counts like real foreground and appears in the field, also without a sensor, so patches can be developed and checked anywhere.

With *Move between A and B* every simulated object walks from its point A to its point B (which appears 2 m to the right) and back, at *Speed* (m/s, default 1, about walking pace), pausing *Pause* seconds at each end (default 5). Standing still (occupancy without motion) and moving (motion) are so tested in one run, without anyone walking in front of the sensor. The walk test with the sensor stays the final check. Switching it on starts every object at A; these settings are for this run only.

For shows without a window: `.venv\Scripts\python.exe bridge.py --headless` uses the saved settings.

Options (this run only, not saved): `--port COM19` (port of the position with the sensor), `--sim 2` (start with simulated objects), `--sim-path 0.1,0.2,0.9,0.7` (start with an object that walks between A and B, given in field shares: x 0..1 along the base line, y 0..1 into the area; repeat for more objects; needs a room with area and base line), `--sim-speed 1` (m/s), `--sim-pause 8` (s), `--snapshot file.png` (save a picture of the window after 4 s and quit).

### From the room to the picture

| Step | Where | What happens |
|---|---|---|
| 1 | Sensor | The lidar measures about 2160 (STL-27L) or 500 (STL-19P) distances per turn, 10 turns per second, in one plane at chest height. |
| 2 | Bridge | Foreground = everything clearly closer than the learned empty room, inside the area and not excluded. |
| 3 | Bridge | The foreground is mapped onto the field rectangle at the base line: `x` 0..1 along the base line, `depth` 0..1 away from it into the area. |
| 4 | Bridge | Per cell of the field: occupancy (how much is covered), motion (how fast that changes, fading out) and visibility (whether a sensor sees the cell or it lies in a shadow). |
| 5 | Bridge | The field becomes an RGBA image with the status band and is sent as the Spout texture `Motion Bridge`, 30 times per second. |
| 6 | Arena | A Spout clip receives the texture; the layer's *Auto Size* *Stretch* scales it to the composition. |
| 7 | Patch | A Wire patch on the clip (clip effect) reads the field with normalized coordinates and draws its own picture; without a live status band it calms down. |

What a patch does with the field is up to the patch; see its README (e.g. Motion Bridge - Fabric Wind, "How it works").

### In Arena

Set up once per composition, tested in Arena 7.29.0:

1. Start the bridge and check that *Output (Spout)* is green and shows the texture size and about 30 frames/s.
2. Drag `Motion Bridge` from Sources > Spout into a clip slot. A fresh Spout clip takes the texture's own size (clip *Width* / *Height*, e.g. 19 × 48); if they show anything else (e.g. after the composition size was applied), click the resize button next to the source name in the clip panel until they match.
3. In the layer panel, set *Auto Size* (Video) to *Stretch*. This scales the small field to the whole composition.
4. Drag the patch (e.g. Motion Bridge - Fabric Wind) onto the clip. It must sit after the clip's *Transform* (the default when it is dropped on the clip).
5. Set the layer's blend mode so the patch lies over the content of the layers below; for a patch with a transparent background (Motion Bridge - Fabric Wind) *Alpha*.
6. For more looks: duplicate the clip into other columns or layers and change the patch's settings there. Every clip is an ordinary clip: triggered, faded and automated like any other. Each one receives the same Spout texture.
7. To check what arrives: a further Spout clip with the example Field Viewer as clip effect (see its README).

Notes:
- Trigger order does not matter: Arena connects to the sender when the clip plays, and takes it up again by itself when the bridge restarts.
- When the area or the cell size changes, the texture size changes. Reload the clip or check its *Width* / *Height* (step 2); the room is set up once before the show.
- The Spout clip itself is never seen; the patch replaces its picture.

**Tests** (no sensor, no window, no Spout; need only numpy and pyserial):
```
.venv\Scripts\python.exe -m unittest discover -s tests
```

## Output

The interface to the patches is one Spout texture. This is the contract; patches rely on it and nothing else.

- **Sender**: Spout, name `Motion Bridge`, on the same computer as Arena and Wire.
- **How a patch gets it** (tested, see Status and Usage, "In Arena"): the patch is an **effect** (category `effect`) on a Spout clip of `Motion Bridge`. The clip has the texture's own size, the layer's *Auto Size* is *Stretch*, the patch sits after the clip's Transform; its `Texture In` is then the field stretched to the composition. A Wire *source* patch cannot pick up Spout inside Arena. In the Wire editor, `Texture In` set to Spout shows the same texture for building the patch.
- **Format**: RGBA, 8 bits per channel. 30 frames per second; the measurement behind it is 10 per second, motion fades between measurements.
- **Layout**: the lower fifteen sixteenths of the rows are the field, the upper sixteenth is the status band (see below). The field covers the smallest rectangle aligned with the base line that holds the whole area, in square cells: one metre is the same number of pixels in both directions. Field rows = rectangle depth / cell, a multiple of 15; band = field rows / 15; width = rectangle width / cell, rounded up. The cell is about the bridge setting *Cell size* (default 0.1 m) and shrinks by up to a fifth so that the rows end at the far side; a 4 × 3 m area gives 40 × 32 pixels: 30 field rows and a band of 2. A patch must not depend on the size: it samples the texture with normalized coordinates, 0..1 along the base line, and 0..15/16 into the area (depth `d` is at 15/16 · `d`). The aspect of the texture is the aspect of the area; a patch that needs equal metres on screen uses it.
- **Channels**, each 0..255 for 0..1:
  - R: occupancy, how much of the cell is covered by a foreground surface. The lidar sees the side of a body facing the sensor, so a body crossing a cell gives about 0.8 to 1; cells hidden behind a body stay 0 (shadow).
  - G: motion, how fast the occupancy changes. A cell taken or freed within 0.25 s gives 1; it fades out over *Motion fade* (0.5 s); changes below *Motion threshold* are ignored (0.3: sensor noise at still objects measured up to 0.28, walking 0.5 to 1).
  - B: visibility, 1 where at least one sensor sees the cell, 0 in the shadow (behind a body or a barrier), outside the area and without a sensor. Where B is 0, R = 0 means "unknown", not "empty". Simulated objects cast no shadow.
  - A: always 255.
- **Orientation**: column 0 is at the left end of the field rectangle, column width − 1 at the right end, as seen from the area looking at the base line. Row 0 is on the base line, the last field row at the far edge of the area, the band above it. The bridge does not know where the projection lies (a curtain, a floor); a patch turns and places the field as it needs. In a patch, normalized y = 0 is the base line, at the bottom of the frame (`FLIP = True` in `spout_out.py`; measured in Arena 2026-11-17).
- **Status band**: the top sixteenth of the texture carries no field data. Every pixel of it holds a counter in R, G and B that changes every frame (0..255, wraps). A patch samples it anywhere in the band, e.g. at 31/32 of the height, and fades out when the value stops changing, so the picture stays calm without the bridge (docs/PATCH_RULES.md, "Patches that use a tool"). The band is a sixteenth so that it survives Arena's resampling at any size. The example [Field Viewer](../../examples/Field%20Viewer/) shows how to keep the last value and measure the time since it changed.
- **Without the bridge**: the patch gets a black frame (measured); a patch must not show the band and must fade out when the counter stops.
- **Without area and base line**: an 8 × 16 black texture; the band keeps counting.
- **Simulated objects** count as discs of 0.44 m.

## Configuration

All settings are made in the window. Detection and field settings are saved in `settings.json`, the room in `rooms/<name>/`:

- Countdown (default 10 s): time between a click and the measurement.
- Venue: positions, rotation, near field, area with base line, exclusions, barriers, reference marker, reference position, circles: see Usage.
- *Field*: Cell size (100 mm), Motion fade (0.5 s), Motion threshold (0.3, recommended). *Reset to recommended* restores them.
- *Advanced and tests*, *Detection*, with tooltips: Tolerance (150 mm), Blob gap (250 mm), Min points (6), Merge distance (450 mm). *Reset to defaults* restores them.
- *Sensors*: *Detect sensors* (also at start), *Advanced*: *Show all ports*, the sensor of each position (its USB socket, shown with its current COM port, e.g. `STL-27L on USB 1-3 (COM21)`), quality log (off). *Measure room*: the reference position and the circles where sensors stand are saved with the venue. *View*: UI scale (1.0). The settings column remembers whether it was open.

## Troubleshooting

- Anything odd: read `logs/bridge.log`; it says which room and readers were started and what failed.
- Sensor not connected, no COM port: CP210x driver missing or USB cable. With a port but no data: check the wiring above; the motor must spin audibly. The log says which model the reader found on the port, or that it gets no lidar data at any baud rate.
- Status says `expected STL-19P` (or the other model): the adapters were plugged into other USB sockets, so a position reads the other sensor. Plug them back into their sockets, or choose the sensor of each position again (step 1, *Advanced*). `USB 1-3 (not plugged in)`: nothing is plugged into the socket the position remembers.
- Status says `Position B: no sensor`: *Detect sensors* (step 1), or remove the position. `Empty room not learned at B`: *Measure room* (step 3).
- Which port is it? *Detect sensors* (step 1). It finds nothing: no power, the motor does not spin, or another program holds the port (it then shows as an error in `logs/bridge.log`, `port scan:` lines).
- Walls or furniture show up in the field: learn the empty room again, or raise *Tolerance*.
- One body gives two rings: raise *Merge distance*. With two positions: align them better (*Align automatically*).
- The alignment says a position has too little in common with the others (or nothing fits inside its circle): the positions see too few of the same walls, or the circle is wrong; measure again with the room clear, move the circle, or align by hand.
- A sensor was moved or turned in the room (someone bumped into it): about 3 s after it stands still again the status says so, `Sensor B was moved: turned 4.9 degrees to the left`, with *Correct B*; with *Auto-correct moved sensors* (step 5) it is followed without a click. Small moves of a sensor that nobody touched are a known issue (#180).
- `Sensor at B: LOST`: its view changed at once by half or more for 3 s (covered, fallen, carried away), or it no longer fits the room map. It is left out of the field. Uncovered, it is back with the next turn; carried somewhere else in the room, it is found by a search of the room map about 3 s after it stands still. If it stays lost, it stands where the room map has too little of what it sees (another room, lying on its side): put it back or measure the room again (step 3).
- `... of its view changed at once, turns left out`: someone stands right in front of the sensor, or something covers it; its turns are left out until it sees the room again.
- After starting the bridge at a venue that was not measured, both sensors are lost: the room map is that of another place. Measure the room (step 3).
- The field appears in the wrong place or mirrored in the patch: check the base line (*Choose base line*; the `0` marks column 0) and *Mirrored* of the position; the patch turns the field as it needs.
- *Output* is red: SpoutGL is not installed (`pip install SpoutGL` in the venv) or the sender failed; the log says which.
- *Output STOPPED* or *Output NOT READABLE* (also as a red line in the map): the bridge makes no frames, cannot send them, or its own check cannot read them. It recreates the sender by itself; `logs/bridge.log` says when it began and what happened (minute lines, tracebacks). If it stays red, restart the bridge and report the log.
- The texture does not appear in Arena or Wire, or is 0 × 0: the bridge and Arena may run on different graphics adapters; set both to the same one in the Windows graphics settings.
- The picture in the patch stands still although the status shows frames: the patch reads a frozen texture; check the status band in the patch.
- The patch shows nothing or a tiny field although the Spout clip shows the field: the patch is a source, the clip is not at the texture's size, or the layer's *Auto Size* is not *Stretch* (Usage, "In Arena"). The example Field Viewer shows what arrives.

## Known issues

- Sensors at rest creep: the bridge corrects moves that did not happen, about 2 cm in 3 minutes, and shifts the stored positions and empty-room scans with them. *Measure room* again restores them ([#180](https://github.com/S-Mazu/WirePatches/issues/180)).

All others: see the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-02: Status brought up to date after a test with two resting sensors in a new room; sensors at rest creep (#180, not fixed yet). No change in the code. Unit tests: 161 run, 1 skipped.
- 2027-01-01: License changed from Unlicense to GPL-3.0-or-later (#172).
- 2026-12-03: The fan is gone: it was set in the sensor's own frame and turned with a sensor that was turned or moved. What counts is decided by things fixed in the room: area, exclusions, barriers. Rooms with a fan still load. A sensor found at a new place reads its empty room from the map up to the first cell not known to be free; space that sensors placed well see through is carved free during the show (free-space carving), and its empty room is read again every 3 s, so it grows as the sensor sees. Before, rays stopped at the edge of what the measurement had seen (43 % of the rays of a sensor in the test room), and nothing behind that edge counted as foreground. A lost sensor's log line says what its last turn consisted of (same, closer, farther, inside the near field, no return, new). Unit tests: 159 pass.
- 2026-12-03: First live test at a measured venue, and what it showed: a sensor found again by a search was lost again at once (its short-term fit still held the bad turns; it now starts anew, as AMCL resets its means after a relocation); searches found wrong places 4.5 to 5 m away (a find now needs the best other place to score at most 80 % of it, Lowe's ratio test, and is confirmed by 3 s of turns that fit before the sensor is back in the field); a find overwrote the measured empty room on disk (the file now keeps the measured place and empty room; what the map gives is used until the room is measured again); a sensor at rest was corrected by 1 to 4 mm every 10 to 20 s (successive turns are not independent; the standard errors now use the effective number of samples, n (1 - rho) / (1 + rho)). The change layer is counted in the minute line instead of a line per change; rotations stay within +-180 degrees. Unit tests: 159 pass.
- 2026-12-03: Watching the sensors reworked, every threshold from the datasheets, a published method or the user's choice (see "How it works", 9). A ring buffer per sensor compares every turn with the last 3 s; a turn of which half or more differs (inside the fan) is left out of the field at once, no accepted turn for 3 s means lost (`revwatch.py`). Locating in the room map uses a likelihood field with the datasheet's scatter and an interpolated distance map; every accepted turn is placed, moves are corrected from the sensor's angle step or 1 mm when the last 3 s agree (`localize.py`, `drift.py`). A lost sensor that sees something steady again is searched in the whole room map and works on where it is found, its empty room read from the map. What stays changed for 10 s goes into a change layer of the room map; the measured map never moves (`roommap.py`). Near field 6 cm, settable per sensor (*Ignore closer than*, step 4). The seen region shows only what was measured: no echo, nothing seen; a covered or lost sensor shows nothing. The datasheet values of both models are in `lidar.py`. Replaces the trial thresholds of 2026-12-02. Unit tests: 159 pass. Tested on the show machine only at a venue that was not measured: both sensors were rightly lost and not found elsewhere (best places 15 % and 40 % of their normal fit); the live test at a measured venue is still to do.
- 2026-12-02: Interim state, to be replaced (see the next entry once it exists): a room map of the venue (`roommap.py`) built after measuring and aligning, drawn in the view and saved with the venue; sensors are located in it every second (`localize.py`), so a turn of 90 degrees or a push of up to 1 m is found and corrected (tested live: 85 and 106 degree turns corrected automatically, at rest 0.25 degrees and 16 mm of jitter, 12 to 38 ms per check). A sensor whose view fits the room nowhere (under 25 % of its points on a wall of the map, three checks), or that sees fewer than 30 points beyond 1 m, counts as lost: left out of the field, named in the status, the check list and the summary. Known weaknesses, found in the live test: these thresholds were set by trial, not from the sensor data; a sensor lying on its side fits 28 to 31 % by chance and is not lost; the view of a covered sensor is drawn as far as the empty room's walls or 8 m. Being reworked: a ring buffer per sensor, thresholds from the datasheets, and a likelihood model of the map.
- 2026-12-01: Moved sensors (`drift.py`): every 4 s each sensor's live walls are matched against its measurement; a turn or shift (from 1 degree or 4 cm, two checks agreeing) is reported in the status with *Correct*, which turns and shifts the position and the measurement with it; *Auto-correct moved sensors* (step 5) does it without a click when three checks agree and most walls fit. Counted in the performance check list and summary. The alignment now settles fully and, between nearly equal fits, takes the one closest to the walls. A change of venue during drawing no longer ends the bridge; a failed frame is logged and the window rebuilt.
- 2026-12-01: *Start* and *Stop performance* (step 5, `performance.py`): a check list before the show, the setup locked while it runs, a summary of what stood out after it, all also in the log; *Open log folder*. Each sensor counts its dropouts.
- 2026-12-01: The window follows the work at a venue: 1 Sensors (detected at start; *Detect sensors*), 2 Venue (*Reset this venue*, *Delete this venue*, both with a second click), 3 Measure room, 4 Set up room (a) fans, b) area, c) base line), 5 Performance (output); one step open at a time, a main button where a step is one action, the rest under *Advanced*; view, simulation and detection under *Advanced and tests*. In the map the mouse over a sensor names it and a click shows it alone. Alignment: the 1 m around each sensor is left out, the message says how much is shared and how far apart the shared walls are, circles where sensors stand limit the search, and a reference position never moves.
- 2026-11-30: Setting up several sensors in fewer steps: *Find and assign sensors* gives each sensor found its own position; *Learn empty room* measures with all sensors at once and then aligns the positions by itself; the sensor of a position is chosen in its controls (*Sensor is at selected position*, *Release* and *New position for another sensor* are gone); *New room* takes over every sensor; the status says per position what is missing. *Align automatically* measures against the other scans' walls (line segments) instead of single points, so sparse walls seen at a flat angle no longer favour a wrong placement, and keeps the current placement when it fits as well (symmetric rooms). Tested on the show machine with both sensors: find and assign, learning at once, alignment (B 65 % fit, A unchanged on aligning again). Fitting, edge smoothing and the transition from motion to stillness are still to be improved.
- 2026-11-30: Two sensors in one room: *New position for another sensor* adds a position without moving the sensor; *Align automatically* places a position from its empty-room scan (`align.py`), undoable with Ctrl+Z; the minute line in the log counts each sensor; messages can be yellow (warnings). Tested on the show machine with the STL-27L and the STL-19P (see Status).
- 2026-11-30: Sensor identity: a position holds the USB socket of its sensor's adapter (`connections.py`), not the COM number, so replugging with swapped COM numbers no longer swaps the sensors, for any number of sensors, also of one model. Older rooms are converted on loading. Each position remembers its sensor's model; if another model arrives on its socket, the status and the log warn once. The status shows one line per sensor with model, socket and COM port. Tested on the show machine with both sensors and swapped COM numbers; two sensors side by side do not disturb each other (see Status).
- 2026-11-30: Second sensor model, the LDROBOT STL-19P. The reader (`lidar.py`, was `stl27l.py`) finds the model by its baud rate and finds it again when the data stop, so either sensor works on any port without a setting; *Find sensor* and the status show the model, and the status expects each model's number of points. The empty room counts a direction as "no return" against its own measurements, and a direction without a measurement in a turn takes its neighbours' reach, both needed for the STL-19P's 0.72° spacing. Hardware: both datasheets, the pinout and the PWM note. Tested with both sensors, one after the other, on the show machine (see Status).
- 2026-11-22: Output watch (#139): only frames really sent count; a receiver in the bridge checks once per second that its sender can be read and the status band changes; errors in the engine loop and in threads go into the log, the loop keeps running; after 2 s of failure the sender is recreated; a minute line in the log; *Output* and a red line in the map say when nothing goes out. Tested with the live sensor and Arena (see Status); the cause of the stop on 2026-11-22 is not found yet.
- 2026-11-22: Corners are added and deleted by double click in the view (on an edge: new corner, on a corner: deleted), undoable; the buttons are gone. The settings column can be closed (strip or F2) for the performance and is grouped in the order of the setup, each section with a line saying what it is for; view options are collected in *View*. Tested with the live sensor in the window.
- 2026-11-22: The bridge window is a setup tool (#135). The front is replaced by a base line, one edge of the area (*Choose base line*); the field is the smallest rectangle along it that holds the whole area, with square cells, so nothing is cut off and one metre is the same in both directions. Corners can be added, deleted and dragged; Undo (Ctrl+Z) for every change to the shapes. The view shows the measured room as solid lines, the live scan as dots and the field as it is sent (red = occupied, green = moving); foreground points only with *Foreground points*. *Field* shows the texture as it is sent instead of three images. Points at the edges of fixed objects no longer flicker as foreground (comparison within ±1°). *Stand at left/right end* and *Area from front* are removed. Older rooms are converted. Tested with the live sensor, in the window and in Arena (see Status).
- 2026-11-21: New patch using the bridge: Motion Bridge - Autumn Wind (#70).
- 2026-11-21: Moving simulated objects (#130): *Move between A and B*, *Speed* and *Pause* in the Simulation section, `--sim-path`, `--sim-speed` and `--sim-pause` on the command line. Tested on the show machine with the live sensor and Arena (1920 × 1080, Motion Bridge - Autumn Wind with `Show Field`): the object stands at A as occupancy, leaves a motion trail while it walks, stands at B and walks back.
- 2026-11-21: New patch using the bridge: Motion Bridge - Fireflies (#127).
- 2026-11-21: Documentation: the B channel is now checked in a patch in Arena (Motion Bridge - Fabric Wind).
- 2026-11-20: Visibility (#113): the room map tints what each sensor sees, live, so shadows behind people, objects and barriers and outside the fans stay dark (*Show what the sensors see*). The field gets a third image, *Seen*, and the Spout texture carries visibility in B. Tested with the live sensor in the window; B in Arena not checked yet.
- 2026-11-20: *Find sensor* in the Sensor section: listens briefly on all serial ports at once and lists only the ports with valid STL-27L packets, with the rotation; the port list shows the Windows description of each port. Read-only, DTR and RTS off, ports that hang are given up after 2 s. Tested with the real sensor and nine ports.
- 2026-11-17: Tested in Arena with the example Field Viewer (#115): `FLIP = True`, so the band arrives at the top and the front at the bottom, as the contract says. Setup: the patch is a clip effect on the Spout clip, the clip at the texture's size, the layer's *Auto Size* *Stretch* (Usage, "In Arena", with the data flow from the room to the picture). Measured 29 frames per second at the patch, black when the bridge stops, automatic reconnect.
- 2026-11-16: First test on the show machine (see Status): the texture reaches Arena and built-in effects, a Wire effect gets an empty Texture In; the band arrives at the bottom; Width/Height alone does not stretch. Nothing changed in the code yet.
- 2026-11-16: Status band instead of a counter pixel (#115): the top sixteenth of the texture counts up every frame, so the sign of life survives Arena's resampling. Patches are effects on the Spout clip with Resize Stretch; a source patch cannot read Spout inside Arena (measured). Untested beyond that.
- 2026-11-16: The field leaves the bridge as a Spout texture (#115): R occupancy, G motion, B visibility (reserved), A 255, a counter pixel in a reserved last row, 30 frames per second with motion fading between measurements. Cell size (0.1 m) replaces the fixed grid; the texture size follows the area. OSC output, the 8-slot points and their settings are removed. Output section is the contract. Untested with Spout and with a sensor.
- 2026-11-16: Window split into the package `ui/` (view, panel, status, drafting, help, theme); the drawing of shapes is a class without dearpygui and has tests. Scan points are converted for the plot only when a position or its scan changes. Checked by starting the window under a virtual display with a demo room (snapshot); untested by hand.
- 2026-11-16: Engine split into settings, OSC output, calibration, quality and tracking modules; the window changes the room only through the engine. Log file `logs/bridge.log`. Tests for settings, the OSC messages of one update (received by a local socket) and the guided measurements. Window started under a virtual display only; untested with a sensor.
- 2026-11-16: Area and front replace the screen, the trapezoid with two Depth Ranges and the include areas (#111). The area is a free polygon (what counts), the front a free line (where the projection is); the field covers front width × area depth, cells outside the area stay 0. Points and OSC addresses unchanged; `depth` reaches 1 at the far edge of the area. Older room files are converted on load. Unit tests under `tests/`. Untested in the window and with a sensor.
- 2026-11-15: README: how the bridge works and why, status with what is tested, untested and failed.
- 2026-11-15: Occupancy and motion fields over the screen field, sent per row over OSC and shown live in the window (#69). The field in front of the screen can be a trapezoid: each end has its own Depth Range. Points (slots) unchanged. Tested live: walking gives motion 0.5 to 1, still objects stay below 0.3 (the default *Motion threshold*).
- 2026-11-15: Room map (#69): rooms per venue, several sensor positions with their own scans, alignment by dragging, rotation and a reference object, fan per position, screen drawn in the view or set by standing at its ends, areas, exclusions and barriers. Sensor mode removed; without a screen nothing is sent. Untested with more than one physical sensor.
- 2026-11-15: Status explains itself on hover, with traffic lights; scan quality (revolutions per second, valid share, points per revolution) moved into the status as *Signal*; the *Sensor* section only holds port, connect and log; *Advanced detection* is step 3.
- 2026-11-14: First version (#69): STL-27L reader, empty-room background, people tracking in 8 slots, surface and sensor mode, guided calibration with countdown and tones, mouse-driven window with tooltips and fullscreen, simulated people, OSC target check, quality log.

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
