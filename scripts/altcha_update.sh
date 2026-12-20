#! /bin/bash
set -euo pipefail

# Usage: scripts/altcha_update.sh [version], defaults to latest npm release

ALTCHA_PY="base/altcha.py"
STATIC_DIR="base/static/altcha"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

json_get() {
    python3 -c 'import json,sys; d=json.load(sys.stdin)
for k in sys.argv[1].split("."): d=(d or {}).get(k)
print(d or "")' "$1"
}

# npm_fetch <package> <version|latest> <dest dir>, prints resolved version
npm_fetch() {
    local meta tarball_integrity
    meta="$(curl -fsSL "https://registry.npmjs.org/$1/$2")"
    curl -fsSL -o "$TMP/$1.tgz" "$(json_get dist.tarball <<<"$meta")"
    tarball_integrity="sha512-$(openssl dgst -sha512 -binary "$TMP/$1.tgz" | base64 -w0)"
    if [ "$tarball_integrity" != "$(json_get dist.integrity <<<"$meta")" ]; then
        echo "$1 tarball integrity mismatch" >&2
        exit 1
    fi
    mkdir -p "$3"
    tar -xzf "$TMP/$1.tgz" -C "$3"
    json_get version <<<"$meta"
}

VERSION="$(npm_fetch altcha "${1:-latest}" "$TMP/altcha")"
PKG="$TMP/altcha/package"
OUT="$STATIC_DIR/$VERSION"

WIDGET_INTEGRITY="sha384-$(openssl dgst -sha384 -binary "$PKG/dist/main/altcha.i18n.min.js" | base64 -w0)"

rm -rf "$STATIC_DIR"
mkdir -p "$OUT"
cp "$PKG/LICENSE.txt" "$OUT/LICENSE.txt"

BANNER=" * ALTCHA $VERSION scrypt worker (https://github.com/altcha-org/altcha)
 * $(grep -m1 '^Copyright' "$PKG/LICENSE.txt"), @license MIT, see LICENSE.txt"

HASH_WASM_RANGE="$(json_get dependencies.hash-wasm <"$PKG/package.json")"
if [ -n "$HASH_WASM_RANGE" ]; then
    npm_fetch hash-wasm latest "$TMP/hash-wasm" >/dev/null
    cp "$TMP/hash-wasm/package/LICENSE" "$OUT/LICENSE.hash-wasm.txt"
    BANNER="$BANNER
 * Includes hash-wasm $HASH_WASM_RANGE (https://github.com/Daninet/hash-wasm)
 * $(grep -m1 '^Copyright' "$OUT/LICENSE.hash-wasm.txt"), @license MIT, see LICENSE.hash-wasm.txt"
fi

{
    printf '/*!\n%s\n */\n' "$BANNER"
    cat "$PKG/dist/workers/scrypt.js"
} >"$OUT/scrypt.js"

sed -i -E \
    -e "s|^ALTCHA_WIDGET_VERSION = \".*\"|ALTCHA_WIDGET_VERSION = \"$VERSION\"|" \
    -e "s|\"sha384-[A-Za-z0-9+/=]+\"|\"$WIDGET_INTEGRITY\"|" \
    "$ALTCHA_PY"

echo "altcha widget updated to $VERSION ($WIDGET_INTEGRITY)"
echo "run collectstatic and check the widget on login/register pages"
