#!/usr/bin/env python3
"""Verify and safely prepare the pinned NodeQuality launcher for local result retention."""
import hashlib,sys
from pathlib import Path
COMMIT="a92fca6c0067df29ddd03fdc2fee6f3000f64545"
EXPECTED_BLOB_SHA1="55cddcdf488682c642b1fc82b50c658717c19c4c"
RAW_OLD='raw_file_prefix="https://raw.githubusercontent.com/LloydAsp/NodeQuality/refs/heads/main"'
RAW_NEW=f'raw_file_prefix="https://raw.githubusercontent.com/LloydAsp/NodeQuality/{COMMIT}"'
WORK='work_dir=".nodequality$current_time"'
CLEANUP='    post_check_mount\n\n    rm -rf $work_dir/BenchOs'
PRESERVE='''    post_check_mount

    # Preserve benchmark JSON/logs outside the temporary BenchOS before upstream cleanup.
    if [[ -d "$work_dir/BenchOs/result" ]]; then
        mkdir -p "$preserve_result_dir"
        chmod 700 "$preserve_result_dir"
        cp -a "$work_dir/BenchOs/result/." "$preserve_result_dir/"
    fi
    if [[ -s "$work_dir/result.zip" ]]; then
        mkdir -p "$preserve_result_dir"
        chmod 700 "$preserve_result_dir"
        cp "$work_dir/result.zip" "$preserve_result_dir/nodequality-result.zip"
        chmod 600 "$preserve_result_dir/nodequality-result.zip"
    fi

    rm -rf $work_dir/BenchOs'''
def git_blob_sha1(data):
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def prepare(path,expected=EXPECTED_BLOB_SHA1):
 p=Path(path); data=p.read_bytes()
 actual=git_blob_sha1(data)
 if actual!=expected: raise ValueError("NodeQuality launcher Git blob SHA-1 mismatch")
 text=data.decode()
 if RAW_OLD not in text: raise ValueError("Cannot pin NodeQuality component source")
 if WORK not in text: raise ValueError("Cannot locate NodeQuality work directory declaration")
 if CLEANUP not in text: raise ValueError("Cannot safely locate NodeQuality cleanup insertion point")
 text=text.replace(RAW_OLD,RAW_NEW,1)
 text=text.replace(WORK,WORK+'\npreserve_result_dir="$PWD/nodequality-results"',1)
 text=text.replace(CLEANUP,PRESERVE,1)
 p.write_text(text)
 return actual
if __name__=="__main__":
 try:
  sha=prepare(sys.argv[1]); print("NodeQuality launcher verified and prepared:",sha)
 except (OSError,UnicodeDecodeError,ValueError,IndexError) as e:
  print("拒绝执行 NodeQuality：",e,file=sys.stderr); raise SystemExit(1)
