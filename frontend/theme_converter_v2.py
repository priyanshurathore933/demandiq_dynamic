import re
import os

files_to_process = [
    "src/App.jsx",
    "src/SocialTab.jsx",
    "src/ValidationTab.jsx",
]

def process_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()

    # Revert to Light colorful theme specifics
    
    # 1. Backgrounds & Cards
    # In case there are remaining rgba backgrounds
    text = text.replace('"rgba(255,255,255,.05)"', '"#f8fafc"')
    text = text.replace('"rgba(255,255,255,.04)"', '"#ffffff"')
    text = text.replace('background: "rgba(255,255,255,.04)"', 'background: "#ffffff"')
    text = text.replace('background:"rgba(255,255,255,.04)"', 'background:"#ffffff"')
    text = text.replace('background: "rgba(255,255,255,.05)"', 'background: "#f8fafc"')
    text = text.replace('background:"rgba(255,255,255,.05)"', 'background:"#f8fafc"')
    
    # 2. Border radius & padding (SaaS Style)
    text = text.replace('borderRadius: 16', 'borderRadius: 12')
    text = text.replace('borderRadius:16', 'borderRadius:12')
    text = text.replace('borderRadius: 24', 'borderRadius: 12')
    text = text.replace('borderRadius:24', 'borderRadius:12')
    
    # 3. Colors
    text = text.replace('#7c3aed', '#6366f1') # Indigo Primary
    text = text.replace('#4338ca', '#6366f1') # Indigo Primary (gradient part 2)
    text = text.replace('#10b981', '#22c55e') # Green Secondary
    text = text.replace('#f97316', '#f59e0b') # Orange Accent
    
    # 4. Remove dark linear-gradients
    text = re.sub(r'linear-gradient\([^)]+\)', '"#6366f1"', text) # Replace all linear gradients with solid primary
    
    # 5. Fix z-index dropdown bug in SocialTab
    # Although maybe I already fixed it, let's make sure overflow is not hidden and zIndex is 9999
    text = text.replace('zIndex: 50', 'zIndex: 9999')
    text = text.replace('overflow: "hidden"', 'overflow: "visible"')
    text = text.replace('overflowY: "auto"', 'overflowY: "auto", zIndex: 9999') # ensure it has zindex
    
    # 6. Specific button styles inside CSS in App.jsx
    text = text.replace('background:linear-gradient(135deg,#8b5cf6,#6366f1)', 'background:#6366f1')
    if filepath == "src/App.jsx":
        text = text.replace('.btn{display:inline-flex', '.btn{background:#6366f1;color:#fff;display:inline-flex')
        text = text.replace('.bgh{background:#ffffff', '.btn-sec{background:#ffffff;border:1px solid #cbd5e1;color:#1e293b} .bgh{background:#ffffff')

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(text)

for fp in files_to_process:
    if os.path.exists(fp):
        process_file(fp)

print("V2 Theme convert done!")
