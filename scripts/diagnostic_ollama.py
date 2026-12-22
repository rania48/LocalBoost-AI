"""Mesure la vitesse réelle d'Ollama sur ce PC (jetons par seconde) pour régler LocalBoost AI.

Usage : python scripts/diagnostic_ollama.py [modele]   — résultat dans logs/diagnostic_ollama.txt
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "logs" / "diagnostic_ollama.txt"
URL = "http://127.0.0.1:11434"
lines = []


def log(x=""):
    print(x, flush=True)
    lines.append(str(x))
    OUT.write_text("\n".join(lines), encoding="utf-8")


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, shell=isinstance(cmd, str)).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"(échec : {exc})"


OUT.parent.mkdir(exist_ok=True)
log(f"Diagnostic Ollama — {time.strftime('%Y-%m-%d %H:%M:%S')}")
log("--- Matériel ---")
log(run('powershell -NoProfile -Command "(Get-CimInstance Win32_Processor).Name; (Get-CimInstance Win32_Processor).NumberOfLogicalProcessors; [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1); (Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + \' | \' + [math]::Round($_.AdapterRAM/1MB) + \' Mo\' })"'))
log("--- ollama list / ps ---")
log(run("ollama list"))
models = [m["name"] for m in httpx.get(f"{URL}/api/tags", timeout=10).json()["models"] if "embed" not in m["name"]]
env = dict(l.split("=", 1) for l in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#")) \
    if (ROOT / ".env").exists() else {}
model = sys.argv[1] if len(sys.argv) > 1 else (env.get("OLLAMA_MODEL", "").strip() or models[0])
ctx = int(env.get("OLLAMA_NUM_CTX", "4096").strip() or 4096)
log(f"Modèle testé : {model}")
log(f"Contexte : {ctx} jetons")
for label, prompt, n in [("court", "Réponds en JSON : {\"ok\": true}", 32),
                         ("planning (une publication)", "Écris en JSON une publication Instagram pour un restaurant marocain à Casablanca : "
                          "champs accroche, legende (60 mots), hashtags (8). Réponds uniquement en JSON.", 300)]:
    t0 = time.time()
    try:
        r = httpx.post(f"{URL}/api/generate", timeout=900, json={"model": model, "prompt": prompt, "stream": False, "format": "json",
                                                                  "options": {"num_predict": n, "num_ctx": ctx}}).json()
        dt = time.time() - t0
        ev = r.get("eval_count", 0) / max(1e-9, r.get("eval_duration", 1) / 1e9)
        pe = r.get("prompt_eval_count", 0) / max(1e-9, r.get("prompt_eval_duration", 1) / 1e9)
        log(f"[{label}] durée totale {dt:.1f} s ; chargement {r.get('load_duration', 0) / 1e9:.1f} s ; "
            f"lecture du prompt {pe:.1f} jetons/s ; génération {ev:.2f} jetons/s ({r.get('eval_count')} jetons)")
        log(f"   réponse : {r.get('response', '')[:200]!r}")
    except Exception as exc:  # noqa: BLE001
        log(f"[{label}] ÉCHEC après {time.time() - t0:.1f} s : {exc!r}")
log("--- ollama ps (CPU ou GPU) ---")
log(run("ollama ps"))
log("FIN")
