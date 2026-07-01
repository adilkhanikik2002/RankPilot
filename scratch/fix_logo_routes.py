with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Replace dashboard logos to go=dashboard instead of root /
code = code.replace(
    '<a class="rp-footer-brand" href="/" target="_self">Rank<em>Pilot</em></a>',
    '<a class="rp-footer-brand" href="/?go=dashboard" target="_self">Rank<em>Pilot</em></a>'
)

code = code.replace(
    '<a href="/" target="_self" style="text-decoration:none;display:flex;justify-content:center;padding:18px 0 8px;">',
    '<a href="/?go=dashboard" target="_self" style="text-decoration:none;display:flex;justify-content:center;padding:18px 0 8px;">'
)

code = code.replace(
    '<a class="rp-topnav-logo" href="/" target="_self" style="display:flex;align-items:center;gap:10px;">',
    '<a class="rp-topnav-logo" href="/?go=dashboard" target="_self" style="display:flex;align-items:center;gap:10px;">'
)

# 2. Replace landing page logos to go=dashboard
code = code.replace(
    '<a class="lp-logo" href="/" target="_self">',
    '<a class="lp-logo" href="/?go=dashboard" target="_self">'
)

code = code.replace(
    '<a class="lp-footer-logo" href="/" target="_self">Rank<em>Pilot</em></a>',
    '<a class="lp-footer-logo" href="/?go=dashboard" target="_self">Rank<em>Pilot</em></a>'
)

# 3. Remove watermark HTML container from render_landing
code = code.replace(
    '<div class="lp-watermark">RANKPILOT</div>\n',
    ''
)
# Case with single quotes or no newline
code = code.replace(
    '<div class="lp-watermark">RANKPILOT</div>',
    ''
)

# 4. Remove watermark CSS class block from style block
css_watermark_pattern = """/* WATERMARK */
.lp-watermark {
    text-align: center;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: clamp(80px, 16vw, 190px);
    font-weight: 900;
    color: rgba(255, 255, 255, 0.02);
    letter-spacing: -0.05em;
    text-transform: uppercase;
    line-height: 0.8;
    padding: 48px 0 24px;
    background: #0E0E1A;
    user-select: none;
    border-top: 1px solid #1E1E36;
}"""

code = code.replace(css_watermark_pattern, '')

# Let's save the file back
with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated logo routing to /?go=dashboard and removed giant watermark logo.")
