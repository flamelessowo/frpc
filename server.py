# RECR PROGRAMMING, impl of ONC (Open Network Computing) RPC (Remote Procedure Call)
# Followed by RFC 5531
# Used my own SUN XDR (eXternal Data Representaion) impl for data transfer 
# https://github.com/flamelessowo/lamexdr

# This impl would not be compatible with other SUN RPC implementations, because of freedom that specification
# gives. There would be both client and server implementations

import struct
import socket
import select
# I decided to use greenlet for it's coroutines based on lngjmps and assembly instead of asyncio which as I know uses
# vm-level context switching. I think it's fun
from greenlet import greenlet

from lamexdr import Encoder, Decoder


# The RPC protocol can be implemented on several different transport
# protocols.  The scope of the definition of the RPC protocol excludes
# how a message is passed from one process to another, and includes
# only the specification and interpretation of messages.

# So basically I have an option to choose my proto socket impl. I'll use my own stuff atop tcp i guess =).

SERVER_PORT = 5469
SERVER_SIMUL_CONN = 54

class fRPCServer:
    sock: socket.socket

    def __init__(self, host="localhost", port=SERVER_PORT, backlog=SERVER_SIMUL_CONN):
        self.host = host
        self.port = port
        self.backlog = backlog
        self.sock = None
        self.connections = {}  # addr -> (conn, handler_greenlet)
        self.main = None
        self.server_greenlet = None

    def prepare_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1.0)
        linger = struct.pack("ii", 1, 2)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, linger)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setblocking(False)
        self.sock = sock
        return sock

    def __enter__(self):
        self.prepare_socket()
        self.sock.bind((self.host, self.port))
        self.sock.listen(self.backlog)
        print(f"[fRPCServer] Listening on {self.host}:{self.port}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        print("[fRPCServer] Shutting down gracefully...")
        for conn, _ in self.connections.values():
            try:
                conn.close()
            except Exception:
                pass
        if self.sock:
            self.sock.close()

    def client_handler(self, conn, addr):
        print(f"[greenlet] handling {addr}")
        try:
            while True:
                try:
                    data = conn.recv(1024)
                    if not data:
                        break
                    print(f"received from {addr}: {data!r}")
                    conn.sendall(b"ok")
                except BlockingIOError:
                    self.main.switch()
        finally:
            conn.close()
            print(f"closed {addr}")
            del self.connections[addr]

    def run_server(self):
        self.main = greenlet.getcurrent()
        print(f"[fRPCServer] Server main loop started")

        while True:
            try:
                conn, addr = self.sock.accept()
                conn.setblocking(False)
                g = greenlet(self.client_handler)
                self.connections[addr] = (conn, g)
                g.switch(conn, addr)
            except BlockingIOError:
                pass

            if self.connections:
                readable, _, _ = select.select(
                    [c for c, _ in self.connections.values()], [], [], 0.05
                )
                for conn, g in list(self.connections.values()):
                    if conn in readable and not g.dead:
                        g.switch()

            self.main.switch()

    def start(self):
        self.server_greenlet = greenlet(self.run_server)
        try:
            while True:
                self.server_greenlet.switch()
        except KeyboardInterrupt:
            print("[fRPCServer] KeyboardInterrupt: stopping...")
        finally:
            self.__exit__(None, None, None)
   
if __name__ == "__main__":
    with fRPCServer() as server:
        server.start()