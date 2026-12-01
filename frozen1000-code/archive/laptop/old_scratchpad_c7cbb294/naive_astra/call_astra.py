"""Naive baseline: one GPT 6 Astra call per scene, no tools, no retries, no repair (2026-11-11, user-approved).
Run on a host that has the Azure env loaded (AZURE_OPENAI_API_KEY in the environment; never printed).
Usage: python3 call_astra.py <inputs_dir> <out_dir>
Writes <out_dir>/<scene>/scene.usda, response.json (usage, model, timing; no key), raw.txt."""
import base64, json, os, sys, time, urllib.request

_base = os.environ.get("AZURE_OPENAI_BASE_URL", "https://openaiisshit.azure-api.net/SHITOPENAI/openai/v1").rstrip("/")
B = _base if _base.endswith("/responses") else _base + "/responses"
MODEL = "gpt-6-astra-5"
PROXY = os.environ.get("ASTRA_PROXY", "")  # this host reaches Azure directly
inp, out = sys.argv[1], sys.argv[2]
prompt = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompt.txt")).read()
op = urllib.request.build_opener(urllib.request.ProxyHandler({"https": PROXY, "http": PROXY}) if PROXY else urllib.request.ProxyHandler({}))


def img(p):
    return {"type": "input_image", "image_url": "data:image/jpeg;base64," + base64.b64encode(open(p, "rb").read()).decode()}


ONLY = sys.argv[3:]  # optional scene names: run just these (one process per scene for parallel runs)
for s in sorted(os.listdir(inp)):
    if ONLY and s not in ONLY:
        continue
    d = os.path.join(inp, s); o = os.path.join(out, s); os.makedirs(o, exist_ok=True)
    if os.path.exists(os.path.join(o, "scene.usda")):
        continue
    tj = json.load(open(os.path.join(d, "task.json")))
    task = tj.get("instruction") or tj.get("task")
    body = {"model": MODEL, "max_output_tokens": 128000,
            "input": [{"role": "user", "content": [{"type": "input_text", "text": prompt.replace("{TASK}", task)},
                                                   img(os.path.join(d, "first.jpg")), img(os.path.join(d, "contact.jpg"))]}]}
    body["stream"] = True  # the gateway drops non-streamed replies after ~230 s (HTTP 500)
    req = urllib.request.Request(B, json.dumps(body).encode(), {"Content-Type": "application/json", "api-key": os.environ["AZURE_OPENAI_API_KEY"]})
    t0 = time.time(); parts = []; r = {}
    try:
        with op.open(req, timeout=3600) as resp:
            for line in resp:
                line = line.decode("utf-8", "ignore").strip()
                if not line.startswith("data:"):
                    continue
                try:
                    ev = json.loads(line[5:].strip())
                except Exception:
                    continue
                if ev.get("type") == "response.output_text.delta":
                    parts.append(ev.get("delta", ""))
                elif ev.get("type") in ("response.completed", "response.incomplete", "response.failed"):
                    r = ev.get("response", {}) or {}
                elif ev.get("type") == "error":
                    r = {"error": ev}
    except urllib.error.HTTPError as e:
        r = {"error": e.code, "body": e.read().decode()[:2000]}
    except Exception as e:
        r = {"error": repr(e)[:500]}
    dt = time.time() - t0
    text = "".join(parts)
    open(os.path.join(o, "raw.txt"), "w").write(text)
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    open(os.path.join(o, "scene.usda"), "w").write(t)
    json.dump({"scene": s, "task": task, "model": r.get("model"), "usage": r.get("usage"), "status": r.get("status"),
               "seconds": round(dt, 1), "error": r.get("error"), "error_body": r.get("body"), "chars": len(t)}, open(os.path.join(o, "response.json"), "w"), indent=1)
    print(s, "seconds", round(dt), "chars", len(t), "usage", (r.get("usage") or {}).get("total_tokens"), "err", r.get("error"), flush=True)
