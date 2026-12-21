"""Keep text from the test subprocesses in UTF-8 in the isolated runtime."""
import sys
sys.dont_write_bytecode = True
for stream in (sys.stdin, sys.stdout, sys.stderr):
    if stream is not None and not stream.isatty():
        stream.reconfigure(encoding="utf-8")
