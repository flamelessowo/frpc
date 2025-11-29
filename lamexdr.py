"""
lamexdr.py — small, single-file SUN XDR encoder/decoder (RFC 4506 subset)

Public API:
    Encoder, Decoder, add_padding, pad_length

This file is intentionally single-file to keep things simple.
"""

__version__ = "0.1.0"

from enum import IntEnum
import struct
from io import BytesIO
from typing import Type

DATA_SIZE_BYTES = 4
INT_MIN, INT_MAX = -2**31, 2**31 - 1
UINT_MIN, UINT_MAX = 0, 2**32 - 1
HYPER_MIN, HYPER_MAX = -2**63, 2**63 - 1
UHYPER_MIN, UHYPER_MAX = 0, 2**64 - 1

def pad_length(length: int) -> int:
    return (4 - (length % 4)) % 4

def add_padding(data: bytes) -> bytes:
    pad = pad_length(len(data))
    if pad:
        return data + (b'\x00' * pad)
    return data

def _check_range(value: int, lo: int, hi: int, name: str):
    if not (lo <= value <= hi):
        raise OverflowError(f"{name} out of range: {value}")

class Encoder:

    def __init__(self) -> None:
        self._buf = BytesIO()

    def get_buffer(self) -> bytes:
        return self._buf.getvalue()

    def write_bytes(self, b: bytes) -> None:
        self._buf.write(b)

    def encode_int(self, value: int) -> None:
        _check_range(value, INT_MIN, INT_MAX, "int32")
        self._buf.write(struct.pack(">i", value))

    def encode_uint(self, value: int) -> None:
        _check_range(value, UINT_MIN, UINT_MAX, "uint32")
        self._buf.write(struct.pack(">I", value))

    def encode_hyper(self, value: int) -> None:
        _check_range(value, HYPER_MIN, HYPER_MAX, "int64")
        self._buf.write(struct.pack(">q", value))

    def encode_uhyper(self, value: int) -> None:
        _check_range(value, UHYPER_MIN, UHYPER_MAX, "uint64")
        self._buf.write(struct.pack(">Q", value))

    def encode_bool(self, value: bool) -> None:
        self._buf.write(struct.pack(">i", 1 if value else 0))

    def encode_enum(self, value: IntEnum) -> None:
        self.encode_int(int(value))

    def encode_float(self, value: float) -> None:
        self._buf.write(struct.pack(">f", value))

    def encode_double(self, value: float) -> None:
        self._buf.write(struct.pack(">d", value))

    def encode_opaque_fixed(self, value: bytes, n: int) -> None:
        if len(value) > n:
            raise ValueError(f"Opaque data longer than declared size {n}")
        padded_to_n = value.ljust(n, b'\x00')
        padded = add_padding(padded_to_n)
        self._buf.write(padded)

    def encode_opaque_var(self, value: bytes) -> None:
        length = len(value)
        self.encode_uint(length)
        self._buf.write(add_padding(value))

    def encode_string(self, s: str, max_length: int = UINT_MAX) -> None:
        b = s.encode("ascii")
        if len(b) > max_length:
            raise ValueError("String too long")
        self.encode_uint(len(b))
        self._buf.write(add_padding(b))

    def reset(self) -> None:
        self._buf = BytesIO()

    # TODO: IMPLEMENT another stuff like arrays or idk. Maybe when it needed (IF)


class Decoder:

    def __init__(self, data: bytes = b"") -> None:
        self._buf = data
        self.offset = 0

    def set_buffer(self, data: bytes) -> None:
        self._buf = data
        self.offset = 0

    def remaining(self) -> int:
        return len(self._buf) - self.offset

    def _ensure(self, n: int) -> None:
        if self.remaining() < n:
            raise ValueError(f"Not enough bytes to decode: need {n}, have {self.remaining()}")

    def decode_int(self) -> int:
        self._ensure(4)
        val = struct.unpack_from(">i", self._buf, self.offset)[0]
        self.offset += 4
        return val

    def decode_uint(self) -> int:
        self._ensure(4)
        val = struct.unpack_from(">I", self._buf, self.offset)[0]
        self.offset += 4
        return val

    def decode_hyper(self) -> int:
        self._ensure(8)
        val = struct.unpack_from(">q", self._buf, self.offset)[0]
        self.offset += 8
        return val

    def decode_uhyper(self) -> int:
        self._ensure(8)
        val = struct.unpack_from(">Q", self._buf, self.offset)[0]
        self.offset += 8
        return val

    def decode_bool(self) -> bool:
        return bool(self.decode_int())

    def decode_enum(self, enum_type: Type[IntEnum]) -> IntEnum:
        v = self.decode_int()
        try:
            return enum_type(v)
        except Exception:
            raise ValueError(f"Invalid enum value {v} for {enum_type}")

    def decode_float(self) -> float:
        self._ensure(4)
        val = struct.unpack_from(">f", self._buf, self.offset)[0]
        self.offset += 4
        return val

    def decode_double(self) -> float:
        self._ensure(8)
        val = struct.unpack_from(">d", self._buf, self.offset)[0]
        self.offset += 8
        return val

    def decode_opaque_fixed(self, n: int) -> bytes:
        self._ensure(n)
        end = self.offset + n
        val = self._buf[self.offset:end]
        self.offset = end + pad_length(n)
        return val

    def decode_opaque_var(self) -> bytes:
        length = self.decode_uint()
        self._ensure(length)
        start = self.offset
        end = start + length
        val = self._buf[start:end]
        self.offset = end + pad_length(length)
        return val

    def decode_string(self) -> str:
        b = self.decode_opaque_var()
        try:
            return b.decode("ascii")
        except UnicodeDecodeError:
            raise ValueError("XDR string contains non-ASCII characters")

    def raw(self, n: int) -> bytes:
        self._ensure(n)
        out = self._buf[self.offset:self.offset + n]
        self.offset += n
        return out

__all__ = [
    "Encoder",
    "Decoder",
    "pad_length",
    "add_padding",
    "DATA_SIZE_BYTES",
    "__version__",
]
