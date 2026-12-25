# Lite private direct-root update channel

The independent build inherits two clients. PS31 still looked up the recovery branch in the active signed client. The legacy shell client used the repository releases API. Both now use the same fixed GitHub branch as the independent public sources. Their index caches have new names. User packages and the existing update locks are preserved.

On an expendable copy of the trusted PS31 stage, run once before regenerating source receipts and rebuilding the complete root. Set TOOLS to this directory. The test directory QA contains the existing private direct package tests alongside their updater sources. Discard any partially patched staging copy after failure.

    python3 -B "$TOOLS/fix.py" ROOT/usr/libexec/banana
    python3 -B "$TOOLS/fix.py" QA
    python3 -B "$TOOLS/test-feed.py" ROOT
    python3 -B "$TOOLS/test-compact.py" QA

Run the original direct package, standard wrapper and signed rollback suites too. Confirm the rebuilt read-only root carries byte-identical tested scripts. The compact fixture changes metadata representation only. It generates test keys in a temporary directory and does not use release keys or network access.

The direct installer still requires the matching Lite profile, card identity, authenticated manifest, package hashes, inactive slot and rollback evidence. The branch intentionally has no published release. An empty list is a valid response. This change does not authorize migration from another branch or make the shared SM7750 image eligible.
