import re

# Read app.py
with open("app.py", "r", encoding="utf-8") as f:
    code = f.read()

# Define color replacements
replacements = {
    "#7C3AED": "#2563EB",  # Royal Blue
    "#7c3aed": "#2563eb",
    "#6D28D9": "#1D4ED8",  # Darker Royal Blue
    "#6d28d9": "#1d4ed8",
    "#EDE9FE": "#EFF6FF",  # Light Blue BG
    "#ede9fe": "#eff6ff",
    "#C4B5FD": "#BFDBFE",  # Light Blue Border
    "#c4b5fd": "#bfdbfe",
    "#A78BFA": "#93C5FD",  # Muted Blue
    "#a78bfa": "#93c5fd",
    "#FF642D": "#FF7A00",  # Ahrefs Orange
    "#ff642d": "#ff7a00",
}

for old, new in replacements.items():
    code = code.replace(old, new)

# 1. Update _DASHBOARD_CSS
# Locate _DASHBOARD_CSS in app.py
# We can inject global resets for text-decoration, caret-color, and space tightening
css_injection = """
/* ── Global Styles Overrides ── */
a, a:hover, a * {
    text-decoration: none !important;
}
input, textarea {
    caret-color: #2563EB !important;
}
.block-container {
    padding: 0 2rem 2.5rem 2rem !important;
}
"""
code = code.replace("/* ── Reset & Base ──────────────────────────────────────────────────────── */", 
                    "/* ── Reset & Base ──────────────────────────────────────────────────────── */" + css_injection)

# 2. Update _handle_query() to save q
# Locate _handle_query() function
handle_query_old = """def _handle_query():
    target = st.query_params.get("go")
    if isinstance(target, list):
        target = target[0] if target else None

    kw_url = st.query_params.get("kw_url")
    if isinstance(kw_url, list):
        kw_url = kw_url[0] if kw_url else None
    if kw_url:
        st.session_state.kw_url = kw_url
        st.session_state.audit_url = kw_url
        st.session_state.tracker_url = kw_url
        st.session_state.comp_url = kw_url
        st.session_state.backlink_url = kw_url
        st.session_state.gap_url = kw_url

    name = ROUTE_MAP.get(str(target or "").strip().lower())
    if name and st.session_state.get("page") != name:
        st.session_state.page = name
        st.session_state.show_landing = False"""

handle_query_new = """def _handle_query():
    target = st.query_params.get("go")
    if isinstance(target, list):
        target = target[0] if target else None

    # Retrieve q parameter from landing page search
    q_val = st.query_params.get("q")
    if isinstance(q_val, list):
        q_val = q_val[0] if q_val else None

    if q_val:
        st.session_state.kw_url = q_val
        st.session_state.audit_url = q_val
        st.session_state.tracker_url = q_val
        st.session_state.comp_url = q_val
        st.session_state.backlink_url = q_val
        st.session_state.gap_url = q_val

    name = ROUTE_MAP.get(str(target or "").strip().lower())
    if name and st.session_state.get("page") != name:
        st.session_state.page = name
        st.session_state.show_landing = False"""

code = code.replace(handle_query_old, handle_query_new)

# Let's save the file back
with open("app.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Rethemed and modified query handler.")
