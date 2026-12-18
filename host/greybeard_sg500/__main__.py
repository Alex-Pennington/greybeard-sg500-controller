import sys

from .hal import MockHAL
from .model import Controller
from .protocol import Protocol, serve

if __name__ == "__main__":
    serve(Protocol(Controller(MockHAL())), sys.stdin.buffer, sys.stdout)
