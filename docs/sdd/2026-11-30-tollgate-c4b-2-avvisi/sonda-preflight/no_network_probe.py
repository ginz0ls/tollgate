"""`tests.helpers.no_network()` ferma anche un `urlopen`? (decisione 28 del piano C4b)
Uso: python3 -B no_network_probe.py <copia git archive>
Si lancia dentro uno spazio dei nomi di rete vuoto (`unshare -rn`), così nemmeno un errore della sonda esce in rete.
Controlla prima che le tre funzioni di `socket` siano davvero sostituite; solo allora chiama `open` su un opener
costruito come `modelsfetch.build_opener()` (solo https, nessun proxy, nessun redirect) verso un nome `.invalid`."""
import socket
import sys
from pathlib import Path

copy = Path(sys.argv[1])
sys.path[:0] = [str(copy), str(copy / "bin")]
sys.dont_write_bytecode = True
from tests import helpers  # noqa: E402

real = (socket.socket, socket.create_connection, socket.getaddrinfo)
with helpers.no_network():
    patched = (socket.socket is not real[0], socket.create_connection is not real[1],
               socket.getaddrinfo is not real[2])
    print("socket.socket, create_connection, getaddrinfo sostituiti:", patched)
    assert all(patched)
    import urllib.request
    from tollgate_flow import modelsfetch
    for label, opener in (("urllib.request.build_opener()", urllib.request.build_opener()),
                          ("modelsfetch.build_opener()", modelsfetch.build_opener())):
        req = urllib.request.Request("https://tollgate-prova.invalid/botX/sendMessage", data=b"{}", method="POST")
        try:
            opener.open(req, timeout=2)
            print(label, "-> NESSUN ERRORE (KO)")
        except AssertionError as e:
            print(label, "-> AssertionError:", e)
        except Exception as e:  # noqa: BLE001
            print(label, "->", type(e).__name__, "(l'AssertionError è stato inghiottito?)", str(e)[:80])
    try:
        urllib.request.urlopen("https://tollgate-prova.invalid/x", timeout=2)
        print("urlopen -> NESSUN ERRORE (KO)")
    except AssertionError as e:
        print("urllib.request.urlopen -> AssertionError:", e)
    except Exception as e:  # noqa: BLE001
        print("urllib.request.urlopen ->", type(e).__name__, str(e)[:80])
print("dopo il with: funzioni vere ripristinate:",
      (socket.socket is real[0], socket.create_connection is real[1], socket.getaddrinfo is real[2]))
