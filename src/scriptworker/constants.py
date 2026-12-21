#!/usr/bin/env python
"""scriptworker constants.

Attributes:
    DEFAULT_CONFIG (immutabledict): the default config for scriptworker.  Running configs
        are validated against this.
    STATUSES (dict): maps taskcluster status (string) to exit code (int).

"""

import os
from typing import Any, Dict

from immutabledict import immutabledict

STATUSES = {
    "success": 0,
    "failure": 1,
    "worker-shutdown": 2,
    "malformed-payload": 3,
    "resource-unavailable": 4,
    "internal-error": 5,
    "superseded": 6,
    "intermittent-task": 7,
}

# DEFAULT_CONFIG {{{1
# When making changes to DEFAULT_CONFIG that may be of interest to scriptworker
# instance maintainers, also make changes to ``scriptworker.yaml.tmpl``.
#
# Often DEFAULT_CONFIG changes will require test changes as well.
#
# When adding new complex config, make sure all `list`s are `tuple`s, and all
# `dict`s are `immutabledict`s!  (This should get caught by config tests.)
DEFAULT_CONFIG: immutabledict[str, Any] = immutabledict(
    {
        "taskcluster_root_url": os.environ.get("TASKCLUSTER_ROOT_URL", "https://firefox-ci-tc.services.mozilla.com/"),
        # Worker identification
        "provisioner_id": "test-dummy-provisioner",
        "worker_group": "test-dummy-workers",
        "worker_type": "dummy-worker-myname",
        "worker_id": os.environ.get("SCRIPTWORKER_WORKER_ID", "dummy-worker-myname1"),
        "credentials": immutabledict({"clientId": "...", "accessToken": "...", "certificate": "..."}),
        # Worker log settings
        "log_datefmt": "%Y-%m-%dT%H:%M:%S",
        "log_fmt": "%(asctime)s %(levelname)8s - %(message)s",
        "watch_log_file": False,
        # intervals are expressed in seconds
        "task_max_timeout": 60 * 20,
        # Chain of Trust verification runs before the task script, so task_max_timeout doesn't cover it.
        # On timeout the task is resolved as intermittent-task.
        "cot_max_timeout": 60 * 15,
        "reclaim_interval": 300,
        "poll_interval": 10,
        "sign_key_timeout": 60 * 2,
        "reversed_statuses": immutabledict({245: "intermittent-task", 241: "intermittent-task"}),
        # Report this status on max_timeout. `intermittent-task` will rerun the
        # task automatically. `internal-error` or other will require manual
        # intervention.
        "task_max_timeout_status": STATUSES["failure"],
        "invalid_reclaim_status": STATUSES["intermittent-task"],
        "task_script": ("bash", "-c", "echo foo && sleep 19 && exit 1"),
        # Logging settings
        "verbose": True,
        "log_max_bytes": 0,
        "log_max_backups": 10,
        # Task settings
        "work_dir": "...",
        "log_dir": "...",
        "artifact_dir": "...",
        "task_log_dir": "...",  # set this to ARTIFACT_DIR/public/logs
        "artifact_upload_timeout": 60 * 20,
        "max_concurrent_downloads": 5,
        # chain of trust settings
        "sign_chain_of_trust": True,
        "verify_chain_of_trust": False,  # TODO True
        "verify_cot_signature": False,
        "cot_job_type": "unknown",  # e.g., signing
        "cot_product": None,
        "cot_version": 3,
        "min_cot_version": 2,
        "max_chain_length": 20,
        # Calls to Github API are limited to 60 an hour. Using an API token allows to raise the limit to
        # 5000 per hour. https://developer.github.com/v3/#rate-limiting
        # Scriptworker first tries to obtain a repository scoped token from Taskcluster's auth
        # service, falling back to this token if that fails.
        "github_oauth_token": "",
        # The name of the Github App registered with Taskcluster's auth service, used to obtain
        # a repository scoped token via `auth.githubRepoToken`.
        "github_app_name": "read",
        # ML-DSA-65 settings. If set, chain of trust artifacts are also signed
        # with this post-quantum key (public/chain-of-trust.json.mldsa65.sig).
        "mldsa65_private_key_path": "",
        # Base64-encoded ML-DSA-65 public keys, per worker implementation. When
        # verify_cot_signature is set, every link's ML-DSA-65 signature must
        # verify against one of these, as well as its ed25519 signature.
        #
        # DO NOT RELEASE until the level 3 public keys are added here and every
        # worker pool whose tasks appear in verified chains signs with ML-DSA-65:
        # with empty tuples, chain of trust verification fails for every link.
        "mldsa65_public_keys": immutabledict(
            {
                "docker-worker": tuple([]),
                "generic-worker": tuple([]),
                "scriptworker": tuple([]),
            }
        ),
        # ed25519 settings
        "ed25519_private_key_path": "...",
        "ed25519_public_keys": immutabledict(
            {
                "docker-worker": tuple(
                    [
                        # Dec 2023 rotation (bug 1868558)
                        "kni6ts7z/MRkvs7i6+SF/T6UWj0hAJoHEcrgHB8BBR0=",
                        # Dec 2023 rotation (bug 1868558) - d2g
                        "Kz/aZIVeR6NP8gQU1U+2CCIZqvbd+4QCP6J63lflwik=",
                    ]
                ),
                "generic-worker": tuple(
                    [
                        # Dec 2023 rotation (bug 1868558)
                        "Kz/aZIVeR6NP8gQU1U+2CCIZqvbd+4QCP6J63lflwik=",
                    ]
                ),
                "scriptworker": tuple(
                    [
                        # Aug 2024 rotation (bug 1914904)
                        "KO3FX9JnNga/XViTRBiUMHYnji9Fu3s332sU2lXjSwE=",
                        # Dec 2023 rotation (bug 1868558)
                        "jFmyvf3lQiiX0qIFxal5KgIIq6VpUBTQfAtD6hEi8Ms=",
                    ]
                ),
            }
        ),
        "project_configuration_url": "https://raw.githubusercontent.com/mozilla-releng/fxci-config/main/projects.yml",
        "pushlog_url": "{repo}/json-pushes?changeset={revision}&version=2&full=1",
        "chain_of_trust_hash_algorithm": "sha256",
        "cot_schema_path": os.path.join(os.path.dirname(__file__), "data", "cot_v1_schema.json"),
        # for download url validation.  The regexes need to define a 'filepath'.
        "valid_artifact_rules": (
            immutabledict(
                {
                    "schemes": ("https",),
                    "netlocs": ("queue.taskcluster.net",),
                    "path_regexes": (r"^/v1/task/(?P<taskId>[^/]+)(/runs/\\d+)?/artifacts/(?P<filepath>.*)$",),
                }
            ),
            immutabledict(
                {
                    "schemes": ("https",),
                    "netlocs": (
                        "firefox-ci-tc.services.mozilla.com",
                        "stage.taskcluster.nonprod.cloudops.mozgcp.net",
                    ),
                    "path_regexes": (r"^/api/queue/v1/task/(?P<taskId>[^/]+)(/runs/\\d+)?/artifacts/(?P<filepath>.*)$",),
                }
            ),
        ),
        "scriptworker_provisioners": ("scriptworker-prov-v1", "scriptworker-k8s"),
        # valid hash algorithms for chain of trust artifacts
        "valid_hash_algorithms": ("sha256", "sha512"),
        "cot_product_type": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": "github",
                        "app-services": "github",
                        "enterprise": "github",
                        # Firefox is migrating from hg.mozilla.org to Github (bug 2070846)
                        "firefox": ("hg", "github"),
                        "glean": "github",
                        "mobile": "github",
                        "mozillavpn": "github",
                        "scriptworker": "github",
                        "taskcluster": "github",
                        "thunderbird": "hg",
                        "translations": "github",
                        "xpi": "github",
                    }
                )
            }
        ),
        # decision task cot
        "valid_decision_worker_pools": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": (
                            "adhoc-1/decision",
                            "adhoc-3/decision",
                            "adhoc-1/decision-gcp",
                            "adhoc-3/decision-gcp",
                        ),
                        "app-services": (
                            "app-services-1/decision",
                            "app-services-3/decision",
                            "app-services-1/decision-gcp",
                            "app-services-3/decision-gcp",
                        ),
                        "enterprise": (
                            "enterprise-1/decision",
                            "enterprise-2/decision",
                            "enterprise-3/decision",
                        ),
                        "firefox": (
                            "gecko-1/decision",
                            "gecko-2/decision",
                            "gecko-3/decision",
                            "gecko-1/decision-gcp",
                            "gecko-2/decision-gcp",
                            "gecko-3/decision-gcp",
                        ),
                        "glean": (
                            "glean-1/decision",
                            "glean-3/decision",
                            "glean-1/decision-gcp",
                            "glean-3/decision-gcp",
                        ),
                        "mobile": (
                            "mobile-1/decision",
                            "mobile-3/decision",
                            "mobile-1/decision-gcp",
                            "mobile-3/decision-gcp",
                        ),
                        "mozillavpn": (
                            "mozillavpn-1/decision",
                            "mozillavpn-3/decision",
                            "mozillavpn-1/decision-gcp",
                            "mozillavpn-3/decision-gcp",
                        ),
                        "scriptworker": (
                            "scriptworker-1/decision",
                            "scriptworker-3/decision",
                            "scriptworker-1/decision-gcp",
                            "scriptworker-3/decision-gcp",
                        ),
                        "taskcluster": ("taskcluster-1/decision", "taskcluster-3/decision"),
                        "thunderbird": (
                            "comm-1/decision",
                            "comm-2/decision",
                            "comm-3/decision",
                            "comm-1/decision-gcp",
                            "comm-2/decision-gcp",
                            "comm-3/decision-gcp",
                        ),
                        "translations": (
                            "translations-1/decision",
                            "translations-1/decision-gcp",
                        ),
                        "xpi": (
                            "xpi-1/decision",
                            "xpi-3/decision",
                            "xpi-1/decision-gcp",
                            "xpi-3/decision-gcp",
                        ),
                    }
                )
            }
        ),
        # docker-image cot
        "valid_docker_image_worker_pools": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": (
                            "adhoc-1/images",
                            "adhoc-3/images",
                            "adhoc-1/images-gcp",
                            "adhoc-3/images-gcp",
                        ),
                        "app-services": (
                            "app-services-1/images",
                            "app-services-3/images",
                            "app-services-1/images-gcp",
                            "app-services-3/images-gcp",
                        ),
                        "enterprise": (
                            "enterprise-1/images",
                            "enterprise-2/images",
                            "enterprise-3/images",
                        ),
                        "firefox": (
                            "gecko-1/images",
                            "gecko-2/images",
                            "gecko-3/images",
                            "gecko-1/images-gcp",
                            "gecko-2/images-gcp",
                            "gecko-3/images-gcp",
                        ),
                        "glean": (
                            "glean-1/images",
                            "glean-3/images",
                            "glean-1/images-gcp",
                            "glean-3/images-gcp",
                        ),
                        "mobile": (
                            "mobile-1/images",
                            "mobile-3/images",
                            "mobile-1/images-gcp",
                            "mobile-3/images-gcp",
                        ),
                        "mozillavpn": (
                            "mozillavpn-1/images",
                            "mozillavpn-3/images",
                            "mozillavpn-1/images-gcp",
                            "mozillavpn-3/images-gcp",
                        ),
                        "scriptworker": (
                            "scriptworker-1/images",
                            "scriptworker-3/images",
                            "scriptworker-1/images-gcp",
                            "scriptworker-3/images-gcp",
                        ),
                        "taskcluster": ("taskcluster-1/images", "taskcluster-3/images"),
                        "thunderbird": (
                            "comm-1/images",
                            "comm-2/images",
                            "comm-3/images",
                            "comm-1/images-gcp",
                            "comm-2/images-gcp",
                            "comm-3/images-gcp",
                        ),
                        "translations": (
                            "translations-1/images",
                            "translations-1/images-gcp",
                        ),
                        "xpi": (
                            "xpi-1/images",
                            "xpi-3/images",
                            "xpi-1/images-gcp",
                            "xpi-3/images-gcp",
                        ),
                    }
                )
            }
        ),
        # for trace_back_to_*_tree.  These repos have access to restricted scopes;
        # all other repos are relegated to CI scopes.
        "trusted_vcs_rules": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/mozilla-releng/(?:adhoc-signing|adhoc-manifest))(/|.git|$)"]),
                                }
                            ),
                        ),
                        "app-services": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": (r"^(?P<path>/mozilla/application-services)(/|.git|$)",),
                                }
                            ),
                        ),
                        "enterprise": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": (
                                        r"^(?P<path>/mozilla/enterprise-firefox)(/|.git|$)",
                                        r"^(?P<path>/thunderbird/thunderbird-desktop)(/|.git|$)",
                                    ),
                                }
                            ),
                        ),
                        "firefox": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("hg.mozilla.org",),
                                    "path_regexes": (
                                        r"^(?P<path>/mozilla-(central|unified))(/|$)",
                                        r"^(?P<path>/integration/autoland)(/|$)",
                                        r"^(?P<path>/releases/mozilla-(beta|release|esr\d+))(/|$)",
                                        # bug 1845368: a permanent project branch for testing updates
                                        r"^(?P<path>/projects/(pine|maple|larch|cypress))(/|$)",
                                    ),
                                }
                            ),
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": (r"^(?P<path>/mozilla-firefox/firefox)(/|.git|$)",),
                                }
                            ),
                        ),
                        "glean": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": (r"^(?P<path>/mozilla/glean)(/|.git|$)",),
                                }
                            ),
                        ),
                        "mobile": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/mozilla-mobile/(?:reference-browser))(/|.git|$)"]),
                                }
                            ),
                        ),
                        "mozillavpn": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/mozilla-mobile/(?:mozilla-vpn-client))(/|.git|$)"]),
                                }
                            ),
                        ),
                        "scriptworker": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/mozilla-releng/scriptworker(?:|-scripts))(/|.git|$)"]),
                                }
                            ),
                        ),
                        "taskcluster": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/taskcluster/taskcluster)(/|.git|$)"]),
                                }
                            ),
                        ),
                        # XXX We should also check the mozilla-central tree that is being used.
                        "thunderbird": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("hg.mozilla.org",),
                                    "path_regexes": (
                                        r"^(?P<path>/comm-central)(/|$)",
                                        r"^(?P<path>/integration/comm-autoland)(/|$)",
                                        r"^(?P<path>/releases/comm-(beta|release|esr\d+))(/|$)",
                                    ),
                                }
                            ),
                        ),
                        "translations": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/mozilla/translations)(/|.git|$)"]),
                                }
                            ),
                        ),
                        "xpi": (
                            immutabledict(
                                {
                                    "schemes": ("https", "ssh"),
                                    "netlocs": ("github.com",),
                                    "path_regexes": tuple([r"^(?P<path>/mozilla-extensions/xpi-manifest)(/|.git|$)"]),
                                }
                            ),
                        ),
                    }
                )
            }
        ),
        # XXX While migrating Firefox from hg.mozilla.org to GitHub, graphs are
        # still generated by decision tasks from hg, but some tasks in them
        # clone from the GitHub mirror instead. This maps an hg repo to its
        # GitHub mirror. A task whose source is the mirror of its parent task's
        # repo is treated as coming from the parent's repo; its definition has
        # already been verified against the parent task's graph. Parent
        # (decision/action) tasks themselves are never mapped.
        # Remove this once the migration is complete.
        "hg_git_mirrors": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": immutabledict({}),
                        "app-services": immutabledict({}),
                        "enterprise": immutabledict({}),
                        "firefox": immutabledict(
                            {
                                "/mozilla-central": "/mozilla-firefox/firefox",
                                "/integration/autoland": "/mozilla-firefox/firefox",
                                "/releases/mozilla-beta": "/mozilla-firefox/firefox",
                                "/releases/mozilla-release": "/mozilla-firefox/firefox",
                                "/releases/mozilla-esr115": "/mozilla-firefox/firefox",
                                "/releases/mozilla-esr153": "/mozilla-firefox/firefox",
                            }
                        ),
                        "glean": immutabledict({}),
                        "mobile": immutabledict({}),
                        "mozillavpn": immutabledict({}),
                        "scriptworker": immutabledict({}),
                        "taskcluster": immutabledict({}),
                        "thunderbird": immutabledict({}),
                        "translations": immutabledict({}),
                        "xpi": immutabledict({}),
                    }
                )
            }
        ),
        "valid_tasks_for": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": ("action", "github-issue-comment", "github-pull-request", "github-push"),
                        "app-services": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-push",
                            "github-release",
                        ),
                        "enterprise": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-push",
                            "github-release",
                            "pr-action",
                        ),
                        "firefox": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-pull-request-untrusted",
                            "github-push",
                            "hg-push",
                            "pr-action",
                        ),
                        "glean": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-push",
                            "github-release",
                        ),
                        "mobile": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-pull-request-untrusted",
                            "github-push",
                            "github-release",
                        ),
                        "mozillavpn": (
                            "cron",
                            "github-pull-request",
                            "github-push",
                            "github-release",
                            "action",
                        ),
                        "scriptworker": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-push",
                            "github-release",
                        ),
                        "taskcluster": (
                            "github-pull-request",
                            "github-push",
                        ),
                        "thunderbird": ("hg-push", "cron", "action"),
                        "translations": (
                            "action",
                            "cron",
                            "github-pull-request",
                            "github-push",
                            "pr-action",
                        ),
                        "xpi": (
                            "action",
                            "cron",
                            "github-issue-comment",
                            "github-pull-request",
                            "github-push",
                            "github-release",
                        ),
                    }
                )
            }
        ),
        "official_github_repos_owner": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": "mozilla-releng",
                        "app-services": "mozilla",
                        "enterprise": (
                            "mozilla",
                            "thunderbird",
                        ),
                        "firefox": "mozilla-firefox",
                        "glean": "mozilla",
                        "mobile": "mozilla-mobile",
                        "mozillavpn": "mozilla-mobile",
                        "scriptworker": "mozilla-releng",
                        "taskcluster": "taskcluster",
                        "thunderbird": "",
                        "translations": "mozilla",
                        "xpi": "mozilla-extensions",
                    }
                )
            }
        ),
        # Map scopes to restricted-level
        "cot_restricted_scopes": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": immutabledict({"project:adhoc:signing:cert:release-signing": "adhoc-signing-repos"}),
                        "app-services": immutabledict(
                            {
                                "project:mozilla:app-services:releng:beetmover:bucket:maven-production": "app-services-repo",
                                "project:mozilla:app-services:releng:beetmover:bucket:release": "app-services-repo",
                                "project:mozilla:app-services:releng:signing:cert:release-signing": "app-services-repo",
                            }
                        ),
                        "enterprise": immutabledict(
                            {
                                "project:enterprise:releng:signing:cert:nightly-signing": "enterprise-firefox-repo",
                                "project:enterprise:releng:signing:cert:release-signing": "enterprise-firefox-repo",
                                "project:enterprise:releng:signing:cert:production-signing": "enterprise-firefox-repo",
                                "project:enterprise:releng:signing:cert:fennec-production-signing": "enterprise-firefox-repo",
                            }
                        ),
                        "firefox": immutabledict(
                            {
                                "project:releng:addons.mozilla.org:server:production": "all-release-branches",
                                "project:releng:balrog:server:nightly": "all-nightly-branches",
                                "project:releng:balrog:server:beta": "beta",
                                "project:releng:balrog:server:release": "release",
                                "project:releng:balrog:server:esr": "esr",
                                "project:releng:beetmover:bucket:nightly": "all-nightly-branches",
                                "project:releng:beetmover:bucket:release": "all-release-branches-and-autoland",
                                "project:releng:beetmover:bucket:maven-production": "all-production-branches",
                                "project:releng:beetmover:bucket:maven-nightly-production": "nightly",
                                "project:releng:bouncer:server:production": "all-production-branches",
                                "project:releng:signing:cert:nightly-signing": "all-nightly-branches",
                                "project:releng:signing:cert:release-signing": "all-release-branches",
                                "project:releng:signing:cert:production-signing": "all-production-branches",
                                "project:releng:signing:cert:fennec-production-signing": "beta-or-release",
                                "project:releng:flathub:firefox:beta": "beta",
                                "project:releng:flathub:firefox:stable": "release",
                                "project:releng:flathub:firefox:beta:org.mozilla.firefox": "beta",
                                "project:releng:flathub:firefox:stable:org.mozilla.firefox": "release",
                                "project:releng:googleplay:product:focus-android": "all-production-branches",
                                "project:releng:googleplay:product:fenix": "all-production-branches",
                                "project:releng:ship-it:production": "all-production-branches",
                                "project:releng:treescript:action:push": "all-production-branches-and-autoland",
                                "project:releng:microsoftstore:beta": "beta",
                                "project:releng:microsoftstore:release": "release",
                                # Note that the repositories in the scope are identifiers in Lando
                                # and not necessarily individual repositories. For example, the Lando
                                # "beta" repository is ultimately the `beta` branch of
                                # https://github.com/mozilla-firefox/firefox.
                                "project:releng:lando:repo:autoland": "autoland",
                                "project:releng:lando:repo:nightly": "nightly",
                                "project:releng:lando:repo:beta": "beta",
                                "project:releng:lando:repo:release": "release",
                                "project:releng:lando:repo:esr115": "esr115",
                                "project:releng:lando:repo:esr153": "esr153",
                            }
                        ),
                        "glean": immutabledict({"project:mozilla:glean:releng:beetmover:bucket:maven-production": "glean-repo"}),
                        "mobile": immutabledict(
                            {
                                "project:mobile:reference-browser:releng:googleplay:product:reference-browser": "reference-browser-repo",
                                "project:mobile:reference-browser:releng:signing:cert:release-signing": "reference-browser-repo",
                                "project:mobile:releng:treescript:action:push": "firefox-ios-repo",
                            }
                        ),
                        "mozillavpn": immutabledict(
                            {
                                "project:mozillavpn:releng:signing:cert:nightly-signing": "mozillavpn-repo",
                                "project:mozillavpn:releng:signing:cert:release-signing": "mozillavpn-repo",
                                "project:mozillavpn:releng:googleplay:product:mozillavpn": "mozillavpn-repo",
                                "project:mozillavpn:releng:beetmover:bucket:release": "mozillavpn-repo",
                            }
                        ),
                        "scriptworker": immutabledict(
                            {
                                "project:scriptworker:dockerhub:production": "scriptworker-scripts-repo",
                                "project:scriptworker:pypi:production": "all-production-repos",
                            }
                        ),
                        "taskcluster": immutabledict({"project:taskcluster:releng:signing:cert:release-signing": "taskcluster-repo"}),
                        "thunderbird": immutabledict(
                            {
                                "project:comm:thunderbird:releng:balrog:server:nightly": "all-nightly-branches",
                                "project:comm:thunderbird:releng:balrog:server:beta": "beta",
                                "project:comm:thunderbird:releng:balrog:server:release": "release-or-esr",
                                "project:comm:thunderbird:releng:balrog:server:esr": "esr",
                                "project:comm:thunderbird:releng:beetmover:bucket:nightly": "all-nightly-branches",
                                "project:comm:thunderbird:releng:beetmover:bucket:release": "all-release-branches",
                                "project:comm:thunderbird:releng:bouncer:server:production": "all-nightly-branches",
                                "project:comm:thunderbird:releng:signing:cert:nightly-signing": "all-nightly-branches",
                                "project:comm:thunderbird:releng:signing:cert:release-signing": "all-release-branches",
                                "project:comm:thunderbird:releng:flathub:beta": "beta",
                                "project:comm:thunderbird:releng:flathub:stable": "release-or-esr",
                                "project:comm:thunderbird:releng:flathub:beta:org.mozilla.Thunderbird": "beta",
                                "project:comm:thunderbird:releng:flathub:stable:org.mozilla.Thunderbird": "release-or-esr",
                                "project:comm:thunderbird:releng:flathub:beta:org.mozilla.thunderbird": "beta",
                                "project:comm:thunderbird:releng:flathub:stable:org.mozilla.thunderbird": "release",
                                "project:comm:thunderbird:releng:flathub:stable:org.mozilla.thunderbird_esr": "esr",
                                "project:comm:thunderbird:releng:microsoftstore:beta": "beta",
                                "project:comm:thunderbird:releng:microsoftstore:release": "release",
                                "project:comm:thunderbird:releng:microsoftstore:esr": "esr",
                            }
                        ),
                        "translations": immutabledict(
                            {
                                "project:translations:releng:beetmover:bucket:release": "translations-repo",
                            }
                        ),
                        "xpi": immutabledict(
                            {
                                "project:xpi:signing:cert:release-signing": "xpi-manifest-repo",
                                "project:xpi:releng:github:project:mozilla-extensions/*": "xpi-manifest-repo",
                                "project:xpi:ship-it:production": "xpi-manifest-repo",
                                "project:xpi:beetmover:bucket:release": "xpi-manifest-repo",
                                "project:xpi:balrog:server:release": "xpi-manifest-repo",
                            }
                        ),
                    }
                )
            }
        ),
        # Map restricted-level to trees
        "cot_restricted_trees": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": immutabledict(
                            {
                                "adhoc-signing-repos": (
                                    "/mozilla-releng/adhoc-signing",
                                    "/mozilla-releng/adhoc-manifest",
                                )
                            }
                        ),
                        "app-services": immutabledict({"app-services-repo": ("/mozilla/application-services",)}),
                        "enterprise": immutabledict(
                            {
                                "enterprise-firefox-repo": (
                                    "/mozilla/enterprise-firefox",
                                    "/thunderbird/thunderbird-desktop",
                                )
                            }
                        ),
                        "firefox": immutabledict(
                            {
                                # Which repos can perform release actions?
                                "all-release-branches": (
                                    "/releases/mozilla-beta",
                                    "/releases/mozilla-release",
                                    "/releases/mozilla-esr115",
                                    "/releases/mozilla-esr153",
                                    "/projects/birch",
                                    # Bug 1821839 hneiva using to test hardened signing
                                    "/projects/maple",
                                ),
                                "all-release-branches-and-autoland": (
                                    "/releases/mozilla-beta",
                                    "/releases/mozilla-release",
                                    "/releases/mozilla-esr115",
                                    "/releases/mozilla-esr153",
                                    "/projects/birch",
                                    "/projects/maple",
                                    "/integration/autoland",
                                ),
                                # Limit things like pushapk to just these branches
                                "release": ("/releases/mozilla-release",),
                                "beta": ("/releases/mozilla-beta",),
                                "beta-or-release": (
                                    "/releases/mozilla-beta",
                                    "/releases/mozilla-release",
                                ),
                                "esr115": ("/releases/mozilla-esr115",),
                                "esr153": ("/releases/mozilla-esr153",),
                                "esr": (
                                    "/releases/mozilla-esr115",
                                    "/releases/mozilla-esr153",
                                ),
                                "nightly": ("/mozilla-central",),
                                "autoland": ("/integration/autoland",),
                                # Which repos can do nightly signing?
                                "all-nightly-branches": (
                                    "/mozilla-central",
                                    "/releases/mozilla-unified",
                                    "/releases/mozilla-beta",
                                    "/releases/mozilla-release",
                                    "/releases/mozilla-esr115",
                                    "/releases/mozilla-esr153",
                                    # bug 1845368: a permanent project branch for testing updates
                                    "/projects/pine",
                                    "/projects/larch",
                                    "/projects/maple",
                                    "/projects/cypress",
                                ),
                                "all-production-branches": (
                                    "/mozilla-central",
                                    "/releases/mozilla-beta",
                                    "/releases/mozilla-release",
                                    "/releases/mozilla-esr115",
                                    "/releases/mozilla-esr153",
                                ),
                                "all-production-branches-and-autoland": (
                                    "/mozilla-central",
                                    "/releases/mozilla-beta",
                                    "/releases/mozilla-release",
                                    "/releases/mozilla-esr115",
                                    "/releases/mozilla-esr153",
                                    "/integration/autoland",
                                ),
                            }
                        ),
                        "glean": immutabledict({"glean-repo": ("/mozilla/glean",)}),
                        "mobile": immutabledict(
                            {
                                "reference-browser-repo": ("/mozilla-mobile/reference-browser",),
                                "firefox-ios-repo": ("/mozilla-mobile/firefox-ios",),
                            }
                        ),
                        "mozillavpn": immutabledict({"mozillavpn-repo": ("/mozilla-mobile/mozilla-vpn-client",)}),
                        "scriptworker": immutabledict(
                            {
                                "scriptworker-scripts-repo": ("/mozilla-releng/scriptworker-scripts",),
                                "all-production-repos": (
                                    "/mozilla-releng/scriptworker",
                                    "/mozilla-releng/scriptworker-scripts",
                                ),
                            }
                        ),
                        "taskcluster": immutabledict({"taskcluster-repo": ("/taskcluster/taskcluster",)}),
                        "thunderbird": immutabledict(
                            {
                                "all-release-branches": (
                                    "/releases/comm-beta",
                                    "/releases/comm-release",
                                    "/releases/comm-esr115",
                                    "/releases/comm-esr153",
                                ),
                                "beta": ("/releases/comm-beta",),
                                "release": ("/releases/comm-release",),
                                "release-or-esr": (
                                    "/releases/comm-release",
                                    "/releases/comm-esr115",
                                    "/releases/comm-esr153",
                                ),
                                "esr": ("/releases/comm-esr115", "/releases/comm-esr153"),
                                "all-nightly-branches": (
                                    "/comm-central",
                                    "/releases/comm-beta",
                                    "/releases/comm-release",
                                    "/releases/comm-esr115",
                                    "/releases/comm-esr153",
                                ),
                                "nightly": ("/comm-central",),
                                "autoland": ("/integration/comm-autoland",),
                            }
                        ),
                        "translations": immutabledict(
                            {
                                "translations-repo": ("/mozilla/translations",),
                            }
                        ),
                        "xpi": immutabledict({"xpi-manifest-repo": ("/mozilla-extensions/xpi-manifest",)}),
                    }
                )
            }
        ),
        "prebuilt_docker_image_task_types": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "app-services": "any",  # all allowed
                        "adhoc": "any",  # all allowed
                        "enterprise": ("decision", "action", "docker-image"),
                        "firefox": ("decision", "action", "docker-image"),
                        "glean": "any",  # all allowed
                        # XXX now that we're on taskgraph, we should limit these.
                        "mobile": "any",  # all allowed
                        "mozillavpn": "any",  # all allowed
                        "scriptworker": ("decision", "action", "docker-image"),
                        "taskcluster": ("decision", "action", "docker-image"),
                        "thunderbird": ("decision", "action", "docker-image"),
                        "translations": "any",  # all allowed
                        "xpi": "any",  # all allowed
                    }
                )
            }
        ),
        "source_env_prefix": immutabledict(
            {
                "by-cot-product": immutabledict(
                    {
                        "adhoc": "ADHOC",
                        "app-services": "APPSERVICES",
                        "enterprise": "GECKO",
                        "firefox": "GECKO",
                        "glean": "GLEAN",
                        "mobile": "MOBILE",
                        "mozillavpn": "MOZILLAVPN",
                        "scriptworker": "SCRIPTWORKER",
                        "taskcluster": "TASKCLUSTER",
                        "thunderbird": "COMM",
                        "translations": "TRANSLATIONS",
                        "xpi": "XPI",
                    }
                )
            }
        ),
    }
)


# get_reversed_statuses {{{1
def get_reversed_statuses(context: Any) -> Dict[int, str]:
    """Return a mapping of exit codes to status strings.

    Args:
        context (scriptworker.context.Context): the scriptworker context

    Returns:
        dict: the mapping of exit codes to status strings.

    """
    _rev = {v: k for k, v in STATUSES.items()}
    _rev.update(dict(context.config["reversed_statuses"]))
    return _rev
