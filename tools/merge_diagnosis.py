#!/usr/bin/env python3
"""Merge host-resource and trusted NodeQuality recommendations into one diagnosis."""
import json,sys
base=json.load(open(sys.argv[1])); extra=json.load(open(sys.argv[2]))
sources=[extra]
if len(sys.argv)>4:
 report=json.load(open(sys.argv[4]))
 base["report_metrics"]=report.get("metrics",{})
 base["report_insights_warnings"]=report.get("warnings",[])
 sources.append(report)
seen={x.get("id") for x in base.get("recommendations",[])}
for source in sources:
 for item in source.get("recommendations",[]):
  if item.get("id") not in seen:
   base.setdefault("recommendations",[]).append(item); seen.add(item.get("id"))
base["resource_rules_count"]=len(extra.get("recommendations",[]))
base["report_rules_count"]=len(sources[-1].get("recommendations",[])) if len(sources)>1 else 0
json.dump(base,open(sys.argv[3],"w"),ensure_ascii=False,indent=2)
