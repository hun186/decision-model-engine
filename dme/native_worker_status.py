"""Thread-safe, observational status of logical native benchmark workers."""
from __future__ import annotations

from contextlib import contextmanager
import threading
import time


_local=threading.local()


def phase(name, **fields):
    callback=getattr(_local,"callback",None)
    if callback is not None:
        callback(name,fields)


class WorkerStatus:
    def __init__(self,workers,clock=time.monotonic):
        if type(workers) is not int or workers<1:
            raise ValueError("invalid worker count")
        self.clock=clock
        self.lock=threading.Lock()
        self.slots=[{"worker":i+1,"phase":"idle","lane":None,"last_outcome":None,
                     "attempted_calls":0,"returned_calls":0} for i in range(workers)]

    @contextmanager
    def lane(self,key):
        with self.lock:
            slot=next((s for s in self.slots if s["lane"] is None),None)
            if slot is None:
                raise RuntimeError("worker observation slots exhausted")
            now=self.clock()
            slot.update(lane=list(key),phase="initializing",lane_started=now,phase_started=now,
                        attempted_calls=0,returned_calls=0,quality_mode=None,repeat=None,
                        request_questions=None,last_outcome=None)
        outcome=["aborted"]
        def set_outcome(value):
            outcome[0]=value
        def update(name,fields):
            with self.lock:
                slot.update(phase=name,phase_started=self.clock())
                for field in ("quality_mode","repeat","request_questions"):
                    if field in fields:
                        slot[field]=fields[field]
                if name=="native_request":
                    slot["attempted_calls"]+=1
                if name=="native_returned":
                    slot["returned_calls"]+=1
        previous=getattr(_local,"callback",None)
        _local.callback=update
        try:
            yield set_outcome
        finally:
            _local.callback=previous
            with self.lock:
                slot.update(last_lane=slot["lane"],last_outcome=outcome[0],
                            lane=None,phase="idle",request_questions=None)

    def snapshot(self):
        with self.lock:
            now=self.clock()
            result=[]
            for slot in self.slots:
                row={k:slot.get(k) for k in ("worker","phase","lane","last_lane","last_outcome",
                    "quality_mode","repeat","request_questions","attempted_calls","returned_calls")}
                if row["lane"] is not None:
                    row["lane"]=list(row["lane"])
                    row["lane_elapsed_seconds"]=max(0,now-slot["lane_started"])
                    row["phase_elapsed_seconds"]=max(0,now-slot["phase_started"])
                else:
                    row.update(quality_mode=None,repeat=None,lane_elapsed_seconds=None,
                               phase_elapsed_seconds=None)
                if row["last_lane"] is not None:
                    row["last_lane"]=list(row["last_lane"])
                result.append(row)
            return result
