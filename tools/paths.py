"""Finds the programs the scripts call. Set BLENDER, CHROME or FFMPEG to use another copy."""
import glob, os, shutil
WIN = os.name == 'nt'


def find(env, names, places):
    if os.environ.get(env): return os.environ[env]
    for n in names:
        p = shutil.which(n)
        if p: return p
    for g in places:
        p = sorted(glob.glob(os.path.expandvars(g)))
        if p: return p[-1]
    return names[0]


FFMPEG = find('FFMPEG', ['ffmpeg'], [])
CHROME = find('CHROME', ['google-chrome', 'chromium', 'chrome', 'msedge'], [
    r'%ProgramFiles%\Google\Chrome\Application\chrome.exe', r'%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe',
    r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'])
BLENDER = find('BLENDER', ['blender'], [r'%ProgramFiles%\Blender Foundation\Blender *\blender.exe', '/opt/blender*/blender', '/Applications/Blender.app/Contents/MacOS/Blender'])
