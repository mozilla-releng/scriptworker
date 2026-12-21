import base64
import os

import pytest
from cryptography.exceptions import InvalidSignature

import scriptworker.mldsa65 as swmldsa65
from scriptworker.exceptions import ScriptWorkerMLDSA65Error
from scriptworker.utils import read_from_file

MLDSA65_DIR = os.path.join(os.path.dirname(__file__), "data", "mldsa65")


def _path(name):
    return os.path.join(MLDSA65_DIR, name)


def _public_key(name):
    return swmldsa65.mldsa65_public_key_from_string(read_from_file(_path(name)))


def test_private_key_matches_public_key():
    privkey = swmldsa65.mldsa65_private_key_from_file(_path("scriptworker_private_key"))
    assert privkey.public_key().public_bytes_raw() == _public_key("scriptworker_public_key").public_bytes_raw()


def test_private_key_ignores_surrounding_whitespace(tmp_path):
    path = tmp_path / "key"
    path.write_text(read_from_file(_path("scriptworker_private_key")) + "\n")
    swmldsa65.mldsa65_private_key_from_file(str(path))


@pytest.mark.parametrize("content", ("not base64!", base64.b64encode(b"too short").decode()))
def test_bad_private_key_file(tmp_path, content):
    path = tmp_path / "key"
    path.write_text(content)
    with pytest.raises(ScriptWorkerMLDSA65Error):
        swmldsa65.mldsa65_private_key_from_file(str(path))


def test_missing_private_key_file():
    with pytest.raises(ScriptWorkerMLDSA65Error):
        swmldsa65.mldsa65_private_key_from_file(_path("nonexistent"))


@pytest.mark.parametrize("string", ("not base64!", base64.b64encode(b"too short").decode()))
def test_bad_public_key_string(string):
    with pytest.raises(ScriptWorkerMLDSA65Error):
        swmldsa65.mldsa65_public_key_from_string(string)


def test_signature_requires_context():
    """Signatures are bound to the chain of trust context string."""
    privkey = swmldsa65.mldsa65_private_key_from_file(_path("scriptworker_private_key"))
    contents = read_from_file(_path("foo.json"), file_type="binary")
    signature = privkey.sign(contents, swmldsa65.MLDSA65_SIGNATURE_CONTEXT)
    privkey.public_key().verify(signature, contents, swmldsa65.MLDSA65_SIGNATURE_CONTEXT)
    with pytest.raises(InvalidSignature):
        privkey.public_key().verify(signature, contents)


@pytest.mark.parametrize(
    "unsigned_name, public_key_name, valid",
    (
        # Signed by generic-worker's Go implementation (crypto/mldsa), so this
        # also checks Go/Python interoperability, including the context string
        ("foo.json", "generic-worker_public_key", True),
        # Wrong public key
        ("foo.json", "scriptworker_public_key", False),
        # Modified contents
        ("generic-worker_public_key", "generic-worker_public_key", False),
    ),
)
def test_generic_worker_signature(unsigned_name, public_key_name, valid):
    contents = read_from_file(_path(unsigned_name), file_type="binary")
    signature = read_from_file(_path("foo.json.generic-worker.mldsa65.sig"), file_type="binary")
    public_key = _public_key(public_key_name)
    if valid:
        public_key.verify(signature, contents, swmldsa65.MLDSA65_SIGNATURE_CONTEXT)
    else:
        with pytest.raises(InvalidSignature):
            public_key.verify(signature, contents, swmldsa65.MLDSA65_SIGNATURE_CONTEXT)


@pytest.mark.parametrize(
    "pubkey_name, file_name, exception",
    (
        # Good
        ("generic-worker_public_key", "foo.json", SystemExit),
        # Wrong public key
        ("scriptworker_public_key", "foo.json", ScriptWorkerMLDSA65Error),
        # Modified contents
        ("generic-worker_public_key", "generic-worker_public_key", ScriptWorkerMLDSA65Error),
    ),
)
def test_mldsa65_cmdln(pubkey_name, file_name, exception):
    args = ["--pubkey", _path(pubkey_name), _path(file_name), _path("foo.json.generic-worker.mldsa65.sig")]
    with pytest.raises(exception) as excinfo:
        swmldsa65.verify_mldsa65_signature_cmdln(args=args, exception=ScriptWorkerMLDSA65Error)
    if exception is SystemExit:
        assert excinfo.value.code == 0


def test_mldsa65_cmdln_defaults_to_configured_keys(mocker):
    args = [_path("foo.json"), _path("foo.json.generic-worker.mldsa65.sig")]
    mocker.patch.object(swmldsa65, "DEFAULT_CONFIG", {"mldsa65_public_keys": {"generic-worker": (read_from_file(_path("scriptworker_public_key")),)}})
    with pytest.raises(ScriptWorkerMLDSA65Error):
        swmldsa65.verify_mldsa65_signature_cmdln(args=args, exception=ScriptWorkerMLDSA65Error)
    mocker.patch.object(swmldsa65, "DEFAULT_CONFIG", {"mldsa65_public_keys": {"generic-worker": (read_from_file(_path("generic-worker_public_key")),)}})
    with pytest.raises(SystemExit) as excinfo:
        swmldsa65.verify_mldsa65_signature_cmdln(args=args, exception=ScriptWorkerMLDSA65Error)
    assert excinfo.value.code == 0
