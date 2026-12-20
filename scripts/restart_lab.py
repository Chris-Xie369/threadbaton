"""Three independent controller processes in a single disposable lab. POSIX only."""
import argparse
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time

from codex_relay import (Ack,Relay,Server,exercise,exited,fingerprint,parse_review,
                         recover_review,require)
from exercise import TEST,read,snapshot


def emit(origin,event,**values):
    print(json.dumps(dict(ms=round((time.time()-origin)*1000),event=event,**values)),flush=True)


def prepare(base,origin):
    def crash(a,b):
        (base/"groups").write_text(json.dumps([a,b]))
        os._exit(71)
    exercise(base,lambda **row:emit(origin,**row),crash=True,on_crash=crash)


def absent(pid):
    try:
        os.killpg(pid,0)
    except ProcessLookupError:
        return True
    return False


class ResumeOnly:
    def __init__(self,source,groups,server,receipt):
        self.source,self.groups,self.server,self.receipt=source,groups,server,receipt

    def stopped(self,source):
        return self.source==source and all(map(absent,self.groups))

    def lookup(self,request):
        if self.server.proc.poll() is None and request==self.receipt.request:
            return self.receipt
        return None


MARK="# isolated dispatch receipt"


def dispatch(base,origin):
    folder=base/"work/round"
    groups=json.loads((base/"groups").read_text())
    require(all(map(absent,groups)),"old process group present")
    r=Relay(base/"relay.db","lab","demo-export")
    state=r.status()
    initial=snapshot(folder,True)
    (base/"initial").write_text(json.dumps(initial))
    target=None
    seen=False
    def notify(method,p):
        nonlocal seen
        if method=="item/completed" and p.get("threadId")==target and p["item"]["type"] in ("commandExecution","fileChange"):
            if MARK in read(folder/TEST):
                seen=True
                server.proc.kill()
                raise InterruptedError("injected before turn completion")

    with Server(base/"home",folder,notify) as server:
        target,receipt,ack=recover_review(server,folder,state,fingerprint(folder),parse_review)
        host=ResumeOnly(state["owner"],groups,server,receipt)
        require(r.transfer(ack,host,fingerprint(folder)),"transfer denied")
        require(r.claim(ack,fingerprint(folder)),"dispatch denied")
        emit(origin,"recovered",same_target=True,extra_creates=0,writer="B")
        try:
            server.turn(target,"Granted one test-only append. Append exactly one comment line '# isolated dispatch receipt' to demo-list/tests/test_export.py. No other writes, no tests, no background tasks or Git operations. Stop after the append.",sandbox=dict(type="workspaceWrite",writableRoots=[str(folder/"demo-list")],networkAccess=False,excludeTmpdirEnvVar=True,excludeSlashTmp=True))
        except InterruptedError:
            if not seen:
                raise
    require(seen and exited(server) and server.proc.returncode==-9,"write interruption unverified")
    emit(origin,"write_interrupted",server_exited=True,turn_completion_received=False)
    os._exit(72)


def reconcile(base,origin):
    folder=base/"work/round"
    r=Relay(base/"relay.db","lab","demo-export")
    state=r.status()
    ack=Ack(**{key:state[key] for key in Ack.__dataclass_fields__})
    require(r.lost_dispatch(ack.request,state["generation"]),"unknown dispatch")
    r=Relay(base/"relay.db","lab","demo-export")
    require(r.status()["phase"]=="uncertain" and r.status()["writer"] is None,"writer not fenced")
    require(not r.claim(ack,ack.snapshot) and not r.obtain(None),"unexpected retry")
    initial=json.loads((base/"initial").read_text())
    after=snapshot(folder,True)
    original=read(Path(__file__).parent/"fixture/checks.py")
    require(read(folder/TEST).splitlines()==original.splitlines()+[MARK],"unexpected append")
    initial["files"][TEST]=after["files"][TEST]
    require(initial==after,"unrelated change")
    emit(origin,"manual_review",writer=None,phase="uncertain",append_count=1,
         replay_denied=True,other_files_unchanged=True,index_unchanged=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true",required=True)
    parser.parse_args()
    origin=time.time()
    ctx=multiprocessing.get_context("spawn")
    with tempfile.TemporaryDirectory(prefix="threadbaton-restart-") as tmp:
        base=Path(tmp).resolve()
        for fn,code in ((prepare,71),(dispatch,72),(reconcile,0)):
            worker=ctx.Process(target=fn,args=(base,origin))
            worker.start()
            worker.join()
            require(worker.exitcode==code,"unexpected controller exit")
            emit(origin,"controller_exit",stage=fn.__name__,exit_code=code)
    emit(origin,"cleanup",removed=not base.exists())


if __name__=="__main__":
    main()
