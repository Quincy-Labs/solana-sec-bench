"""Stage labels for exploit tests that compiled but failed on the vulnerable program."""

import re

import pytest

from solana_bench.stages import exploit_stage

TEST = """use case_runner::prelude::*;

// send(&mut svm) in a comment, and a { brace
#[test]
fn exploit() {
    let (mut svm, program_id) = setup();
    let a = funded_keypair(&mut svm, 1); // SETUP
    send(&mut svm, &[init], &[&a]).unwrap(); // FIRST_SEND
    let note = "send( { ;";
    let before = 1; // BETWEEN
    let res = send(
        &mut svm,
        &[ix], // ATTACK
        &[&a],
    );
    assert!(res.is_ok(), "attack failed: {:?}", res); // RESULT
    assert_eq!(before, 2); // AFTER
}
"""


def panic_at(source: str, marker: str) -> str:
    line = next(n for n, ln in enumerate(source.splitlines(), 1) if marker in ln)
    col = len(re.match(r"\s*", source.splitlines()[line - 1])[0]) + 1
    return f"thread 'exploit' (1) panicked at tests/model_exploit_0123456789ab.rs:{line}:{col}:\nboom"


@pytest.mark.parametrize(
    "marker, stage",
    [
        ("SETUP", "setup"),
        ("FIRST_SEND", "setup"),
        ("BETWEEN", "setup"),
        ("ATTACK", "execution"),
        ("RESULT", "execution"),
        ("AFTER", "impact"),
    ],
)
def test_stage_from_panic_position(marker, stage):
    assert exploit_stage(TEST, panic_at(TEST, marker)) == stage


def test_panic_inside_a_library():
    log = "panicked at /x/.cargo/registry/src/solana-transaction-4.3.0/src/lib.rs:10:5:\nnot enough signers"
    assert exploit_stage(TEST, log) == "setup"  # two sends: the log can't say which one
    one = TEST.replace("send(&mut svm, &[init], &[&a]).unwrap(); // FIRST_SEND", "")
    assert exploit_stage(one, log) == "execution"


def test_panic_in_a_runner_helper_is_setup():
    one = TEST.replace("send(&mut svm, &[init], &[&a]).unwrap(); // FIRST_SEND", "")
    assert exploit_stage(one, "panicked at src/lib.rs:43:41:\nairdrop") == "setup"


def test_send_wrapped_in_a_helper():
    source = """#[test]
fn exploit() {
    prepare();
    pay(&mut svm); // ATTACK
    assert!(false); // AFTER
}
fn pay(svm: &mut LiteSVM) {
    send(svm, &[ix], &[&a]).unwrap(); // INSIDE
}
"""
    assert exploit_stage(source, panic_at(source, "ATTACK")) == "execution"
    assert exploit_stage(source, panic_at(source, "INSIDE")) == "execution"
    assert exploit_stage(source, panic_at(source, "AFTER")) == "impact"


def test_no_panic_or_no_transaction():
    assert exploit_stage(TEST, "no panic here") is None
    source = "#[test]\nfn exploit() {\n    assert!(false); // X\n}\n"
    assert exploit_stage(source, panic_at(source, "X")) == "setup"
