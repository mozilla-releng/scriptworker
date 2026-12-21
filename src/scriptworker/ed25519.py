#!/usr/bin/env python
"""ed25519 support for scriptworker.

Attributes:
    log (logging.Logger): the log object for the module

"""

import argparse
import base64
import logging
import sys
from binascii import Error as Base64Error

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from scriptworker.constants import DEFAULT_CONFIG
from scriptworker.exceptions import ScriptWorkerEd25519Error
from scriptworker.utils import read_from_file

log = logging.getLogger(__name__)


def ed25519_private_key_from_file(path):
    """Read an ed25519 private key from ``path``, a file containing a base64-encoded seed.

    Args:
        path (str): the path to the file.

    Returns:
        Ed25519PrivateKey: the private key

    Raises:
        ScriptWorkerEd25519Error: if the file can't be read or isn't a valid seed.

    """
    seed = read_from_file(path, exception=ScriptWorkerEd25519Error)
    try:
        return Ed25519PrivateKey.from_private_bytes(base64.b64decode(seed))
    except (UnsupportedAlgorithm, Base64Error) as exc:
        raise ScriptWorkerEd25519Error("Can't create Ed25519PrivateKey from {}: {}!".format(path, str(exc)))


def ed25519_public_key_from_string(string):
    """Create an ed25519 public key from ``string``, which is a seed.

    Args:
        string (str): the string to use as a seed.

    Returns:
        Ed25519PublicKey: the public key

    Raises:
        ScriptWorkerEd25519Error: if ``string`` isn't a valid public key.

    """
    try:
        return Ed25519PublicKey.from_public_bytes(base64.b64decode(string))
    except (UnsupportedAlgorithm, Base64Error) as exc:
        raise ScriptWorkerEd25519Error("Can't create Ed25519PublicKey: {}!".format(str(exc)))


# verify_ed25519_signature_cmdln {{{1
def verify_ed25519_signature_cmdln(args=None, exception=SystemExit):
    """Verify an ed25519 signature from the command line.

    Args:
        args (list, optional): the commandline args to parse. If ``None``, use
            ``sys.argv[1:]``. Defaults to ``None``.
        exception (Exception, optional): the exception to raise on failure.
            Defaults to ``SystemExit``.

    """
    args = args or sys.argv[1:]
    parser = argparse.ArgumentParser(
        description="""Verify an ed25519 signature from the command line.

Given a file and its detached signature, verify that it has been signed with
a valid key. This key can be specified on the command line; otherwise we'll
default to ``config['ed25519_public_keys']``."""
    )
    parser.add_argument("--pubkey", help="path to a base64-encoded ed25519 pubkey, optional")
    parser.add_argument("file_path")
    parser.add_argument("sig_path")
    opts = parser.parse_args(args)
    log = logging.getLogger("scriptworker")
    log.setLevel(logging.DEBUG)
    logging.basicConfig()
    pubkeys = {}
    if opts.pubkey:
        pubkeys["cmdln"] = [read_from_file(opts.pubkey)]
    pubkeys.update(dict(DEFAULT_CONFIG["ed25519_public_keys"]))
    contents = read_from_file(opts.file_path, file_type="binary")
    signature = read_from_file(opts.sig_path, file_type="binary")
    for key_type, seeds in pubkeys.items():
        for seed in seeds:
            try:
                ed25519_public_key_from_string(seed).verify(signature, contents)
            except (InvalidSignature, ScriptWorkerEd25519Error):
                continue
            log.info("Verified good with {} seed {} !".format(key_type, seed))
            sys.exit(0)
    raise exception("This is not a valid signature!")
