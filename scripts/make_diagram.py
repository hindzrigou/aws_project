from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1400, 980
parts = []
add = parts.append
add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, Helvetica, sans-serif">')
add('''<defs>
<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5 0 10z" fill="#232F3E"/></marker>
<marker id="arrow-muted" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5 0 10z" fill="#6B7785"/></marker>
<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-opacity=".15"/></filter>
</defs>''')
add(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')
add('<text x="40" y="46" font-size="25" font-weight="700" fill="#232F3E">Serverless REST API on AWS</text>')
add('<text x="40" y="69" font-size="13" fill="#6B7785">CloudFront · WAF · API Gateway · Cognito · Lambda · DynamoDB · X-Ray</text>')

# AWS Cloud and Region boundaries match the reference architecture style.
add('<rect x="150" y="92" width="1230" height="568" rx="6" fill="#FFFFFF" stroke="#232F3E" stroke-width="2"/>')
add('<rect x="150" y="92" width="34" height="34" fill="#232F3E"/>')
add('<text x="167" y="115" font-size="12" font-weight="700" fill="#FF9900" text-anchor="middle">AWS</text>')
add('<text x="194" y="115" font-size="14" font-weight="600" fill="#232F3E">AWS Cloud</text>')
add('<rect x="170" y="140" width="1190" height="500" rx="6" fill="#F7FAFD" stroke="#147EBA" stroke-width="1.5" stroke-dasharray="6 4"/>')
add('<text x="186" y="162" font-size="13" font-weight="600" fill="#147EBA">Region (e.g. eu-west-1)</text>')

def icon(cx, cy, color, glyph, name, subtitle=""):
    x, y = cx - 36, cy - 36
    add(f'<rect x="{x}" y="{y}" width="72" height="72" rx="8" fill="{color}" filter="url(#shadow)"/>')
    add(f'<text x="{cx}" y="{cy+9}" font-size="25" font-weight="700" fill="#FFFFFF" text-anchor="middle">{escape(glyph)}</text>')
    add(f'<text x="{cx}" y="{cy+57}" font-size="13" font-weight="700" fill="#232F3E" text-anchor="middle">{escape(name)}</text>')
    if subtitle:
        add(f'<text x="{cx}" y="{cy+73}" font-size="10.5" fill="#6B7785" text-anchor="middle">{escape(subtitle)}</text>')

def badge(x, y, number):
    add(f'<circle cx="{x}" cy="{y}" r="12" fill="#232F3E"/>')
    add(f'<text x="{x}" y="{y+4}" font-size="12" font-weight="700" fill="#FFFFFF" text-anchor="middle">{number}</text>')

def line(points, number=None, dashed=False):
    d = "M" + " L".join(f"{x},{y}" for x, y in points)
    color = "#6B7785" if dashed else "#232F3E"
    marker = "arrow-muted" if dashed else "arrow"
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8"{dash} marker-end="url(#{marker})"/>')
    if number is not None:
        index = max(0, (len(points) - 1) // 2)
        start, end = points[index], points[index + 1]
        badge((start[0] + end[0]) / 2, (start[1] + end[1]) / 2, number)

# User outside AWS; all AWS services use the compact colored tiles from the reference.
add('<circle cx="70" cy="331" r="14" fill="#4A5568"/>')
add('<path d="M42 380 Q42 353 70 353 Q98 353 98 380 Z" fill="#4A5568"/>')
add('<text x="70" y="402" font-size="13" font-weight="700" fill="#232F3E" text-anchor="middle">User</text>')
add('<text x="70" y="418" font-size="10.5" fill="#6B7785" text-anchor="middle">Web browser</text>')

CF, WAF, API, LAMBDA, DB = (300, 350), (470, 350), (650, 350), (830, 350), (1010, 350)
COGNITO = (650, 230)
S3, CW, XRAY, STREAM = (300, 535), (650, 535), (830, 535), (1200, 535)

icon(*CF, "#8C4FFF", "CF", "Amazon CloudFront", "HTTPS · OAC")
icon(*WAF, "#DD344C", "WAF", "AWS WAF", "Rate · OWASP · geo*")
icon(*API, "#E7157B", "API", "Amazon API Gateway", "REST · Cognito · cache + plan")
icon(*LAMBDA, "#ED7100", "λ", "AWS Lambda", "CRUD · Python 3.12")
icon(*DB, "#C925D1", "DB", "Amazon DynamoDB", "On-demand · GSI · Streams")
icon(*COGNITO, "#DD344C", "Co", "Amazon Cognito", "User Pool · Hosted UI")
icon(*S3, "#7AA116", "S3", "Amazon S3", "Private bucket · React SPA")
icon(*CW, "#E7157B", "CW", "Amazon CloudWatch", "Logs · Metrics · Alarms")
icon(*XRAY, "#E7157B", "X", "AWS X-Ray", "Distributed tracing")
icon(*STREAM, "#ED7100", "λ", "Stream processor", "DynamoDB change events")

# Numbered request, authentication, static-content and asynchronous event flows.
line([(98, 350), (264, 350)], 2)
line([(70, 315), (70, 230), (614, 230)], 1)
line([(336, 350), (434, 350)], 4)
line([(506, 350), (614, 350)], 5)
line([(686, 230), (720, 230), (720, 300), (650, 314)], 6)
line([(686, 350), (794, 350)], 7)
line([(866, 350), (974, 350)], 8)
line([(336, 386), (380, 410), (380, 535), (336, 535)], 3)
line([(650, 440), (650, 499)], 9, dashed=True)
line([(830, 440), (830, 499)], 9, dashed=True)
line([(1010, 440), (1010, 535), (1164, 535)], 9, dashed=True)

# Explanation panel, like the supplied reference.
add('<line x1="40" y1="687" x2="1360" y2="687" stroke="#D5DBE1"/>')
add('<text x="40" y="715" font-size="15" font-weight="700" fill="#232F3E">Request flow</text>')
steps = [
    "The user signs in through Cognito Hosted UI and receives a JWT.",
    "The browser loads the React app through CloudFront (HTTPS).",
    "CloudFront serves private S3 assets using Origin Access Control.",
    "CloudFront routes /api/* requests through the regional WAF.",
    "WAF applies rate / managed rules and optional country blocking.",
    "API Gateway validates Cognito JWT + usage-plan key; caches GET by JWT and status.",
    "API Gateway invokes the CRUD Lambda with scoped IAM permissions.",
    "Lambda accesses the caller's DynamoDB records; Streams triggers a second Lambda.",
    "X-Ray traces requests; API Gateway and Lambdas publish logs and metrics.",
]
for index, text in enumerate(steps):
    column = 0 if index < 5 else 1
    row = index if index < 5 else index - 5
    x, y = 40 + column * 675, 746 + row * 34
    badge(x + 12, y - 4, index + 1)
    add(f'<text x="{x+32}" y="{y}" font-size="11.5" fill="#232F3E">{escape(text)}</text>')
add('<text x="40" y="940" font-size="10.5" fill="#6B7785">* Geo blocking is configurable (none selected by default). WAF Bot Control is not enabled. API keys meter usage; Cognito remains the authentication mechanism.</text>')
add('</svg>')

root = Path(__file__).resolve().parents[1]
(root / "docs" / "architecture.svg").write_text("\n".join(parts), encoding="utf-8")
print("Generated docs/architecture.svg")
