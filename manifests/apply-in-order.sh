#!/usr/bin/bash

set -ex

for YAML in ??-*.yaml
do
  oc apply -f $YAML
  # Two cases
  # 1. We change something (create, update) - Will lead to Updating and eventually Updated -- worst case 22min
  # 2. We do not change something - Will lead to no Updating (2m timeout) and Updated true -- worst case  2min
  time oc wait --for condition=Updating=True mcp worker --timeout 2m
  time oc wait --for condition=Updated=True mcp worker --timeout 20m
done
