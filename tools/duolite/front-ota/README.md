# Lite private direct-root update channel

The independent build inherits two clients. PS31 still looked up the recovery branch in the active signed client. The legacy shell client used the repository releases API. Both now use the same fixed GitHub branch as the independent public sources. Their index caches have new names. User packages and the existing update locks are preserved.

On an expendable copy of the trusted PS31 stage, run once before regenerating source receipts and rebuilding the complete root. Set TOOLS to this directory. The test directory QA contains the existing private direct package tests alongside their updater sources. Discard any partially patched staging copy after failure.

    python3 -B "$TOOLS/fix.py" ROOT/usr/libexec/banana
    python3 -B "$TOOLS/fix.py" QA
    python3 -B "$TOOLS/test-feed.py" ROOT
    python3 -B "$TOOLS/test-compact.py" QA

Run the original direct package, standard wrapper and signed rollback suites too. Confirm the rebuilt read-only root carries byte-identical tested scripts. The compact fixture changes metadata representation only. It generates test keys in a temporary directory and does not use release keys or network access.

The direct installer still requires the matching Lite profile, card identity, authenticated manifest, package hashes, inactive slot and rollback evidence. The branch intentionally has no published release. An empty list is a valid response. This change does not authorize migration from another branch or make the shared SM7750 image eligible.

## First update from a factory card

The initial BLS entry uses /Image and a DTB under /dtbs/qcom. The older B
partition has no entry in the initial boot menu. The first update retains
the running kernel and DTB and builds a recovery entry before writing B.

For the private PS31 helper, apply recovery.patch with patch --fuzz=0 -p1
in the staged usr/libexec/banana directory and repeat for the private test
copy. The public update-duolite-boot already includes this check.

    python3 -B "$TOOLS/test-factory.py" RAW_IMG EXTRACTED_HELPER

Use only a trusted, regular raw image file and the matching shell helper.
The test uses sfdisk and mcopy for reads. It redirects BLS and kernel writes
to a temporary directory, rejects stale saved kernel and DTB copies, then
checks the factory kernel and DTB byte for byte and simulates A to B to A
with placeholder B files. It does not run OpenABL or interrupt power.
