with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# Replace the double-escaped literal '\n\n' syntax error back to regular newlines
code = code.replace("\\n\\ndef render_sidebar()", "\n\ndef render_sidebar()")

# Save it back
with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Fixed syntax error backslash literals.")
