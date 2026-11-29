"""Mini cliente da API do GitHub com o token salvo no git (nunca imprime o token).
uso: python gh.py criar <repo> | disparar <repo> | status <repo> | baixar <repo> <artefato> <saida.zip>"""
import json, subprocess, sys, urllib.request

def token():
    o = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n", capture_output=True, text=True).stdout
    d = dict(l.split("=", 1) for l in o.splitlines() if "=" in l)
    return d["username"], d["password"]

U, T = token()
def api(met, url, corpo=None, raw=False):
    r = urllib.request.Request("https://api.github.com" + url, json.dumps(corpo).encode() if corpo is not None else None, method=met,
                               headers={"Authorization": "Bearer " + T, "Accept": "application/vnd.github+json", "User-Agent": "render-nurgle"})
    with urllib.request.urlopen(r, timeout=120) as resp:
        b = resp.read()
        return b if raw else (json.loads(b) if b else {})

cmd, repo = sys.argv[1], sys.argv[2]
if cmd == "criar":
    try: print(api("POST", "/user/repos", {"name": repo, "private": False, "description": "Render do vídeo HTML no Actions"})["html_url"])
    except urllib.error.HTTPError as e: print("criar:", e.code, e.read()[:200])
elif cmd == "disparar":
    api("POST", f"/repos/{U}/{repo}/actions/workflows/render.yml/dispatches", {"ref": "main"}); print("disparado")
elif cmd == "status":
    r = api("GET", f"/repos/{U}/{repo}/actions/runs?per_page=1")["workflow_runs"][0]
    js = api("GET", f"/repos/{U}/{repo}/actions/runs/{r['id']}/jobs?per_page=50")["jobs"]
    from collections import Counter
    print(r["status"], r["conclusion"], r["html_url"], dict(Counter((j["status"], j["conclusion"]) for j in js)))
elif cmd == "baixar":
    r = api("GET", f"/repos/{U}/{repo}/actions/runs?per_page=1")["workflow_runs"][0]
    arts = api("GET", f"/repos/{U}/{repo}/actions/runs/{r['id']}/artifacts")["artifacts"]
    a = next(x for x in arts if x["name"] == sys.argv[3])
    open(sys.argv[4], "wb").write(api("GET", f"/repos/{U}/{repo}/actions/artifacts/{a['id']}/zip", raw=True)); print("baixado", a["size_in_bytes"])
