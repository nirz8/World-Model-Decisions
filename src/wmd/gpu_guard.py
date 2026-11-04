"""Conservative GPU ownership checks used only to yield our own worker."""
import csv

def foreign_compute_pids(rows, gpu_uuid, owned_pids):
    result=set()
    for row in csv.reader(rows.splitlines()):
        if not row or not any(x.strip() for x in row):continue
        if len(row)!=2:raise ValueError('Unexpected GPU process inventory')
        uuid,pid=(x.strip() for x in row)
        if uuid==gpu_uuid:
            if not pid.isdigit():raise ValueError('Unresolved GPU process PID')
            if int(pid) not in owned_pids:result.add(int(pid))
    return result
