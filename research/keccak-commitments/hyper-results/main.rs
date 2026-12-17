use hyperplonk::keccak::*;
use p3_field::PrimeField32;
use std::time::Instant;

fn main() -> anyhow::Result<()> {
    let size = std::env::var("INPUT_SIZE")?.parse::<usize>()?;
    assert!(matches!(size, 128 | 512 | 2048));
    let profile = std::env::var_os("PROFILE_CALLS").is_some();
    let prepared = prepare(size, make_config::<QuinticChallenge>(100))?;
    assert_eq!(prepared.mode, KeccakMode::LegacyBitSponge);
    let meta = &prepared.vk.metas()[0];
    let start = Instant::now();
    let mut proof = prove(&prepared)?;
    let prove_us = start.elapsed().as_micros() as u64;
    let start = Instant::now();
    verify(&prepared, &proof)?;
    let verify_us = start.elapsed().as_micros() as u64;
    let digest: Vec<_> = proof
        .0
        .iter()
        .flat_map(|v| u16::try_from(v.as_canonical_u32()).unwrap().to_le_bytes())
        .collect();
    let (message, expected) = utils::generate_keccak_input(size);
    assert_eq!(digest, expected);
    if let Some(path) = std::env::var_os("REFERENCE_FILE") {
        assert_eq!(message, std::fs::read(path)?);
    }
    let digest_hex: String = digest.iter().map(|v| format!("{v:02x}")).collect();
    if let Ok(reference) = std::env::var("EXPECTED_DIGEST") {
        assert_eq!(reference, digest_hex);
    }
    let height = 1usize << proof.1.log_bs[0];
    assert_eq!(height, (24 * (size / 136 + 1)).next_power_of_two());
    assert_eq!(meta.width, 5324);
    assert_eq!(meta.interaction_count, 0);
    assert_eq!(proof.1.pcs.len(), 1);
    if let Some(path) = std::env::var_os("CAPTURE_PROOF") {
        std::fs::write(path, bincode::serialize(&proof.1)?)?;
    }
    let mut result = serde_json::json!({
        "input_bytes":size,"verified":true,"digest":digest_hex,"meta":meta,"height":height,
        "M":height*meta.width,"pcs_rounds":proof.1.pcs[0].rounds.len(),
        "proof_native_bytes":bincode::serialized_size(&proof.1)?,
        "csp_calldata_bytes":proof_size(&proof.0,&proof.1,100),"profile":profile
    });
    if profile {
        let limb = proof.0[0];
        proof.0[0] = p3_koala_bear::KoalaBear::new(limb.as_canonical_u32() ^ 1);
        assert!(verify(&prepared, &proof).is_err());
        result["wrong_digest_rejected"] = true.into();
    } else {
        result["prove_us"] = prove_us.into();
        result["verify_us"] = verify_us.into();
    }
    println!("{result}");
    Ok(())
}
