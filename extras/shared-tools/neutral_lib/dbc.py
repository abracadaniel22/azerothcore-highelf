# SPDX-License-Identifier: GPL-2.0-only
"""Small WDBC editor. Preserves record ordering and existing string offsets."""
import struct


class Dbc:
    def __init__(self, data):
        if len(data) < 20:
            raise ValueError('Truncated DBC header')
        magic, count, self.fields, self.size, length = struct.unpack_from('<4sIIII', data)
        end = 20 + count * self.size
        if magic != b'WDBC' or self.size != self.fields * 4 or end + length != len(data):
            raise ValueError('Unsupported or truncated WDBC table')
        self.rows = [bytearray(data[20 + i * self.size:20 + (i + 1) * self.size]) for i in range(count)]
        self.strings = bytearray(data[end:])

    def u(self, row, field):
        return struct.unpack_from('<I', row, field * 4)[0]

    def set(self, row, field, value):
        struct.pack_into('<I', row, field * 4, value)

    def text(self, offset):
        if offset >= len(self.strings):
            raise ValueError('DBC string offset out of bounds')
        return bytes(self.strings[offset:self.strings.index(0, offset)]).decode('utf8')

    def string(self, text):
        raw = text.encode('utf8') + b'\0'
        if raw == b'\0':
            return 0
        # Match starts of strings, not a suffix inside an existing string.
        offset = 0
        while offset < len(self.strings):
            if self.strings[offset:offset + len(raw)] == raw:
                return offset
            offset = self.strings.index(0, offset) + 1
        offset = len(self.strings)
        self.strings.extend(raw)
        return offset

    def keyed(self):
        rows = {}
        for row in self.rows:
            identity = self.u(row, 0)
            if identity in rows:
                raise ValueError('DBC contains duplicate IDs: ' + str(identity))
            rows[identity] = row
        return rows

    def dump(self):
        return (struct.pack('<4sIIII', b'WDBC', len(self.rows), self.fields, self.size, len(self.strings))
                + b''.join(self.rows) + self.strings)
