"""Recalculate Spartan DirectSparse commitment sizes without trusting the tracer."""
import json
import struct


def from_r1cs(path):
    # Circom v1 header section. No witness or matrix values are read.
    with path.open('rb') as f:
        magic, ver, sections = struct.unpack('<4sII', f.read(12))
        assert (magic, ver) == (b'r1cs', 1)
        for _ in range(sections):
            kind, n = struct.unpack('<IQ', f.read(12))
            if kind != 1:
                f.seek(n, 1)
                continue
            width, = struct.unpack('<I', f.read(4))
            assert int.from_bytes(f.read(width), 'little') == 2130706433  # KoalaBear
            wires, outputs, inputs, private, labels, c = struct.unpack('<IIIIQI', f.read(28))
            assert (outputs, inputs) == (0, 32)
            return c, wires - 33, private
    raise ValueError('missing R1CS header')


def estimate(c, v, mode):
    """Shapes handed to the PCS, as (polynomials, length, extension degree) per commitment."""
    x = (c - 1).bit_length()
    y = (max(v, 33) - 1).bit_length() + 1
    shapes = {'witness': (1, 1 << (y - 1), 1)}
    if mode == 'zk':
        shapes.update(application=(4*x, 8, 5), inner_sumcheck=(y, 3, 5))
    return dict(M=sum(w*n*e for w, n, e in shapes.values()), padded_C=1 << x,
                padded_vars=1 << (y - 1), shapes=shapes)


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith('{')]
