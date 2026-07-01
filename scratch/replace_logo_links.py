with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# Replace dashboard logo routes to point back to landing page (/)
code = code.replace(
    '<a class="rp-footer-brand" href="/?go=dashboard" target="_self">Rank<em>Pilot</em></a>',
    '<a class="rp-footer-brand" href="/" target="_self">Rank<em>Pilot</em></a>'
)

code = code.replace(
    '<a href="/?go=dashboard" target="_self" style="text-decoration:none;display:flex;justify-content:center;padding:18px 0 8px;">',
    '<a href="/" target="_self" style="text-decoration:none;display:flex;justify-content:center;padding:18px 0 8px;">'
)

code = code.replace(
    '<a class="rp-topnav-logo" href="/?go=dashboard" target="_self" style="display:flex;align-items:center;gap:10px;">',
    '<a class="rp-topnav-logo" href="/" target="_self" style="display:flex;align-items:center;gap:10px;">'
)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated dashboard logo routes to point to landing page root (/)")
