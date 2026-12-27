import tempfile
from pathlib import Path
from .recovery import Trial, until
from .integration import HotReloadEngine, pair

changed=pair.replace("serial","number")
compatible=pair.replace("seen = item.serial","seen = item.serial + 100")


async def reload(rt,text):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"test.nous"
        p.write_text(text)
        engine=HotReloadEngine(rt,p)
        await engine._reload()
        assert engine._reload_count==1 and not engine._errors


async def queued(text):
    x=Trial()
    ticket=await x.start()
    try:
        await reload(x.rt,text)
        assert not x.request(ticket) and x.ch.pending==1
        assert x.request(x.status().ticket)
        await until(lambda:x.task.done() or x.r._cycle_count>0)
        st=x.status()
        return dict(reloads=1,received=x.ch._total_received,pending=x.ch.pending,
                    claims=st.claims,completed=st.completed,seen=x.r._instinct.__self__.seen,
                    state=st.state,interruptions=st.interruptions,ticket=bool(st.ticket))
    finally:
        await x.close()
