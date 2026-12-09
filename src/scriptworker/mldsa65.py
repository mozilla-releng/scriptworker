#!/usr/bin/env python
"""ML-DSA-65 (FIPS 204) support for scriptworker chain of trust signatures.

ML-DSA-65 is a post-quantum signature scheme. Chain of trust artifacts are
signed with it in addition to ed25519 (``public/chain-of-trust.json.mldsa65.sig``
alongside ``public/chain-of-trust.json.sig``), so that forging one requires
breaking both. This matches generic-worker's implementation.

Keys are stored like ed25519 keys: private keys as base64-encoded 32 byte
seeds, public keys as base64-encoded raw public keys. Sign and verify with the
``cryptography`` key objects directly, always passing
``MLDSA65_SIGNATURE_CONTEXT``.

Attributes:
    MLDSA65_SIGNATURE_CONTEXT (bytes): the FIPS 204 context string used for all
        chain of trust ML-DSA-65 signatures. Signatures don't verify without it.

"""

import base64
from binascii import Error as Base64Error

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey, MLDSA65PublicKey

from scriptworker.exceptions import ScriptWorkerMLDSA65Error
from scriptworker.utils import read_from_file

MLDSA65_SIGNATURE_CONTEXT = b"taskcluster-chain-of-trust-v1"


def mldsa65_private_key_from_file(path):
    """Read an ML-DSA-65 private key from ``path``, a file containing a base64-encoded seed.

    Args:
        path (str): the path to the file.

    Returns:
        MLDSA65PrivateKey: the private key

    Raises:
        ScriptWorkerMLDSA65Error: if the file can't be read or isn't a valid seed.

    """
    seed = read_from_file(path, exception=ScriptWorkerMLDSA65Error)
    try:
        return MLDSA65PrivateKey.from_seed_bytes(base64.b64decode(seed.strip()))
    except (UnsupportedAlgorithm, Base64Error, ValueError) as exc:
        raise ScriptWorkerMLDSA65Error("Can't create MLDSA65PrivateKey from {}: {}!".format(path, str(exc)))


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
