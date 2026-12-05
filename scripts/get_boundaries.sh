#!/usr/bin/env bash
# Download simplified admin boundaries (geoBoundaries gbOpen) for Haiti, the Philippines, Nigeria,
# Guatemala, Honduras, Yemen and South Sudan, plus outlines of their neighbours (drawn as plain land).
set -euo pipefail
# FULL=1 downloads the full-detail files instead of geoBoundaries' simplified ones (for DETAIL<1 in build_mapdata.py).
SUFFIX=_simplified; [ "${FULL:-0}" = 1 ] && SUFFIX=
mkdir -p boundaries
for c in HTI PHL; do
  for l in ADM1 ADM2 ADM3; do
    curl -sSL -o "boundaries/$c-$l.geojson" \
      "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/$l/geoBoundaries-$c-${l}${SUFFIX}.geojson"
    echo "boundaries/$c-$l.geojson"
  done
done
for l in ADM1 ADM2; do
  curl -sSL -o "boundaries/NGA-$l.geojson" \
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/NGA/$l/geoBoundaries-NGA-${l}${SUFFIX}.geojson"
done
for c in NER TCD CMR BEN; do
  curl -sSL -o "boundaries/$c-ADM0.geojson" \
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/ADM0/geoBoundaries-$c-ADM0${SUFFIX}.geojson"
done
for c in GTM HND; do for l in ADM1 ADM2; do
  curl -sSL -o "boundaries/$c-$l.geojson" \
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/$l/geoBoundaries-$c-${l}${SUFFIX}.geojson"
done; done
for c in SLV NIC MEX BLZ; do
  curl -sSL -o "boundaries/$c-ADM0.geojson" \
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/ADM0/geoBoundaries-$c-ADM0${SUFFIX}.geojson"
done
for c in YEM SSD; do for l in ADM1 ADM2; do
  curl -sSL -o "boundaries/$c-$l.geojson" \
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/$l/geoBoundaries-$c-${l}${SUFFIX}.geojson"
done; done
for c in SAU OMN ERI DJI SOM SDN ETH KEN UGA COD CAF; do
  curl -sSL -o "boundaries/$c-ADM0.geojson" \
    "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/$c/ADM0/geoBoundaries-$c-ADM0${SUFFIX}.geojson"
done
