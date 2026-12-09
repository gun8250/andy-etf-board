import subprocess
import shutil
import os
import sys

def main():
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(repo_dir)

    print("[ETF Auto-Sync] 正在执行四板块全量日常更新（ETF分时 + 两融杠杆 + 雪球衍生品 + 股权质押）...")
    script_path = os.path.join(repo_dir, "scripts", "daily_all_update.py")
    res = subprocess.run([sys.executable, script_path], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    print(res.stdout)
    if res.stderr:
        print("[Warn]", res.stderr)

    desktop_dest = r"C:\Users\31345\Desktop\重点ETF资金看板.html"
    src_html = os.path.join(repo_dir, "index.html")
    if os.path.exists(src_html):
        shutil.copy2(src_html, desktop_dest)
        print(f"[ETF Auto-Sync] 已成功同步镜像至桌面: {desktop_dest}")

    try:
        subprocess.run(["git", "add", "cumdays.json", "index.html", "data"], check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"])
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", "chore(data): auto-update all 4 dashboard tabs"], check=True)
            subprocess.run(["git", "push", "origin", "main"], check=True)
            print("[ETF Auto-Sync] 已成功自动推送到 GitHub 远程仓库")
    except Exception as e:
        print(f"[ETF Auto-Sync] Git 同步提示: {e}")

if __name__ == "__main__":
    main()
