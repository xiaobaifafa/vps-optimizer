#!/usr/bin/env python3
"""Fetch a public NodeQuality record via its signed read API and safely save the ZIP."""
import argparse,base64,hashlib,json,re,sys,urllib.error,urllib.request,zipfile,io
from pathlib import Path
API="https://api.nodequality.com"
USER_AGENT=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
 "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36")
MAX_ZIP=100*1024*1024
MAX_FILES=256
MAX_MEMBER=20*1024*1024
def request_json(url,headers):
 req=urllib.request.Request(url,headers=headers)
 try:
  with urllib.request.urlopen(req,timeout=30) as response:
   raw=response.read(140*1024*1024+1)
  if len(raw)>140*1024*1024: raise ValueError("API JSON response exceeds 140 MiB")
  return json.loads(raw.decode("utf-8","replace"))
 except urllib.error.HTTPError as e:
  if e.code==403: raise RuntimeError("NodeQuality API 返回 403：报告可能过期/私有或触发反爬；可用浏览器导出的 record JSON 或原始 ZIP 导入。")
  if e.code==404: raise RuntimeError("NodeQuality API 返回 404：报告不存在或 token 错误。")
  raise RuntimeError(f"NodeQuality API HTTP {e.code}: {e.reason}")
 except urllib.error.URLError as e: raise RuntimeError(f"NodeQuality API 网络错误：{e.reason}")
def extract_token(value):
 m=re.search(r"(?:nodequality[.]com/r/)?([A-Za-z0-9_-]{16,})",value.strip())
 if not m: raise ValueError("无法从输入中提取 NodeQuality token")
 return m.group(1)
def decode_record(record):
 data=record.get("data",record)
 encoded=data.get("result")
 if not isinstance(encoded,str) or not encoded: raise ValueError("record JSON 不包含 data.result 字段")
 encoded="".join(encoded.split())
 try: blob=base64.b64decode(encoded,validate=True)
 except Exception as e: raise ValueError("NodeQuality result 不是有效 Base64") from e
 if len(blob)>MAX_ZIP: raise ValueError("NodeQuality ZIP 超过 100 MiB 限制")
 try:
  with zipfile.ZipFile(io.BytesIO(blob)) as archive:
   infos=archive.infolist()
   if len(infos)>MAX_FILES: raise ValueError("NodeQuality ZIP 文件数量超过限制")
   total=0
   for info in infos:
    name=info.filename; parts=Path(name).parts
    if name.startswith("/") or ".." in parts: raise ValueError("NodeQuality ZIP 包含不安全路径")
    if info.file_size>MAX_MEMBER: raise ValueError("NodeQuality ZIP 单个文件超过 20 MiB 限制")
    total+=info.file_size
    if total>MAX_ZIP: raise ValueError("NodeQuality ZIP 解压总大小超过限制")
 except zipfile.BadZipFile as e: raise ValueError("NodeQuality result 不是有效 ZIP") from e
 return blob,{k:v for k,v in data.items() if k!="result"}
def fetch(url_or_token):
 # Dynamic-sign request format is based on observed public NodeQuality client behavior; API changes may require updates.
 token=extract_token(url_or_token)
 headers={"User-Agent":USER_AGENT,"Accept":"application/json,text/plain,*/*","Origin":"https://nodequality.com","Referer":"https://nodequality.com/"}
 ipinfo=request_json(API+"/api/v1/ipinfo",headers)
 if not isinstance(ipinfo,dict) or not ipinfo.get("ip") or ipinfo.get("ts") is None: raise ValueError("NodeQuality ipinfo 响应缺少签名字段")
 record_url=f"{API}/api/v1/record/{token}"
 payload="\n\n".join(["GET",record_url,USER_AGENT,f"{ipinfo['ip']}{ipinfo['ts']}",""])
 signed=hashlib.sha1(payload.encode("utf-8")).hexdigest()
 signed_headers=dict(headers); signed_headers["x-dynamic-sign-v"]=signed; signed_headers["x-dynamic-sign-t"]=str(ipinfo["ts"])
 record=request_json(record_url,signed_headers)
 blob,meta=decode_record(record)
 return token,blob,meta
def main():
 p=argparse.ArgumentParser(); p.add_argument("url_or_token"); p.add_argument("--output",required=True); p.add_argument("--meta-output"); a=p.parse_args()
 try:
  token,blob,meta=fetch(a.url_or_token)
  out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_bytes(blob)
  if a.meta_output:
   Path(a.meta_output).write_text(json.dumps({"token":token,**meta},ensure_ascii=False,indent=2))
  print(json.dumps({"status":"ok","token":token,"zip_bytes":len(blob),"output":str(out)},ensure_ascii=False))
 except Exception as e:
  print(json.dumps({"status":"error","error":str(e)},ensure_ascii=False),file=sys.stderr); raise SystemExit(1)
if __name__=="__main__": main()
