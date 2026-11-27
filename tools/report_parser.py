#!/usr/bin/env python3
"""Normalize NodeQuality JSON, ZIP archives, logs, or saved report HTML without executing content."""
import argparse,json,zipfile,re,html,sys
from pathlib import Path
def parse(path):
 p=Path(path)
 if p.is_dir():
  data={}
  for f in p.rglob("*.json"):
   try: data[f.stem]=json.loads(f.read_text(errors="replace"))
   except Exception: pass
  if data: return {"source":"nodequality","format":"directory-json","data":data,"warnings":[]}
  texts={f.name:f.read_text(errors="replace")[:200000] for f in p.rglob("*.log")}
  return {"source":"nodequality","format":"directory-logs","data":texts,"warnings":["仅发现日志文本，未发现结构化 JSON"]}
 if zipfile.is_zipfile(p):
  with zipfile.ZipFile(p) as z:
   data={}
   for n in z.namelist():
    if n.endswith(".json") and not n.startswith("/") and ".." not in Path(n).parts:
     try: data[Path(n).stem]=json.loads(z.read(n))
     except Exception: pass
   return {"source":"nodequality","format":"zip-json","data":data,"warnings":[] if data else ["压缩包中未找到可解析 JSON"]}
 raw=p.read_text(errors="replace")
 try:
  obj=json.loads(raw)
  return {"source":"nodequality","format":"json","data":obj,"warnings":[]}
 except Exception: pass
 if p.suffix.lower() in (".html",".htm"):
  # HTML is retained as evidence; no unsafe script execution or guessed scraping.
  title=re.search(r"<title[^>]*>(.*?)</title>",raw,re.I|re.S)
  return {"source":"nodequality","format":"html","data":{"title":html.unescape(title.group(1)).strip() if title else None,"html_path":str(p),"html_bytes":len(raw.encode())},"warnings":["分享页 HTML 已保存，但尚无经验证的公开结构化接口；不能据此假装已解析测试指标"]}
 network_url=re.search(r"https?://Report\\.Check\\.Place/net/[A-Za-z0-9_-]+\\.svg",raw,re.I)
 upload_failed=bool(re.search(r"Insert failed|HTTP[/ ]?5[0-9][0-9]",raw,re.I))
 return {"source":"nodequality","format":"text","data":{"preview":raw[:20000],"network_quality_report_url":network_url.group(0) if network_url else None,"upload_failed":upload_failed},"warnings":["纯文本报告未识别出稳定结构"]+([ "NodeQuality 上传接口返回失败提示" ] if upload_failed else [])}
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("path"); ap.add_argument("--output"); a=ap.parse_args()
 result=parse(a.path)
 out=json.dumps(result,ensure_ascii=False,indent=2)
 if a.output: Path(a.output).write_text(out)
 else: print(out)
if __name__=="__main__": main()
