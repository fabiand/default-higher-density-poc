#!/usr/bin/bash

set -ex

SWFIN=$(ls -1 *-swapfile-machineconfig.yaml.in)
SWFN=${SWFIN/.in/}

cat $SWFIN  \
| sed -e "s?SWAP_FILE_CONTENTS?$(gzip -c cnv-swap-file.service | base64 -w0)?g" \
> $SWFN

for PRIO in $(ls -1 | egrep -o "^[0-9]{2}" | sort -u);
do
  date

  for YAML in ${PRIO}-*.yaml
  do
    oc apply -f $YAML
  done

  # Two cases
  # 1. We change something (create, update) - Will lead to Updating and eventually Updated -- worst case 22min
  # 2. We do not change something - Will lead to no Updating (2m timeout) and Updated true -- worst case  2min
  time oc wait --for condition=Updating=True mcp worker --timeout 5m
  time oc wait --for condition=Updated=True mcp worker --timeout 20m
done
