# Create a new edit folder with the right tools. Usage: python new_project.py reels|longform|testimonials <folder>
import sys, os, shutil
kind, dst = sys.argv[1], os.path.abspath(sys.argv[2]); here = os.path.dirname(os.path.abspath(__file__)); skill = os.path.dirname(here)
if not os.path.isdir(os.path.join(here, kind)) or kind == "common": sys.exit("kind must be reels, longform or testimonials")
t = os.path.join(dst, "tools")
if os.path.exists(t): sys.exit(f"{t} already exists - not touching it")
skip = shutil.ignore_patterns("__pycache__")
shutil.copytree(os.path.join(here, kind), t, ignore=skip)
shutil.copytree(os.path.join(here, "common"), t, ignore=skip, dirs_exist_ok=True)
if kind != "reels":
    for f in ("tr.py", "music.py") if kind == "testimonials" else ("tr.py",): shutil.copy(os.path.join(here, "reels", f), t)
shutil.copytree(os.path.join(skill, "fonts"), os.path.join(t, "fonts"))
open(os.path.join(t, "skill-path.txt"), "w").write(skill.replace("\\", "/"))
for d in {"reels": ["RAW", "work", "project", "renders"], "longform": ["RAW", "assets/fonts", "assets/sfx", "compositions", "renders", "review", f"../{os.path.basename(dst)}-work/bgm"],
          "testimonials": ["src", "tr", "work", "project", "renders"]}[kind]: os.makedirs(os.path.join(dst, d), exist_ok=True)
if kind == "longform":
    for f in os.listdir(os.path.join(skill, "fonts")): shutil.copy(os.path.join(skill, "fonts", f), os.path.join(dst, "assets/fonts"))
print("created", dst)
