#!/usr/bin/env bash
# Download an actionlint release binary and verify it against the published
# checksums file before using it.
#
# Environment:
#   ACTIONLINT_VERSION  release version, with or without a leading "v"
#   RUNNER_TEMP         per job scratch directory (defaults to TMPDIR or /tmp)
#   GITHUB_PATH         file that adds a directory to PATH for later steps
#   GITHUB_OUTPUT       file that sets step outputs
set -euo pipefail

version="${ACTIONLINT_VERSION:-}"
version="${version#v}"

if [[ ! "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "::error::actionlint-version must be a release version such as 1.7.12, got '${ACTIONLINT_VERSION:-<empty>}'"
  exit 2
fi

case "$(uname -s)" in
  Linux) platform=linux ;;
  Darwin) platform=darwin ;;
  *)
    echo "::error::unsupported operating system '$(uname -s)'. This action supports Linux and macOS runners."
    exit 2
    ;;
esac

case "$(uname -m)" in
  x86_64 | amd64) platform_arch=amd64 ;;
  aarch64 | arm64) platform_arch=arm64 ;;
  armv6* | armv7*) platform_arch=armv6 ;;
  i386 | i686) platform_arch=386 ;;
  *)
    echo "::error::unsupported architecture '$(uname -m)'. This action supports amd64, arm64, armv6 and 386."
    exit 2
    ;;
esac

if command -v sha256sum > /dev/null 2>&1; then
  sha256=(sha256sum)
elif command -v shasum > /dev/null 2>&1; then
  sha256=(shasum -a 256)
else
  echo "::error::neither sha256sum nor shasum is available, cannot verify the download."
  exit 2
fi

archive="actionlint_${version}_${platform}_${platform_arch}.tar.gz"
base="https://github.com/rhysd/actionlint/releases/download/v${version}"
work="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/actionlint-${version}"

mkdir -p "$work"

echo "Downloading ${base}/${archive}"
if ! curl -fsSL --retry 3 --retry-delay 2 -o "${work}/${archive}" "${base}/${archive}"; then
  echo "::error::failed to download ${base}/${archive}. Check that ${version} is a published actionlint release."
  exit 1
fi
if ! curl -fsSL --retry 3 --retry-delay 2 -o "${work}/checksums.txt" "${base}/actionlint_${version}_checksums.txt"; then
  echo "::error::failed to download the checksums file for ${version}."
  exit 1
fi

expected="$(awk -v file="$archive" '$2 == file { print $1 }' "${work}/checksums.txt")"
if [[ -z "$expected" ]]; then
  echo "::error::the published checksums file has no entry for ${archive}."
  exit 1
fi

actual="$("${sha256[@]}" "${work}/${archive}" | awk '{ print $1 }')"
if [[ "$actual" != "$expected" ]]; then
  echo "::error::checksum mismatch for ${archive}: expected ${expected}, got ${actual}"
  exit 1
fi

tar -xzf "${work}/${archive}" -C "$work" actionlint
chmod +x "${work}/actionlint"

if [[ -n "${GITHUB_PATH:-}" ]]; then
  echo "$work" >> "$GITHUB_PATH"
fi
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  echo "executable=${work}/actionlint" >> "$GITHUB_OUTPUT"
fi

echo "actionlint ${version} installed at ${work}/actionlint"
