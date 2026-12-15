"""Send requests to a local TCP server, opening a new connection for each one."""
import socket
import threading
import time

META = {"label": "io", "difficulty": "subtle", "cause": "one new connection per request to a server that takes 5 ms to answer (server delay simulated); mostly waiting on the socket"}


def serve(listener, n):
    for _ in range(n):
        conn, _addr = listener.accept()
        with conn:
            conn.recv(64)
            time.sleep(0.005)
            conn.sendall(b"ok" * 8)


def workload(scale):
    n = 60 * scale
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)
    port = listener.getsockname()[1]
    server = threading.Thread(target=serve, args=(listener, n))
    server.start()
    total = 0
    for i in range(n):
        with socket.create_connection(("127.0.0.1", port)) as c:
            c.sendall(b"ping %d" % i)
            total += len(c.recv(64))
    server.join()
    listener.close()
    return total
