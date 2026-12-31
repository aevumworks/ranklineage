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

def audit(root, roster=None):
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
    result={"scope":"tracked_fixture_digest_literals_only","matched_files":len(matches),"files":matches,
            "matches":bool(matches) and all(r["protected"] and r["checkout_matches"] for r in matches)}
    if roster is not None:
        if not isinstance(roster,dict) or set(roster)!={"version","files"} or type(roster["version"]) is not int or roster["version"]!=1:
            raise ValueError("explicit roster version required")
        approved=roster["files"]
        if not isinstance(approved,list) or not 1<=len(approved)<=4096:raise ValueError("bounded nonempty roster required")
        wanted={}
        for row in approved:
            if not isinstance(row,dict) or set(row)!={"path","sha256"} or not isinstance(row["path"],str) or not isinstance(row["sha256"],str) or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or row["path"] in wanted:
                raise ValueError("unique explicit roster entries required")
            wanted[row["path"]]=row["sha256"]
        actual={r["path"]:r["sha256"] for r in matches}
        result["roster_missing_or_changed"]=sorted(k for k,v in wanted.items() if actual.get(k)!=v)
        result["roster_unlisted"]=sorted(actual.keys()-wanted.keys())
        result["roster_matches"]=wanted==actual
        result["matches"]=result["matches"] and result["roster_matches"]
    return result

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate roster member")
        result[k]=v
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parent);p.add_argument("--roster",type=Path);a=p.parse_args()
    try:
        expected=None
        if a.roster is not None:
            with a.roster.open("rb") as f:raw=f.read(1024*1024+1)
            if len(raw)>1024*1024:raise ValueError("roster byte budget")
            expected=json.loads(raw,object_pairs_hook=unique)
        r=audit(a.root,expected)
    except (OSError,ValueError,subprocess.SubprocessError):p.exit(2,"fixture checkout evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])
if __name__=="__main__":raise SystemExit(main())
