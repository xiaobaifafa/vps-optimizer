#!/usr/bin/env python3
"""Safely normalize NodeQuality JSON, ZIP archives, result directories and text logs."""
import argparse,json,zipfile,re,html,sys,datetime,io,zlib
from pathlib import Path
MAX_FILES=256
MAX_MEMBER=20*1024*1024
MAX_TOTAL=100*1024*1024
def extract_log_metadata(texts):
 joined="\n".join(texts.values())
 url=re.search(r"https?://Report[.]Check[.]Place/net/[A-Za-z0-9_-]+[.]svg",joined,re.I)
 stamp=re.search(r"报告时间：([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}) CST",joined)
 report_time=None
 if stamp:
  try: report_time=datetime.datetime.strptime(stamp.group(1),"%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8))).astimezone(datetime.timezone.utc).isoformat()
  except ValueError: pass
 return {"network_quality_report_url":url.group(0) if url else None,"upload_failed":bool(re.search(r"Insert failed|HTTP[/ ]?5[0-9][0-9]",joined,re.I)),"report_timestamp":report_time}
def parse_zip_archive(archive):
 data={}; logs={}; total=0; actual_total=0; infos=archive.infolist()
 if len(infos)>MAX_FILES: return {"source":"nodequality","format":"zip","data":{},"warnings":["压缩包文件数量超过安全限制"]}
 for info in infos:
  name=info.filename; parts=Path(name).parts
  if name.startswith("/") or ".." in parts or info.is_dir(): continue
  if info.file_size>MAX_MEMBER: continue
  total+=info.file_size
  if total>MAX_TOTAL: return {"source":"nodequality","format":"zip","data":{},"warnings":["压缩包解压总大小超过安全限制"]}
  if name.lower().endswith(".json") or name.lower().endswith(".log"):
   try:
    with archive.open(info) as stream: raw=stream.read(MAX_MEMBER+1)
    if len(raw)>MAX_MEMBER: continue
    actual_total+=len(raw)
    if actual_total>MAX_TOTAL: return {"source":"nodequality","format":"zip","data":{},"warnings":["实际解压数据超过安全限制"]}
    if name.lower().endswith(".json"): data[Path(name).stem]=json.loads(raw)
    else: logs[Path(name).name]=raw.decode(errors="replace")
   except (json.JSONDecodeError,UnicodeDecodeError,RuntimeError,zipfile.BadZipFile,EOFError,zlib.error): pass
 meta=extract_log_metadata(logs); data["_meta"]=meta; data["_logs"]=logs
 return {"source":"nodequality","format":"zip-json" if len(data)>1 else "zip-logs","data":data,"warnings":(["压缩包中未找到可解析 JSON"] if len(data)<=1 else [])+([ "NodeQuality 上传接口返回失败提示" ] if meta["upload_failed"] else [])}
def parse(path):
 p=Path(path)
 if p.is_dir():
  data={}; logs={}; zip_meta={}; html_pages=[]; files=[]; json_count=0
  for candidate in p.rglob("*"):
   files.append(candidate)
   if len(files)>MAX_FILES: return {"source":"nodequality","format":"directory","data":{},"warnings":["目录文件数量超过安全限制"]}
  for f in files:
   if not f.is_file() or f.is_symlink(): continue
   try:
    size=f.stat().st_size
    if size>MAX_TOTAL: continue
    if f.suffix.lower()==".json" and size<=MAX_MEMBER:
     data[f.stem]=json.loads(f.read_text(errors="replace")); json_count+=1
    elif f.suffix.lower()==".log" and size<=MAX_MEMBER: logs[f.name]=f.read_text(errors="replace")
    elif f.suffix.lower() in (".html",".htm"): html_pages.append(f.name)
    elif f.suffix.lower()==".zip":
     with zipfile.ZipFile(f) as archive: nested=parse_zip_archive(archive)
     for key,value in nested.get("data",{}).items():
      if key not in ("_meta","_logs"):
       data.setdefault(key,value); json_count+=1
     zip_meta.update(nested.get("data",{}).get("_meta",{}))
     logs.update(nested.get("data",{}).get("_logs",{}))
   except (OSError,json.JSONDecodeError,zipfile.BadZipFile): continue
  meta=extract_log_metadata(logs)
  for key,value in zip_meta.items():
   if value is not None and not meta.get(key): meta[key]=value
  record_meta=data.get("record-meta",{})
  if not meta.get("report_timestamp") and isinstance(record_meta,dict):
   created=record_meta.get("created_at") or record_meta.get("createdAt")
   if isinstance(created,str): meta["report_timestamp"]=created
  data["_meta"]=meta; data["_logs"]=logs; data["_html_pages"]=html_pages
  warnings=(["未发现可解析 JSON"] if json_count==0 else [])
  if html_pages: warnings.append("分享页 HTML 仅存档，未解析为测试指标")
  if meta["upload_failed"]: warnings.append("NodeQuality 上传接口返回失败提示")
  return {"source":"nodequality","format":"directory-json" if json_count else "directory-logs","data":data,"warnings":warnings}
 if zipfile.is_zipfile(p):
  with zipfile.ZipFile(p) as archive: return parse_zip_archive(archive)
 if p.stat().st_size>140*1024*1024: return {"source":"nodequality","format":"unknown","data":{},"warnings":["文件超过 140 MiB 安全限制"]}
 raw=p.read_text(errors="replace")
 try:
  obj=json.loads(raw)
  if isinstance(obj,dict) and isinstance(obj.get("data"),dict) and obj["data"].get("result"):
   from fetch_nodequality_report import decode_record
   blob,record_meta=decode_record(obj)
   with zipfile.ZipFile(io.BytesIO(blob)) as archive:
    normalized=parse_zip_archive(archive)
   normalized["record_meta"]=record_meta
   meta=normalized.get("data",{}).get("_meta",{})
   created=record_meta.get("created_at") or record_meta.get("createdAt") if isinstance(record_meta,dict) else None
   if not meta.get("report_timestamp") and isinstance(created,str): meta["report_timestamp"]=created
   meta["record_created_at"]=created
   return normalized
  if p.stat().st_size>MAX_MEMBER: return {"source":"nodequality","format":"unknown","data":{},"warnings":["普通 JSON/文本文件超过 20 MiB 安全限制"]}
  return {"source":"nodequality","format":"json","data":obj,"warnings":[]}
 except json.JSONDecodeError: pass
 if p.suffix.lower() in (".html",".htm"):
  title=re.search(r"<title[^>]*>(.*?)</title>",raw,re.I|re.S)
  return {"source":"nodequality","format":"html","data":{"title":html.unescape(title.group(1)).strip() if title else None,"html_path":str(p),"html_bytes":len(raw.encode())},"warnings":["分享页 HTML 已保存，但尚无经验证的公开结构化接口；不能据此假装已解析测试指标"]}
 meta=extract_log_metadata({"input":raw})
 return {"source":"nodequality","format":"text","data":{"preview":raw[:20000],**meta},"warnings":["纯文本报告未识别出稳定结构"]+([ "NodeQuality 上传接口返回失败提示" ] if meta["upload_failed"] else [])}
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("path"); ap.add_argument("--output"); a=ap.parse_args()
 result=parse(a.path); out=json.dumps(result,ensure_ascii=False,indent=2)
 if a.output: Path(a.output).write_text(out)
 else: print(out)
if __name__=="__main__": main()
