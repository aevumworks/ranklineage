"""Check tracked fixture digest literals survive a Git checkout.

This is a conservative staged-snapshot lint for this repository, not a
general static analysis of arbitrary programs. No project code executes.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path

HEX=re.compile(rb"(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])")
FIXTURES={".json",".csv",".sse",".txt"}
MAX_BYTES=8*1024*1024

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],timeout=30)

def audit(root):
    root=Path(root).resolve()
    # Git index hashes, not checked-out text: this still recognizes the
    # approved LF blob if an actual Windows checkout translated it.
    index=[]
    for entry in git(root,"ls-files","--stage","-z").split(b"\0"):
        if not entry:continue
        meta,path=entry.split(b"\t",1);mode,oid,stage=meta.split()
        if stage!=b"0":raise ValueError("unmerged index")
        name=path.decode("utf-8")
        if mode not in (b"100644",b"100755") or Path(name).suffix not in FIXTURES|{".py"}:continue
        if int(git(root,"cat-file","-s",oid.decode()))>MAX_BYTES:continue
        index.append((name,oid.decode()))
    literals=set()
    for name,oid in index:
        if name.endswith(".py"):literals.update(HEX.findall(git(root,"cat-file","blob",oid)))
    matches=[]
    for name,oid in index:
        if Path(name).suffix not in FIXTURES:continue
        raw=git(root,"cat-file","blob",oid);digest=hashlib.sha256(raw).hexdigest()
        if digest.encode() not in literals:continue
        # An explicit -text is safe for arbitrary bytes. text eol=lf is
        # valid for an LF-authored fixture, but not for CRLF input.
        values=git(root,"check-attr","--cached","-z","text","eol","--",name).split(b"\0")
        attrs={values[i+1].decode():values[i+2].decode() for i in range(0,len(values)-1,3)}
        protected=attrs.get("text")=="unset" or (attrs.get("eol")=="lf" and b"\r\n" not in raw)
        path=root/name
        actual=hashlib.sha256(path.read_bytes()).hexdigest() if not path.is_symlink() and path.is_file() and path.stat().st_size<=MAX_BYTES else None
        matches.append({"path":name,"sha256":digest,"protected":protected,"checkout_matches":actual==digest})
    return {"scope":"tracked_fixture_digest_literals_only","matched_files":len(matches),"files":matches,
            "matches":bool(matches) and all(r["protected"] and r["checkout_matches"] for r in matches)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parent);a=p.parse_args()
    try:r=audit(a.root)
    except (OSError,ValueError,subprocess.SubprocessError):p.exit(2,"fixture checkout evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
