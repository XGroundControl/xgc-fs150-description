#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-XGC-NonCommercial-1.0
set -eo pipefail
source /opt/ros/noetic/setup.bash
set -u
full='/opt/ros/noetic/share/fs150_description'
test "$(dpkg-query -W -f='${Version}' ros-noetic-xgc-fs150-description)" = '0.1.0-14'
test "$(rospack find fs150_description)" = "$full"
cd "$(dirname "$0")/../.."
doc='/usr/share/doc/ros-noetic-xgc-fs150-description'
test -s "$doc/copyright"
test -s "$full/urdf/fs150_visual.urdf"
for name in NOTICE LICENSE MODEL_ASSET_NOTICE.md LICENSES/*.txt; do
  cmp "$name" "$full/$name"
done
cmp <(for name in NOTICE MODEL_ASSET_NOTICE.md LICENSE LICENSES/*.txt; do
  printf '\n===== %s =====\n\n' "$name"
  cat "$name"
  printf '\n'
done) "$doc/copyright"
cmp ASSET_SHA256SUMS "$full/ASSET_SHA256SUMS"
cd "$full"
sha256sum --check --quiet ASSET_SHA256SUMS
