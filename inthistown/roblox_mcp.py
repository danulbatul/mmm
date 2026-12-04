"""
Tiny client for Roblox Studio's built-in MCP server (StudioMCP.exe), so the pipeline can drive Studio directly.

  python roblox_mcp.py tools                      # list the server's tools
  python roblox_mcp.py call <tool> '<json args>'  # call one tool
  python roblox_mcp.py lua path/to/script.lua     # run Luau in Studio (uses the run-code tool)

Studio must be open with: Assistant -> ... -> Manage MCP Servers -> "Enable Studio as MCP server".
"""
import json, os, subprocess, sys, threading, queue
from pathlib import Path

EXE = None
base = Path(os.environ["LOCALAPPDATA"]) / "Roblox" / "Versions"
for v in sorted(base.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True):
    if (v / "StudioMCP.exe").exists():
        EXE = v / "StudioMCP.exe"
        break


class Client:
    def __init__(self):
        if not EXE:
            sys.exit("StudioMCP.exe not found - is Roblox Studio installed?")
        self.p = subprocess.Popen([str(EXE)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, encoding="utf-8", bufsize=1)
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=self._read, daemon=True).start()
        self.req("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                "clientInfo": {"name": "inthistown", "version": "1"}})
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        self.p.stdin.flush()
        self.studio = None                                    # Studio needs a few seconds to attach to a new server
        import time
        for _ in range(30):
            try:
                studios = json.loads(self.call("list_roblox_studios", {})).get("studios", [])
                studios = [s for s in studios if s.get("mode") != "Unavailable"]   # skip windows with no place open
            except (ValueError, RuntimeError):
                studios = []
            if studios:
                # With several Studio windows open, ROBLOX_STUDIO (part of the window name, e.g. "Place1" or "obb")
                # picks one; otherwise the first is used. Rendering builds workspace.StoryScene in that place.
                want = os.environ.get("ROBLOX_STUDIO", "").lower()
                match = [s for s in studios if want and want in str(s.get("name") or "").lower()]
                if want and not match:
                    sys.exit(f"No open Studio window matches ROBLOX_STUDIO={want!r}: " + ", ".join(str(s.get("name") or s.get("id")) for s in studios))
                if not want and len(studios) > 1:
                    print("Several Studio windows are open; using " + str(studios[0].get("name") or studios[0].get("id")) + " (set ROBLOX_STUDIO to choose)", file=sys.stderr)
                self.studio = (match or studios)[0]["id"]
                break
            time.sleep(1)

    def _read(self):
        for line in self.p.stdout:
            line = line.strip()
            if line.startswith("{"):
                self.q.put(json.loads(line))

    def req(self, method, params=None, timeout=120):
        self.n += 1
        mid = self.n
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}}) + "\n")
        self.p.stdin.flush()
        while True:
            msg = self.q.get(timeout=timeout)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg["result"]

    def tools(self):
        return self.req("tools/list")["tools"]

    def call(self, name, args, timeout=600):
        import base64
        r = self.req("tools/call", {"name": name, "arguments": args}, timeout)
        self.images = [base64.b64decode(c["data"]) for c in r.get("content", []) if c.get("type") == "image"]
        text = "\n".join(c.get("text", "") for c in r.get("content", []) if c.get("type") == "text")
        return text or ("" if self.images else json.dumps(r)[:2000])

    def close(self):
        self.p.kill()


def main():
    c = Client()
    try:
        if sys.argv[1] == "tools":
            for t in c.tools():
                props = list((t.get("inputSchema") or {}).get("properties", {}).keys())
                print(f"- {t['name']}({', '.join(props)}): {t.get('description', '')[:110]}")
        elif sys.argv[1] == "call":
            print(c.call(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}))
            out = Path(sys.argv[4]) if len(sys.argv) > 4 else Path("capture.png")   # where screen_capture images go
            for i, img in enumerate(c.images):
                dst = out.with_stem(out.stem + (f"_{i}" if i else ""))
                dst.write_bytes(img)
                print(f"saved {dst} ({len(img)} bytes)")
        elif sys.argv[1] == "lua":
            print(c.call("execute_luau", {"code": Path(sys.argv[2]).read_text(encoding="utf-8")}))
    finally:
        c.close()


if __name__ == "__main__":
    main()
