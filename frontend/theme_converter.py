import re

with open("src/App.jsx", "r", encoding="utf-8") as f:
    text = f.read()

# Text colors
text = text.replace('"#e2e8f0"', '"#1e293b"')
text = text.replace('"rgba(148,163,184,.4)"', '"#94a3b8"')
text = text.replace('"rgba(148,163,184,.5)"', '"#64748b"')
text = text.replace('"rgba(148,163,184,.6)"', '"#64748b"')
text = text.replace('"rgba(148,163,184,.45)"', '"#64748b"')
text = text.replace('"rgba(148,163,184,.65)"', '"#64748b"')

# Background colors
text = text.replace('"rgba(255,255,255,.02)"', '"#ffffff"')
text = text.replace('"rgba(255,255,255,.03)"', '"#ffffff"')
text = text.replace('"rgba(255,255,255,.04)"', '"#ffffff"')
text = text.replace('"rgba(255,255,255,.05)"', '"#f8fafc"')
text = text.replace('"rgba(255,255,255,.06)"', '"#f1f5f9"')
text = text.replace('"rgba(255,255,255,.08)"', '"#e2e8f0"')
text = text.replace('"rgba(255,255,255,.1)"', '"#cbd5e1"')

# Specific dashboard icon colors that are too light
text = text.replace('"#c4b5fd"', '"#7c3aed"')
text = text.replace('"#7dd3fc"', '"#0ea5e9"')
text = text.replace('"#34d399"', '"#10b981"')
text = text.replace('"#fb923c"', '"#f97316"')

with open("src/App.jsx", "w", encoding="utf-8") as f:
    f.write(text)

print("Theme converted successfully!")
