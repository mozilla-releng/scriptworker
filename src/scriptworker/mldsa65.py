#!/usr/bin/env python
"""ML-DSA-65 (FIPS 204) support for scriptworker chain of trust signatures.

ML-DSA-65 is a post-quantum signature scheme. Chain of trust artifacts are
signed with it in addition to ed25519 (``public/chain-of-trust.json.mldsa65.sig``
alongside ``public/chain-of-trust.json.sig``), so that forging one requires
breaking both. This matches generic-worker's implementation.

Keys are stored like ed25519 keys: private keys as base64-encoded 32 byte
seeds, public keys as base64-encoded raw public keys.

Attributes:
    MLDSA65_SIGNATURE_CONTEXT (bytes): the FIPS 204 context string used for all
        chain of trust ML-DSA-65 signatures. Signatures don't verify without it.

"""

import base64
import functools
from binascii import Error as Base64Error

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey, MLDSA65PublicKey

from scriptworker.exceptions import ScriptWorkerException, ScriptWorkerMLDSA65Error
from scriptworker.utils import read_from_file

MLDSA65_SIGNATURE_CONTEXT = b"taskcluster-chain-of-trust-v1"


def mldsa65_private_key_from_string(string):
    """Create an ML-DSA-65 private key from ``string``, a base64-encoded seed.

    Args:
        string (str): the base64-encoded 32 byte seed.

    Returns:
        MLDSA65PrivateKey: the private key

    Raises:
        ScriptWorkerMLDSA65Error: if ``string`` isn't a valid seed.

    """
    try:
        return MLDSA65PrivateKey.from_seed_bytes(base64.b64decode(string.strip()))
    except (UnsupportedAlgorithm, Base64Error, ValueError) as exc:
        raise ScriptWorkerMLDSA65Error("Can't create MLDSA65PrivateKey: {}!".format(str(exc)))


def mldsa65_public_key_from_string(string):
    """Create an ML-DSA-65 public key from ``string``, a base64-encoded raw public key.

    Args:
        string (str): the base64-encoded public key.

    Returns:
        MLDSA65PublicKey: the public key

    Raises:
        ScriptWorkerMLDSA65Error: if ``string`` isn't a valid public key.

    """
    try:
        return MLDSA65PublicKey.from_public_bytes(base64.b64decode(string.strip()))
    except (UnsupportedAlgorithm, Base64Error, ValueError) as exc:
        raise ScriptWorkerMLDSA65Error("Can't create MLDSA65PublicKey: {}!".format(str(exc)))


def _mldsa65_key_from_file(fn, path):
    """Create an ML-DSA-65 key from the contents of ``path``.

    Args:
        fn (callable): the function to call with the contents from ``path``
        path (str): the file path to the base64-encoded key.

    Returns:
        obj: the appropriate key type from ``path``

    Raises:
        ScriptWorkerMLDSA65Error

    """
    try:
        return fn(read_from_file(path, exception=ScriptWorkerMLDSA65Error))
    except ScriptWorkerException as exc:
        raise ScriptWorkerMLDSA65Error("Failed calling {} for {}: {}!".format(fn, path, str(exc)))


mldsa65_private_key_from_file = functools.partial(_mldsa65_key_from_file, mldsa65_private_key_from_string)
mldsa65_public_key_from_file = functools.partial(_mldsa65_key_from_file, mldsa65_public_key_from_string)


def mldsa65_public_key_to_string(key):
    """Convert an ML-DSA-65 public key to a base64-encoded string.

    Args:
        key (MLDSA65PublicKey): the key.

    Returns:
        str: the base64-encoded raw public key

    """
    return base64.b64encode(key.public_bytes_raw()).decode("utf-8")


def sign_mldsa65(private_key, contents):
    """Create a detached ML-DSA-65 chain of trust signature of ``contents``.

    Args:
        private_key (MLDSA65PrivateKey): the signing key.
        contents (bytes): the contents to sign.

    Returns:
        bytes: the signature

    """
    return private_key.sign(contents, MLDSA65_SIGNATURE_CONTEXT)


def verify_mldsa65_signature(public_key, contents, signature, message):
    """Verify that ``signature`` comes from ``public_key`` and ``contents``.

    Args:
        public_key (MLDSA65PublicKey): the key to verify the signature
        contents (bytes): the contents that was signed
        signature (bytes): the signature to verify
        message (str): the error message to raise.

    Raises:
        ScriptWorkerMLDSA65Error: on failure

    """
    try:
        public_key.verify(signature, contents, MLDSA65_SIGNATURE_CONTEXT)
    except InvalidSignature as exc:
        raise ScriptWorkerMLDSA65Error(message % {"exc": str(exc) or "invalid signature"})
