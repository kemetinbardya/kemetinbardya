#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prints one HTML file to PDF at the CSS page size, through Chrome's CDP."""
import base64, json, os, subprocess, sys, time, urllib.request
import websocket

CHROME = "google-chrome"
PORT = 9223


def pdf_of(html_path, out_path, timeout=40):
    url = "file://" + os.path.abspath(html_path)
    proc = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                             "--remote-debugging-port=%d" % PORT,
                             "--window-size=1280,900", url],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        target = None
        for _ in range(60):
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/json" % PORT, timeout=1) as r:
                    tabs = json.load(r)
                for t in tabs:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        target = t
                        break
                if target:
                    break
            except Exception:
                pass
            time.sleep(0.3)
        if not target:
            raise SystemExit("no chrome target")
        ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=timeout)
        n = [0]

        def call(method, params=None):
            n[0] += 1
            ws.send(json.dumps({"id": n[0], "method": method, "params": params or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == n[0]:
                    return msg

        call("Page.enable")
        time.sleep(9.0)          # fonts and the paper
        res = call("Page.printToPDF", {
            "printBackground": True,
            "preferCSSPageSize": True,
            "marginTop": 0, "marginBottom": 0, "marginLeft": 0, "marginRight": 0,
            "displayHeaderFooter": False,
        })
        data = res.get("result", {}).get("data")
        if not data:
            raise SystemExit("printToPDF failed: %s" % res)
        open(out_path, "wb").write(base64.b64decode(data))
        ws.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    pdf_of(sys.argv[1], sys.argv[2])
    print("written", sys.argv[2])
