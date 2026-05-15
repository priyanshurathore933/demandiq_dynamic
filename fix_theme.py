import re
import os

FILES = [
    r'c:\Users\HP\Desktop\demandiq_dynamic\frontend\src\App.jsx',
    r'c:\Users\HP\Desktop\demandiq_dynamic\frontend\src\ValidationTab.jsx'
]

def replace_colors(text):
    # Dark backgrounds
    text = text.replace('"#1a1a2e"', '"#ffffff"')
    text = text.replace("'#1a1a2e'", "'#ffffff'")
    # Placeholder base
    text = text.replace("1a1a2e", "f8fafc")
    
    # "rgba(255,255,255,.*)" commonly used for borders and faint backgrounds in dark mode
    text = re.sub(r'border:\s*"1px solid rgba\(255,\s*255,\s*255,\s*[^)]+\)"', 'border:"1px solid #e2e8f0"', text)
    text = re.sub(r'border:"1px solid rgba\(255,\s*255,\s*255,\s*[^)]+\)"', 'border:"1px solid #e2e8f0"', text)
    text = re.sub(r'borderBottom:"1px solid rgba\(255,\s*255,\s*255,\s*[^)]+\)"', 'borderBottom:"1px solid #e2e8f0"', text)
    text = re.sub(r'borderTop:"1px solid rgba\(255,\s*255,\s*255,\s*[^)]+\)"', 'borderTop:"1px solid #e2e8f0"', text)
    text = re.sub(r'border:\s*`1px solid \$\{.*?\}33`', 'border:"1px solid #e2e8f0"', text)

    text = re.sub(r'background:\s*"rgba\(255,\s*255,\s*255,\s*\.0[0-9]*\)"', 'background:"#f8fafc"', text)
    text = re.sub(r'background:"rgba\(255,\s*255,\s*255,\s*\.1\)"', 'background:"#f1f5f9"', text)
    text = re.sub(r'background:\s*"rgba\(255,\s*255,\s*255,\s*[^)]+\)"', 'background:"#f8fafc"', text)
    
    # stroke="rgba(255,255,255,.xx)"
    text = re.sub(r'stroke="rgba\(255,\s*255,\s*255,\s*[^)]+\)"', 'stroke="#cbd5e1"', text)
    
    return text

def fix_image_mapping(text):
    old_func_regex = re.compile(r'const getProductImage = \(name = ""\) => \{.*?\s+return "https://images.unsplash.com/photo-1491553895911-0055eca6402d\?w=400&h=280&fit=crop";\n\};', re.DOTALL)

    new_func = """const getProductImage = (name = "") => {
  const imgData = [
    { key: "earbud", img: "https://images.unsplash.com/photo-1606220588913-b3aacb4d2f46?w=400&h=280&fit=crop" },
    { key: "airpod", img: "https://images.unsplash.com/photo-1606220588913-b3aacb4d2f46?w=400&h=280&fit=crop" },
    { key: "headphone", img: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&h=280&fit=crop" },
    { key: "watch", img: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400&h=280&fit=crop" },
    { key: "laptop", img: "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400&h=280&fit=crop" },
    { key: "macbook", img: "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=400&h=280&fit=crop" },
    { key: "keyboard", img: "https://images.unsplash.com/photo-1541140532154-b024d705b90a?w=400&h=280&fit=crop" },
    { key: "mouse", img: "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400&h=280&fit=crop" },
    { key: "power bank", img: "https://images.unsplash.com/photo-1609091839311-d5365f9ff1c5?w=400&h=280&fit=crop" },
    { key: "charger", img: "https://images.unsplash.com/photo-1609091839311-d5365f9ff1c5?w=400&h=280&fit=crop" },
    { key: "phone", img: "https://images.unsplash.com/photo-1592750475338-74b7b21085ab?w=400&h=280&fit=crop" },
    { key: "tablet", img: "https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?w=400&h=280&fit=crop" },
    { key: "speaker", img: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400&h=280&fit=crop" },
    { key: "camera", img: "https://images.unsplash.com/photo-1502920917128-1aa500764cbd?w=400&h=280&fit=crop" },
    { key: "gaming", img: "https://images.unsplash.com/photo-1542751371-adc38448a05e?w=400&h=280&fit=crop" },
    { key: "bread", img: "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=400&h=280&fit=crop" },
    { key: "coffee", img: "https://images.unsplash.com/photo-1497935586351-b67a49e012bf?w=400&h=280&fit=crop" },
    { key: "shoes", img: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&h=280&fit=crop" },
  ];
  const n = name.toLowerCase();
  for (const item of imgData) {
    if (n.includes(item.key)) return item.img;
  }
  return "https://images.unsplash.com/photo-1491553895911-0055eca6402d?w=400&h=280&fit=crop";
};"""
    if old_func_regex.search(text):
        text = old_func_regex.sub(new_func, text)
        print("Replaced getProductImage.")
    else:
        print("getProductImage not found via regex.")
        
    return text

def fix_css(text):
    # CSS blocks inline App.jsx styles
    text = re.sub(r'border-radius:\s*16px', 'border-radius: 12px', text)
    text = re.sub(r'box-shadow:\s*0 4px 6px -1px rgba\(0,\s*0,\s*0,\s*0\.05\),\s*0 2px 4px -1px rgba\(0,\s*0,\s*0,\s*0\.03\)', 'box-shadow: 0 4px 12px rgba(0,0,0,0.08)', text)
    
    # App.jsx / ValidationTab dropdown z-index 9999
    # App.jsx: className="inp" for <select>
    text = text.replace('<select className="inp"', '<select className="inp" style={{position: "relative", zIndex: 9999}}')
    text = text.replace('style={{position: "relative", zIndex: 9999}} style={{', 'style={{position: "relative", zIndex: 9999, ')
    
    # ValidationTab <select> fixing
    import re
    # Look for style={{...}} inside select in ValidationTab
    text = re.sub(r'style=\{\{\s*background:\s*"#f8fafc",\s*border:\s*"1px solid #cbd5e1"', 'style={{position: "relative", zIndex: 9999, background:"#f8fafc", border:"1px solid #cbd5e1"', text)
    
    return text

for f in FILES:
    print(f"Processing {f}...")
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
        
    content = replace_colors(content)
    if 'App.jsx' in f:
        content = fix_image_mapping(content)
    content = fix_css(content)
    
    with open(f, 'w', encoding='utf-8') as file:
        file.write(content)
    print(f"Done processing {f}.")
