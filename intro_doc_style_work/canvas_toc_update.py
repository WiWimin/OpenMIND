import json, subprocess, pathlib, re

LARK = r"C:\Users\Lenovo\AppData\Local\Doubao\User Data\Default\sandbox_envs_dir\envs\ab0e90e4-853e-462d-8fd3-c8ffdf711393\override_dlcs\lark-cli.exe"
TOKEN = "tDdYOLdzDF3jWgLK3jR0AL3sXzW"
WORK = pathlib.Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\intro_doc_style_work")


def call(args):
    return subprocess.run(args, shell=False, cwd=str(WORK), capture_output=True,
                          encoding="utf-8", errors="strict", timeout=240)


fetch = call([LARK, "docs", "+local-fetch", "--doc", TOKEN, "--scope", "page",
              "--start-page-index", "2", "--detail", "full"])
print("[fetch exit]", fetch.returncode)
revision = None
try:
    payload = json.loads(fetch.stdout)
    revision = payload["data"]["document"]["revision_id"]
except Exception as exc:
    print("[fetch parse failed]", exc)
if revision is None:
    print(fetch.stdout[:1000])
    raise SystemExit(1)
print("[revision]", revision)

option = {"action": "update", "target": {"kind": "field_marker", "field_id": "f0/f19/f0"}}
update = call([LARK, "docs", "+local-update", "--doc", TOKEN, "--revision-id", str(revision),
               "--command", "table_of_contents", "--table-of-contents-option",
               json.dumps(option, ensure_ascii=False)])
text = (update.stdout or "") + "\n[STDERR]\n" + (update.stderr or "") + "\n[EXIT]\n" + str(update.returncode)
(WORK / "res_toc.json").write_text(text, encoding="utf-8")
print("[update exit]", update.returncode)
print((update.stdout or "")[:3000])
print("[stderr]", (update.stderr or "")[:1500])
