// Single-proof diagnostics. The repository Criterion benchmark remains unchanged.
#[path = "../artifacts.rs"]
mod artifacts;
#[path = "../comb_witness.rs"]
mod comb_witness;
use p3_field::PrimeCharacteristicRing;
use spartan_whir::{engine::F, *};
use std::{env, time::Instant};

fn main() {
    let size: usize = env::var("INPUT_SIZE").unwrap().parse().unwrap();
    let mode = env::var("MODE").unwrap();
    let (message, digest) = utils::generate_keccak_input(size);
    if let Some(path) = env::var_os("REFERENCE_FILE") { assert_eq!(message, std::fs::read(path).unwrap()); }
    assert_eq!(hex::encode(&digest), env::var("DIGEST_HEX").unwrap());
    let expected: Vec<F> = digest.iter().map(|&b| F::from_u8(b)).collect();
    let input: Vec<u8> = digest
        .iter()
        .chain(&message)
        .flat_map(|&x| u32::from(x).to_le_bytes())
        .collect();
    let artifacts::Artifacts { shape, witness } = artifacts::load("keccak", size).unwrap();
    let (c, v, io) = (shape.num_cons, shape.num_vars, shape.num_io);
    assert_eq!(io, 32);
    let log_v = v.next_power_of_two().ilog2() as usize;
    let security = SecurityConfig {
        security_level_bits: 115,
        merkle_security_bits: 115,
        soundness_assumption: SoundnessAssumption::JohnsonBound,
    };
    macro_rules! run {
        ($keys:expr) => {{
            let (pk,vk) = $keys.unwrap();
            let start = Instant::now();
            let (w,public) = witness.generator.generate_witness(std::borrow::Cow::Borrowed(input.as_slice()),v,io).unwrap();
            assert_eq!(public,expected);
            let proof = pk.prove(w, public).unwrap();
            let prove_ns = start.elapsed().as_nanos();
            let start = Instant::now();
            vk.verify(&expected, &proof).unwrap();
            let verify_ns = start.elapsed().as_nanos();
            let proof_bytes = bincode::serialized_size(&proof).unwrap();
            if let Some(path) = env::var_os("CAPTURE_PROOF") {
                std::fs::write(path, bincode::serialize(&proof).unwrap()).unwrap();
            }
            let mut wrong = expected.clone();
            wrong[0] += F::ONE;
            assert!(vk.verify(&wrong,&proof).is_err());
            println!(r#"{{"event":"verified","mode":"{mode}","size":{size},"C":{c},"vars":{v},"public":{io},"proof_bytes":{proof_bytes},"prove_ns":{prove_ns},"verify_ns":{verify_ns},"wrong_digest_rejected":true}}"#);
        }}
    }
    match mode.as_str() {
        "zk" => run!(PoseidonZkProvingKey::<QuinticExtension>::setup(
            shape,
            PoseidonZkSetupConfig {
                matrix_closing: MatrixClosingMode::DirectSparse,
                security,
                whir_params: recommended_quintic_zk_whir_params(log_v),
                spark_whir_params: None,
                ell_zk: DEFAULT_ZK_ELL,
                mask_log_inv_rate: DEFAULT_ZK_MASK_LOG_INV_RATE
            }
        )),
        "plain" => run!(PoseidonProvingKey::<QuinticExtension>::setup(
            shape,
            PoseidonSetupConfig {
                matrix_closing: MatrixClosingMode::DirectSparse,
                security,
                whir_params: recommended_quintic_whir_params(log_v),
                spark_whir_params: None
            }
        )),
        _ => panic!("MODE must be zk or plain"),
    }
}
