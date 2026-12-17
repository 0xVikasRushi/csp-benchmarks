use p3_field::{PrimeCharacteristicRing, PrimeField64};
use serde_json::json;
use std::time::Instant;
use whirl_audit::*;
use whirlaway_sys::circuits::keccak256::{F, Keccak256Circuit, QuinticChallenge};
use whirlaway_sys::proving_system::Circuit;

fn main() {
    let n: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    let prepared = prepare_keccak::<QuinticChallenge>(n, 100);
    let table = Keccak256Circuit::<QuinticChallenge>::make_table(
        &prepared.circuit,
        &prepared.settings.air_settings,
    );
    let rows = 1usize << table.log_length;
    let width = table.n_witness_columns();
    let m = (rows * width).next_power_of_two();
    let (message, digest) = generate_keccak_input(n);
    if let Some(path) = std::env::var_os("REFERENCE_FILE") {
        assert_eq!(std::fs::read(path).unwrap(), message);
    }
    let t = Instant::now();
    let mut proof = prove_keccak(&prepared);
    let prove_ns = t.elapsed().as_nanos();
    let t = Instant::now();
    let result = verify_keccak(&prepared, &proof);
    let verify_ns = t.elapsed().as_nanos();
    let limbs: Vec<u8> = proof
        .1
        .iter()
        .flat_map(|x| u16::try_from(x.as_canonical_u64()).unwrap().to_le_bytes())
        .collect();
    assert_eq!(limbs, digest);
    if let Some(path) = std::env::var_os("CAPTURE_PROOF") {
        std::fs::write(path, bincode::serialize(&proof.0).unwrap()).unwrap();
    }
    let mut output = json!({"bytes":n, "digest":digest.iter().map(|b|format!("{b:02x}")).collect::<String>(),
        "verified":result.is_ok(),"templates":table.n_constraints,"columns":width,
        "padded_rows":rows,"M":m,"degree":table.constraint_degree,"settings":prepared.settings.air_settings});
    if result.is_ok() {
        proof.1[0] += F::ONE;
        let wrong_digest_rejected = verify_keccak(&prepared, &proof).is_err();
        assert!(wrong_digest_rejected);
        proof.1[0] -= F::ONE;
        output["wrong_digest_rejected"] = json!(wrong_digest_rejected);
        output["proof_bincode_bytes"] = json!(bincode::serialized_size(&proof.0).unwrap());
        output["calldata_bytes"] = json!(proof_size(&proof, 100));
        if std::env::var_os("WHIRL_AUDIT").is_none() {
            output["prove_ns"] = json!(prove_ns);
            output["verify_ns"] = json!(verify_ns);
        }
    } else {
        output["error"] = json!(result.unwrap_err().to_string());
    }
    if let Ok(expected) = std::env::var("EXPECTED_DIGEST") {
        assert_eq!(output["digest"], expected);
    }
    println!("{}", output);
    assert_eq!(output["verified"], true);
}
