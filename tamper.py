"""Demo helper: flips one byte of an encrypted image to simulate an attacker.
Usage:  python tamper.py media/files/<name>.enc
"""
import sys

path = sys.argv[1]
data = bytearray(open(path, 'rb').read())
data[len(data) // 2] ^= 0x01
open(path, 'wb').write(data)
print('Tampered 1 byte in', path)
