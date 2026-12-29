#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-XGC-NonCommercial-1.0
set -eo pipefail
source /opt/ros/jazzy/setup.bash
set -u
full='/opt/ros/jazzy/share/fs150_description'
test "$(dpkg-query -W -f='${Version}' ros-jazzy-xgc-fs150-description)" = '0.1.0-4'
test "$(ros2 pkg prefix fs150_description)" = "/opt/ros/jazzy"
for index in packages package_run_dependencies parent_prefix_path; do
  test -f "/opt/ros/jazzy/share/ament_index/resource_index/$index/fs150_description"
done
cd "$(dirname "$0")/../.."
doc='/usr/share/doc/ros-jazzy-xgc-fs150-description'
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
