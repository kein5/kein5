#!/usr/bin/env python3
"""Generate the profile SVGs. Release versions come from the GitHub API at run time;
run this again after a release and commit the changed SVGs. Logos in assets/logos/
are copies from each repository's docs/brand/ (see report.md)."""
import base64, io, json, math, subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS, LOGOS = ROOT / "assets", ROOT / "assets" / "logos"
FONT = "-apple-system, 'Segoe UI', 'Noto Sans JP', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES = {
    "light": dict(bg="#f6f4fb", card="#ffffff", ink="#1d1830", sub="#554e6e", faint="#8a82a3",
                  line="#e0d9f0", accent="#6d4ac8", pill="#efe9fb", wave="#6d4ac8", wave2="#c9b8f2"),
    "dark":  dict(bg="#141020", card="#1c1730", ink="#f0ecfa", sub="#b6add0", faint="#857ca6",
                  line="#332a52", accent="#b79cff", pill="#2a2150", wave="#b79cff", wave2="#4a3a7d"),
}

def latest_release(repo):
    r = subprocess.run(["gh", "api", f"repos/kein5/{repo}/releases/latest", "--jq", ".tag_name"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        return r.stdout.strip()
    if "HTTP 404" in r.stderr:
        return None
    raise RuntimeError(f"{repo}: {r.stderr.strip()}")

def logo_uri(name, theme, max_w=640):
    im = Image.open(LOGOS / f"{name}-{theme}.png").convert("RGBA")
    im.thumbnail((max_w, 240), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), im.size

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>{body}</svg>\n')

def wave(c, cx, cy, n=25, gap=7, amp=34, color=None, color2=None, seed=0):
    out = []
    for i in range(n):
        x = cx + (i - (n - 1) / 2) * gap
        h = 6 + amp * abs(math.sin(i * 1.7 + seed) * math.cos(i * 0.53 + seed)) ** 1.4
        h *= 1 - 0.55 * abs(i - (n - 1) / 2) / (n / 2)
        col = color if i % 5 else color2
        out.append(f'<rect x="{x-1.6:.1f}" y="{cy-h/2:.1f}" width="3.2" height="{h:.1f}" rx="1.6" fill="{col}"/>')
    return "".join(out)

def hero(theme):
    c = THEMES[theme]; W, H = 880, 252; cx, cy, R = 716, 126, 92
    hex_pts = lambda rot, r: " ".join(f"{cx+r*math.cos(rot+i*2*math.pi/3):.1f},{cy+r*math.sin(rot+i*2*math.pi/3):.1f}" for i in range(3))
    dots = ""
    for i in range(8):  # the eight tools around ASTAROT
        a = i * math.pi / 4 + 0.39
        dots += f'<circle cx="{cx+(R+22)*math.cos(a):.1f}" cy="{cy+(R+22)*math.sin(a):.1f}" r="4" fill="{c["accent"]}" opacity="{0.45+0.07*i:.2f}"/>'
    body = f'''
<rect width="{W}" height="{H}" rx="16" fill="{c['bg']}"/>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{c['line']}"/>
<circle cx="{cx}" cy="{cy}" r="{R+22}" fill="none" stroke="{c['line']}" stroke-dasharray="2 6"/>
<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{c['accent']}" stroke-width="1.4" opacity="0.65"/>
<polygon points="{hex_pts(-math.pi/2, R)}" fill="none" stroke="{c['accent']}" opacity="0.4"/>
<polygon points="{hex_pts(math.pi/2, R)}" fill="none" stroke="{c['accent']}" opacity="0.4"/>
{dots}
<circle cx="{cx}" cy="{cy}" r="52" fill="{c['bg']}"/>
{wave(c, cx, cy, n=13, gap=7, amp=46, color=c['wave'], color2=c['wave2'])}
<text x="48" y="66" font-family="{MONO}" font-size="13" letter-spacing="3" fill="{c['accent']}">KEIN5 · RUST / VR / SPEECH</text>
<text x="46" y="118" font-family="{FONT}" font-size="46" font-weight="800" fill="{c['ink']}">keichan</text>
<text x="48" y="158" font-family="{FONT}" font-size="18.5" font-weight="600" fill="{c['ink']}">A node graph for speech, translation and captions</text>
<text x="48" y="188" font-family="{FONT}" font-size="14.5" fill="{c['sub']}">I build ASTAROT, which composes speech recognition, translation,</text>
<text x="48" y="210" font-family="{FONT}" font-size="14.5" fill="{c['sub']}">captions and read-aloud as a node graph — built around VRChat, not limited to it.</text>'''
    return svg(W, H, body, "keichan — a node graph for speech, translation and captions")

# repo, english lines, japanese line, meta, fallback status
PROJECTS = [
 ("trimasel", ["Type Japanese and English in SteamVR without", "taking the headset off. A standalone overlay keyboard."],
  "ヘッドセットを着けたまま打てるVR向け日本語入力", "Rust · Windows / SteamVR", "in development"),
 ("sergulath", ["Capture and test SteamVR overlays from the command", "line, with a real or virtual headset."],
  "SteamVRオーバーレイを実機で操作して確認するツール", "Python · Windows / Linux", None),
 ("segal", ["A design system for CPUI: shared themes, controls", "and settings layouts for Rust desktop apps."],
  "Rustのデスクトップアプリ向けデザインシステム", "Rust · CPUI", "in development"),
 ("decarabia", ["A package manager for local AI models. Manifests,", "hashes, licenses and integrity, checked offline."],
  "ローカルAIモデルのパッケージマネージャー", "Rust · Linux / Windows", None),
 ("lucifer", ["xfer copies one large file between machines and", "only shows the destination once it has verified it."],
  "検証が終わるまで完成名を出さないファイル転送", "Rust · Linux", None),
 ("naberius", ["Follows the audio path through PipeWire, so you can", "see what changed when your voice cut out."],
  "音切れの原因をPipeWire側から追う検査CLI", "Rust · Linux / PipeWire", "early"),
 ("aglasis", ["An agent skill that turns Discord feedback into", "GitHub Issue drafts the maintainer approves first."],
  "Discordの要望を承認つきでIssueにするスキル", "Agent skill · Discord / GitHub", "skill"),
 ("astarot-avatar-link", ["Shows translation, read-aloud and voice changer", "status on your VRChat avatar, over OSC."],
  "ASTAROTの状態をアバターに表示するギミック", "C# · Unity / VRChat", None),
]

def pill(c, text, right, y=22):
    w = 16 + len(text) * 7.2
    return (f'<rect x="{right-w:.0f}" y="{y}" width="{w:.0f}" height="22" rx="11" fill="{c["pill"]}"/>'
            f'<text x="{right-w/2:.0f}" y="{y+15}" text-anchor="middle" font-family="{MONO}" font-size="11.5" fill="{c["accent"]}">{esc(text)}</text>')

def tile(theme, repo, lines, ja, meta, status):
    c = THEMES[theme]; W, H = 434, 172
    uri, (lw, lh) = logo_uri(repo, theme)
    h = 40; w = min(250, h * lw / lh); h = w * lh / lw
    body = f'''
<rect width="{W}" height="{H}" rx="14" fill="{c['card']}"/>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="{c['line']}"/>
<image href="{uri}" x="22" y="{18+(40-h)/2:.0f}" width="{w:.0f}" height="{h:.0f}"/>
{pill(c, status, W-20, 24)}
<text x="24" y="92" font-family="{FONT}" font-size="14.5" fill="{c['ink']}">{esc(lines[0])}</text>
<text x="24" y="114" font-family="{FONT}" font-size="14.5" fill="{c['ink']}">{esc(lines[1])}</text>
<text x="24" y="140" font-family="{FONT}" font-size="12.5" fill="{c['sub']}">{esc(ja)}</text>
<text x="24" y="161" font-family="{MONO}" font-size="11" fill="{c['faint']}">{esc(meta)}</text>'''
    return svg(W, H, body, f"{repo}: {' '.join(lines)}")

def astarot_card(theme, version):
    c = THEMES[theme]; W, H = 880, 196
    uri, (lw, lh) = logo_uri("astarot", theme, 800)
    w = 300; h = w * lh / lw
    feats = [("Speech recognition", "音声認識"), ("Translation", "翻訳"), ("Captions", "字幕"),
             ("Read-aloud", "読み上げ"), ("Voice conversion", "ボイスチェンジ"), ("OCR", "OCR")]
    chips, x = "", 36
    for en, ja in feats:
        cw = 26 + len(en) * 7.4
        chips += (f'<rect x="{x}" y="146" width="{cw:.0f}" height="28" rx="14" fill="{c["pill"]}"/>'
                  f'<text x="{x+cw/2:.0f}" y="164" text-anchor="middle" font-family="{FONT}" font-size="12.5" font-weight="600" fill="{c["accent"]}">{en}</text>')
        x += cw + 10
    body = f'''
<rect width="{W}" height="{H}" rx="16" fill="{c['card']}"/>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{c['line']}"/>
<rect x="0" y="0" width="6" height="{H}" rx="3" fill="{c['accent']}"/>
<image href="{uri}" x="34" y="24" width="{w}" height="{h:.0f}"/>
{pill(c, version or "in development", W-32, 30)}
{wave(c, 760, 92, n=17, gap=7, amp=40, color=c['wave2'], color2=c['wave'], seed=2.1)}
<text x="36" y="116" font-family="{FONT}" font-size="15.5" fill="{c['ink']}">Compose speech recognition, translation, captions and read-aloud as a node graph,</text>
<text x="36" y="138" font-family="{FONT}" font-size="15.5" fill="{c['ink']}">with local models on Windows and Linux. <tspan fill="{c['sub']}" font-size="13.5">音声認識、翻訳、字幕、読み上げをノードグラフで組み立てるツールです。主な用途はVRChatです。</tspan></text>
{chips}'''
    return svg(W, H, body, "ASTAROT — a node graph for speech recognition, translation, captions and read-aloud")

def principles(theme):
    c = THEMES[theme]; W, H = 880, 150
    items = [("Verify on real hardware", ["VR and audio claims come from a", "headset and a microphone, not from", "a test that cannot fail."]),
             ("Local first", ["Speech and translation models run", "on your own PC where they can.", "No account needed to talk."]),
             ("Dependencies wait", ["A new tool or library version waits", "at least 14 days after release", "before I adopt it."])]
    body = f'<rect width="{W}" height="{H}" rx="16" fill="{c["bg"]}"/><rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="16" fill="none" stroke="{c["line"]}"/>'
    for i, (t, lines) in enumerate(items):
        x = 36 + i * 290
        body += f'<text x="{x}" y="44" font-family="{MONO}" font-size="12" fill="{c["accent"]}">0{i+1}</text>'
        body += f'<text x="{x+30}" y="45" font-family="{FONT}" font-size="16" font-weight="700" fill="{c["ink"]}">{t}</text>'
        for j, l in enumerate(lines):
            body += f'<text x="{x}" y="{74+j*21}" font-family="{FONT}" font-size="13.5" fill="{c["sub"]}">{esc(l)}</text>'
    return svg(W, H, body, "How I work: verify on real hardware, local first, dependencies wait")


# Projects published somewhere other than GitHub releases: repo -> pill text.
# Segal ships on crates.io (v0.3.0, 2026-12-25) and has no GitHub release.
PILL_OVERRIDES = {"segal": "v0.3.0 · crates.io"}

if __name__ == "__main__":
    versions = {r: latest_release(r) for r in ["astarot"] + [p[0] for p in PROJECTS]}
    versions.update(PILL_OVERRIDES)
    print(versions)
    for theme in THEMES:
        (ASSETS / f"hero-{theme}.svg").write_text(hero(theme))
        (ASSETS / f"astarot-{theme}.svg").write_text(astarot_card(theme, versions["astarot"]))
        (ASSETS / f"principles-{theme}.svg").write_text(principles(theme))
        for repo, lines, ja, meta, fb in PROJECTS:
            status = versions.get(repo) or fb or "in development"
            (ASSETS / f"tile-{repo}-{theme}.svg").write_text(tile(theme, repo, lines, ja, meta, status))
    print("done")
