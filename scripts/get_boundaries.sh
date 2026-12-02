#!/usr/bin/env bash
# Download simplified admin boundaries (geoBoundaries gbOpen) for Haiti and the Philippines.
set -euo pipefail
mkdir -p boundaries
for c in HTI PHL; do
  for l in ADM1 ADM2 ADM3; do
    curl -sSL -o "boundaries/$c-$l.geojson" \
      "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/$l/geoBoundaries-$c-${l}_simplified.geojson"
    echo "boundaries/$c-$l.geojson"
  done
done
