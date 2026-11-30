"""Il nipote: scrive il suo PID, la sessione e il padre, dorme, poi scrive il file sentinella."""
import os
import sys
import time

pidfile, sentinel, nap = sys.argv[1], sys.argv[2], float(sys.argv[3])
with open(pidfile, "w") as f:
    f.write(f"{os.getpid()} sid={os.getsid(0)} ppid={os.getppid()} "
            f"fds={sorted(int(x) for x in os.listdir('/proc/self/fd'))}\n")
time.sleep(nap)
with open(sentinel, "w") as f:
    f.write(f"{time.time():.3f} ppid={os.getppid()}\n")
