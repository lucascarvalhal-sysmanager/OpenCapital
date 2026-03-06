#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
exec firebase emulators:start --config firebase.json --only auth,firestore,storage
