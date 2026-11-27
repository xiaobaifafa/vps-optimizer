#!/usr/bin/env python3
"""Merge independent evidence-only recommendation sets into one versioned diagnosis."""
import json,sys
base=json.load(open(sys.argv[1])); extra=json.load(open(sys.argv[2]))
seen={x.get("id") for x in base.get("recommendations",[])}
for item in extra.get("recommendations",[]):
 if item.get("id") not in seen:
  base.setdefault("recommendations",[]).append(item); seen.add(item.get("id"))
base["resource_rules_count"]=len(extra.get("recommendations",[]))
json.dump(base,open(sys.argv[3],"w"),ensure_ascii=False,indent=2)
