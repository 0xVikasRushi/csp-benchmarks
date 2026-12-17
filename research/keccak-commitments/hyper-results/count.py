"""Constraint model of the HyperPlonk legacy bit-sponge AIR (hyperplonk/src/keccak/sponge_air.rs at the pin)."""


def derive(n):
    b=n//136+1
    r=24*b
    # Plonky3 KeccakAir prefix. Round flags: first row plus r-1 transitions.
    perm=24*r +100*b +201*23*b +2833*r
    # Sponge bookkeeping. The two transitions out of the last active row are counted,
    # and so is the single seen_end check on the last padded row.
    flags=3*r +2+2*r+2+1
    sponge=flags +1600*23*b+1700*b+16+1600+1600*(b-1)+1088*b+1088*23*b
    # One per assertion in the AIR source. tabulate.py checks it against the prover's own constraint_count.
    templates=(24+24+100+201+2833)+(3+2+2+2+1+1600+1700+16+1600+1600+1088+1088)
    return dict(templates=templates,C=perm+sponge)
