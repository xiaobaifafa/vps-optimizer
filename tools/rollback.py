#!/usr/bin/env python3
import json,subprocess,sys
state=json.load(open(sys.argv[1]+"/before.json"))
for key,value in state.items():
 p=subprocess.run(["sysctl","-w",f"{key}={value}"],text=True,capture_output=True)
 if p.returncode: print("回滚失败：",key,p.stderr,file=sys.stderr)
 else: print("已恢复",key,"=",value)
