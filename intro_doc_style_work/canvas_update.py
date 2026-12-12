import subprocess, sys, pathlib

LARK = r"C:\Users\Lenovo\AppData\Local\Doubao\User Data\Default\sandbox_envs_dir\envs\ab0e90e4-853e-462d-8fd3-c8ffdf711393\override_dlcs\lark-cli.exe"
TOKEN = "tDdYOLdzDF3jWgLK3jR0AL3sXzW"
WORK = pathlib.Path(r"D:\aaa用户\项目\Ai Web项目\OpenMIND\intro_doc_style_work")


def run(args, out_name):
    p = subprocess.run(args, shell=False, cwd=str(WORK), capture_output=True,
                       encoding="utf-8", errors="strict", timeout=180)
    text = (p.stdout or "") + "\n[STDERR]\n" + (p.stderr or "") + "\n[EXIT]\n" + str(p.returncode)
    (WORK / out_name).write_text(text, encoding="utf-8")
    print("[exit]", p.returncode)
    print((p.stdout or "")[:4000])
    if p.stderr:
        print("[stderr]", p.stderr[:2000])


def block_replace(block_id, content_file, out_name):
    content = (WORK / content_file).read_text(encoding="utf-8")
    run([LARK, "docs", "+local-update", "--doc", TOKEN, "--command", "block_replace",
         "--block-id", block_id, "--content", content], out_name)


def str_replace(block_id, pattern, content, out_name):
    run([LARK, "docs", "+local-update", "--doc", TOKEN, "--command", "str_replace",
         "--block-id", block_id, "--pattern", pattern, "--content", content], out_name)


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "h5":
        block_replace("doxd8q6wyNzQcCjobZm9VXILOtG", "h5.xml", "res_h5.json")
    elif action == "h6":
        content = (WORK / "h6.xml").read_text(encoding="utf-8")
        run([LARK, "docs", "+local-update", "--doc", TOKEN, "--revision-id", "1",
             "--command", "block_replace", "--block-id", "doxzFn0f6LY8BXA2S6BhoJEsFSg",
             "--content", content], "res_h6.json")
    elif action == "intro5":
        str_replace("doxKCZkCphOrlHeDHH3VH7pzC0p", "数据为实际使用记录。",
                    "数据为实际使用记录，可与第 4 章的技术实现对照阅读。",
                    "res_intro5.json")
    elif action == "toc":
        rev = sys.argv[3] if len(sys.argv) > 3 else "-1"
        run([LARK, "docs", "+local-update", "--doc", TOKEN, "--revision-id", rev,
             "--command", "table_of_contents", "--table-of-contents-option", sys.argv[2]],
            "res_toc.json")
