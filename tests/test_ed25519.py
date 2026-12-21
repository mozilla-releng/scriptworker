import os

import pytest
from cryptography.exceptions import InvalidSignature

import scriptworker.ed25519 as swed25519
from scriptworker.exceptions import ScriptWorkerEd25519Error
from scriptworker.utils import read_from_file

ED25519_DIR = os.path.join(os.path.dirname(__file__), "data", "ed25519")


def _public_key(path):
    return swed25519.ed25519_public_key_from_string(read_from_file(path))


def test_from_file():
    privkey = swed25519.ed25519_private_key_from_file(os.path.join(ED25519_DIR, "scriptworker_private_key"))
    pubkey = _public_key(os.path.join(ED25519_DIR, "scriptworker_public_key"))
    assert privkey.public_key().public_bytes_raw() == pubkey.public_bytes_raw()


def test_bad_file():
    with pytest.raises(ScriptWorkerEd25519Error):
        swed25519.ed25519_private_key_from_file(os.path.join(ED25519_DIR, "foo.json"))


def test_sign():
    privkey = swed25519.ed25519_private_key_from_file(os.path.join(ED25519_DIR, "scriptworker_private_key"))
    binary_contents = read_from_file(os.path.join(ED25519_DIR, "foo.json"), file_type="binary")
    detached_sig = read_from_file(os.path.join(ED25519_DIR, "foo.json.scriptworker.sig"), file_type="binary")
    assert privkey.sign(binary_contents) == detached_sig


@pytest.mark.parametrize(
    "unsigned_path, signature_path, public_key_path, raises",
    (
        (
            # Good
            os.path.join(ED25519_DIR, "foo.json"),
            os.path.join(ED25519_DIR, "foo.json.scriptworker.sig"),
            os.path.join(ED25519_DIR, "scriptworker_public_key"),
            False,
        ),
        (
            # Bad verify key
            os.path.join(ED25519_DIR, "foo.json"),
            os.path.join(ED25519_DIR, "foo.json.scriptworker.sig"),
            os.path.join(ED25519_DIR, "docker-worker_public_key"),
            True,
        ),
    ),
)
def test_verify_ed25519_signature(unsigned_path, signature_path, public_key_path, raises):
    pubkey = _public_key(public_key_path)
    contents = read_from_file(unsigned_path, file_type="binary")
    sig = read_from_file(signature_path, file_type="binary")
    if raises:
        with pytest.raises(InvalidSignature):
            pubkey.verify(sig, contents)
    else:
        pubkey.verify(sig, contents)


def test_bad_ed25519_public_key_from_string():
    with pytest.raises(ScriptWorkerEd25519Error):
        swed25519.ed25519_public_key_from_string("bad_base64_string")


@pytest.mark.parametrize(
    "pubkey_path, file_path, sig_path, exception",
    (
        (
            os.path.join(ED25519_DIR, "scriptworker_public_key"),
            os.path.join(ED25519_DIR, "foo.json"),
            os.path.join(ED25519_DIR, "foo.json.scriptworker.sig"),
            SystemExit,
        ),
        (None, os.path.join(ED25519_DIR, "foo.json"), os.path.join(ED25519_DIR, "foo.json.scriptworker.sig"), ScriptWorkerEd25519Error),
    ),
)
def test_ed25519_cmdln(pubkey_path, file_path, sig_path, exception):
    args = []
    if pubkey_path is not None:
        args.extend(["--pubkey", pubkey_path])
    args.extend([file_path, sig_path])
    with pytest.raises(exception):
        swed25519.verify_ed25519_signature_cmdln(args=args, exception=ScriptWorkerEd25519Error)
