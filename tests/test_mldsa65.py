import base64
import os

import pytest

import scriptworker.mldsa65 as swmldsa65
from scriptworker.exceptions import ScriptWorkerMLDSA65Error
from scriptworker.utils import read_from_file

MLDSA65_DIR = os.path.join(os.path.dirname(__file__), "data", "mldsa65")


def _path(name):
    return os.path.join(MLDSA65_DIR, name)


def test_from_file():
    privkey = swmldsa65.mldsa65_private_key_from_file(_path("scriptworker_private_key"))
    pubkey = swmldsa65.mldsa65_public_key_from_file(_path("scriptworker_public_key"))
    pubkey_string = read_from_file(_path("scriptworker_public_key"))
    assert swmldsa65.mldsa65_public_key_to_string(privkey.public_key()) == pubkey_string
    assert swmldsa65.mldsa65_public_key_to_string(pubkey) == pubkey_string


def test_from_string_ignores_surrounding_whitespace():
    seed = read_from_file(_path("scriptworker_private_key"))
    swmldsa65.mldsa65_private_key_from_string(seed + "\n")


@pytest.mark.parametrize(
    "fn, string",
    (
        (swmldsa65.mldsa65_private_key_from_string, "not base64!"),
        (swmldsa65.mldsa65_private_key_from_string, base64.b64encode(b"too short").decode()),
        (swmldsa65.mldsa65_public_key_from_string, base64.b64encode(b"too short").decode()),
    ),
)
def test_bad_key_string(fn, string):
    with pytest.raises(ScriptWorkerMLDSA65Error):
        fn(string)


def test_bad_file():
    with pytest.raises(ScriptWorkerMLDSA65Error):
        swmldsa65.mldsa65_private_key_from_file(_path("nonexistent"))


def test_sign_and_verify():
    privkey = swmldsa65.mldsa65_private_key_from_file(_path("scriptworker_private_key"))
    pubkey = swmldsa65.mldsa65_public_key_from_file(_path("scriptworker_public_key"))
    contents = read_from_file(_path("foo.json"), file_type="binary")
    signature = swmldsa65.sign_mldsa65(privkey, contents)
    swmldsa65.verify_mldsa65_signature(pubkey, contents, signature, "bad: %(exc)s")


def test_signature_requires_context():
    """Signatures are bound to the chain of trust context string."""
    privkey = swmldsa65.mldsa65_private_key_from_file(_path("scriptworker_private_key"))
    contents = read_from_file(_path("foo.json"), file_type="binary")
    signature = swmldsa65.sign_mldsa65(privkey, contents)
    with pytest.raises(Exception):
        privkey.public_key().verify(signature, contents)


@pytest.mark.parametrize(
    "unsigned_path, signature_path, public_key_path, raises",
    (
        # Good: signed by generic-worker's Go implementation (crypto/mldsa), so
        # this also checks Go/Python interoperability, including the context string
        ("foo.json", "foo.json.generic-worker.mldsa65.sig", "generic-worker_public_key", False),
        # Bad verify key
        ("foo.json", "foo.json.generic-worker.mldsa65.sig", "scriptworker_public_key", True),
        # Modified contents
        ("generic-worker_public_key", "foo.json.generic-worker.mldsa65.sig", "generic-worker_public_key", True),
    ),
)
def test_verify_mldsa65_signature(unsigned_path, signature_path, public_key_path, raises):
    pubkey = swmldsa65.mldsa65_public_key_from_file(_path(public_key_path))
    contents = read_from_file(_path(unsigned_path), file_type="binary")
    signature = read_from_file(_path(signature_path), file_type="binary")
    if raises:
        with pytest.raises(ScriptWorkerMLDSA65Error):
            swmldsa65.verify_mldsa65_signature(pubkey, contents, signature, "bad: %(exc)s")
    else:
        swmldsa65.verify_mldsa65_signature(pubkey, contents, signature, "bad: %(exc)s")
