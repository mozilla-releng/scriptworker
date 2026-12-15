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

import argparse
import base64
import logging
import sys
from binascii import Error as Base64Error

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey, MLDSA65PublicKey

from scriptworker.constants import DEFAULT_CONFIG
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


def verify_mldsa65_signature_cmdln(args=None, exception=SystemExit):
    """Verify an ML-DSA-65 chain of trust signature from the command line.

    Args:
        args (list, optional): the commandline args to parse. If ``None``, use
            ``sys.argv[1:]``. Defaults to ``None``.
        exception (Exception, optional): the exception to raise on failure.
            Defaults to ``SystemExit``.

    """
    args = args or sys.argv[1:]
    parser = argparse.ArgumentParser(
        description="""Verify an ML-DSA-65 chain of trust signature from the command line.

Given a file and its detached signature, verify that it has been signed with a
valid key, using the chain of trust context string. This key can be specified
on the command line; otherwise we'll default to ``config['mldsa65_public_keys']``."""
    )
    parser.add_argument("--pubkey", help="path to a base64-encoded ML-DSA-65 public key, optional")
    parser.add_argument("file_path")
    parser.add_argument("sig_path")
    opts = parser.parse_args(args)
    log = logging.getLogger("scriptworker")
    log.setLevel(logging.DEBUG)
    logging.basicConfig()
    pubkeys = {}
    if opts.pubkey:
        pubkeys["cmdln"] = [read_from_file(opts.pubkey)]
    pubkeys.update(dict(DEFAULT_CONFIG["mldsa65_public_keys"]))
    contents = read_from_file(opts.file_path, file_type="binary")
    signature = read_from_file(opts.sig_path, file_type="binary")
    for key_type, key_strings in pubkeys.items():
        for key_string in key_strings:
            try:
                mldsa65_public_key_from_string(key_string).verify(signature, contents, MLDSA65_SIGNATURE_CONTEXT)
            except InvalidSignature:
                continue
            log.info("Verified good with {} key {}... !".format(key_type, key_string[:16]))
            sys.exit(0)
    raise exception("This is not a valid signature!")
