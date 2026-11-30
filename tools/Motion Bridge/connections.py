"""Where a sensor is connected, independent of the COM number Windows gives it.

A position in the room holds the *connection* of its sensor, not a COM number. Windows numbers
serial ports in the order it first sees an adapter, and adapters of one kind often carry the same
serial number (both CP2102 here report "0001"), so after replugging two sensors their COM numbers
can be swapped: each position would then read the other sensor. A connection names what stays the
same instead:

- `usb@<socket>`: a USB adapter by the USB socket it is plugged into (Windows' location path, e.g.
  `usb@1-1.2` = port 2 of the hub on port 1). It stays the same as long as each adapter is plugged
  into the same socket, whatever the COM numbers and however many sensors of one model there are.
- a port name (`COM7`): a serial port without a USB location (e.g. a virtual one); used as it is.
- Later sensors over the network (an ESP32 per sensor) get their own kind of connection here.

`resolve()` turns a connection into the COM port it has right now; the reader resolves it each time
it (re)connects, so a renumbered port is followed by itself.
"""
import logging

log = logging.getLogger(__name__)

USB = 'usb@'


def _comports():
    try:
        from serial.tools import list_ports
        return list(list_ports.comports())
    except Exception as e:
        log.warning('cannot list serial ports: %s', e)
        return []


def key(port_info) -> str:
    """The connection of a port from serial.tools.list_ports."""
    loc = getattr(port_info, 'location', None)
    return f'{USB}{loc}' if loc else port_info.device


def of_device(device, ports=None) -> str:
    """The connection of a port name as it is plugged in now; the name itself if it is not there."""
    for p in _comports() if ports is None else ports:
        if p.device == device:
            return key(p)
    return device


def resolve(conn, ports=None):
    """The port name a connection has right now, or None if nothing is plugged in there."""
    if not conn:
        return None
    if not conn.startswith(USB):
        return conn
    for p in _comports() if ports is None else ports:
        if key(p) == conn:
            return p.device
    return None


def describe(conn, device=None) -> str:
    """Text for the window: the USB socket and the port it has now, e.g. 'USB 1-1.2 (COM19)'."""
    if not conn:
        return ''
    if conn.startswith(USB):
        where = f'USB {conn[len(USB):]}'
        return f'{where} ({device})' if device else f'{where} (not plugged in)'
    return conn
