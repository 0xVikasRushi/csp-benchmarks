"""Constraint model of the Whirlaway legacy bit-sponge AIR. Paths refer to the pinned Whirlaway checkout."""


def derive(n):
    p=n//136+1
    rows=24*p
    w=24+2+1+3*100+640+1600+64+4+3+1088+1600
    # Each tuple: scalar equations per gate, rows on which an honest trace enables it.
    groups={
        # keccak_air/src/round_flags.rs:36-77
        "selector_and_round_checks":(2+24+1+2,rows),
        "initial_round":(24,1),
        "round_rotation":(24,rows-1),
        # keccak_air/src/air.rs:55-204
        "initial_preimage":(100,p),
        "preimage_and_output_linkage":(200,23*p),
        "export_bool":(1,rows),
        "export_off":(1,23*p),
        "C_and_Cprime":(640,rows),
        "Aprime_and_input":(1700,rows),
        "parity":(320,rows),
        "chi":(100,rows),
        "iota":(64+4+4,rows),
        # keccak_air/src/sponge_air.rs:146-345
        "control_bool":(3,rows),
        "initial_flags":(2,1),
        "control_transitions_including_hash_end":(2,rows),
        "hash_end_checks":(2,1),
        # Fires only on the last padded row, outside the active rows.
        "terminal_seen_end":(1,0),
        "empty_output_on_nonfinal":(1600,23*p),
        "final_output_bits_and_limbs":(1700,p),
        "digest_limbs":(16,1),
        "absorb_boundary":(1600,p-1),
        # The source loop stops at the 1,088 rate bits. The 512 capacity bits are unchecked.
        "initial_rate":(1088,1),
        "block_bits_boolean":(1088,p),
        "intrablock_bits":(1088,23*p),
    }
    c=sum(k*v for k,v in groups.values())
    t=sum(k for k,_ in groups.values())
    assert (w,t)==(5326,11401)
    assert c==2865*rows+24*(rows-1)+2*rows+1114+1188*p+2889*23*p+1700*p+1600*(p-1)+18
    return dict(templates=t,C=c,columns=w)
