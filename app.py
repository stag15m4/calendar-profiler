import uuid
import os
import re
from xml.sax.saxutils import escape as xml_escape

from flask import Flask, request, Response, render_template_string, abort

app = Flask(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Erwin Mills Calendar Setup</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background-color: #f5f5f7; padding: 40px 20px; display: flex; justify-content: center; }
        .card { background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); max-width: 400px; width: 100%; }
        h2 { margin-top: 0; color: #1d1d1f; }
        p.intro { color: #6e6e73; font-size: 14px; line-height: 1.4; }
        label { display: block; margin: 15px 0 5px; font-weight: 600; color: #86868b; font-size: 13px; }
        input[type="email"], input[type="text"], input[type="password"] {
            width: 100%; padding: 10px; border: 1px solid #d2d2d7; border-radius: 6px; box-sizing: border-box; font-size: 16px;
        }
        button { background-color: #0071e3; color: white; border: none; padding: 12px; width: 100%; border-radius: 6px; font-weight: 600; margin-top: 20px; cursor: pointer; font-size: 15px; }
        button:hover { background-color: #0077ed; }
        .steps { margin-top: 24px; padding-top: 20px; border-top: 1px solid #f0f0f2; }
        .steps h3 { font-size: 13px; color: #86868b; margin-bottom: 8px; }
        .steps ol { padding-left: 18px; margin: 0; color: #424245; font-size: 13px; line-height: 1.7; }
        .error { background: #fff1f0; color: #b3271e; padding: 10px 14px; border-radius: 6px; font-size: 13px; margin-bottom: 16px; }
    </style>
</head>
<body>
    <div class="card">
        <h2>EMCC Calendar Setup</h2>
        <p class="intro">Enter your details below to add the shop calendar to your iPhone automatically.</p>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        <form action="/generate-profile" method="POST" autocomplete="off">
            <label for="name">Your Name</label>
            <input type="text" id="name" name="name" placeholder="Brianna" required>

            <label for="email">Fastmail Email</label>
            <input type="email" id="email" name="email" placeholder="name@erwinmills.com" required>

            <label for="password">App-Specific Password</label>
            <input type="password" id="password" name="password" placeholder="App-specific password" required>

            <button type="submit">Download Configuration</button>
        </form>
        <div class="steps">
            <h3>WHAT HAPPENS NEXT</h3>
            <ol>
                <li>Tap Download. Safari will download a profile.</li>
                <li>Open the <strong>Settings</strong> app — you'll see "Profile Downloaded" near the top.</li>
                <li>Tap it, then tap <strong>Install</strong> in the top right (twice).</li>
                <li>You may see a "Not Verified" warning &mdash; that's expected for this profile. Tap Install anyway to continue.</li>
                <li>Your calendar will appear automatically in the Calendar app.</li>
            </ol>
        </div>
    </div>
</body>
</html>
"""

PROFILE_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>PayloadContent</key>
    <array>
        <dict>
            <key>CalDAVAccountDescription</key>
            <string>Erwin Mills Calendar</string>
            <key>CalDAVHostName</key>
            <string>caldav.fastmail.com</string>
            <key>CalDAVPort</key>
            <integer>443</integer>
            <key>CalDAVUseSSL</key>
            <true/>
            <key>CalDAVUsername</key>
            <string>{email}</string>
            <key>CalDAVPassword</key>
            <string>{password}</string>
            <key>CalDAVPrincipalURL</key>
            <string>https://caldav.fastmail.com/dav/principals/user/{email}/</string>
            <key>PayloadDescription</key>
            <string>Configures the Erwin Mills shared Fastmail calendar for {name}.</string>
            <key>PayloadDisplayName</key>
            <string>CalDAV (Erwin Mills)</string>
            <key>PayloadIdentifier</key>
            <string>com.erwinmills.calendar.{unique_id}</string>
            <key>PayloadType</key>
            <string>com.apple.caldav.account</string>
            <key>PayloadUUID</key>
            <string>{uuid_payload}</string>
            <key>PayloadVersion</key>
            <integer>1</integer>
        </dict>
    </array>
    <key>PayloadDisplayName</key>
    <string>Erwin Mills Calendar Configuration</string>
    <key>PayloadIdentifier</key>
    <string>com.erwinmills.profile.{unique_id}</string>
    <key>PayloadOrganization</key>
    <string>Erwin Mills Coffee Company</string>
    <key>PayloadRemovalDisallowed</key>
    <false/>
    <key>PayloadType</key>
    <string>Configuration</string>
    <key>PayloadUUID</key>
    <string>{uuid_profile}</string>
    <key>PayloadVersion</key>
    <integer>1</integer>
</dict>
</plist>
"""


@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, error=None)


@app.route('/generate-profile', methods=['POST'])
def generate_profile():
    name = (request.form.get('name') or '').strip()
    email = (request.form.get('email') or '').strip()
    password = request.form.get('password') or ''

    if not name or not email or not password:
        return render_template_string(HTML_TEMPLATE, error="Please fill in every field."), 400
    if not EMAIL_RE.match(email):
        return render_template_string(HTML_TEMPLATE, error="That doesn't look like a valid email address."), 400

    unique_id = re.sub(r'[^A-Za-z0-9]', '.', email)

    profile_xml = PROFILE_TEMPLATE.format(
        name=xml_escape(name),
        email=xml_escape(email),
        password=xml_escape(password),
        unique_id=unique_id,
        uuid_payload=str(uuid.uuid4()),
        uuid_profile=str(uuid.uuid4()),
    )

    return Response(
        profile_xml,
        mimetype="application/x-apple-aspen-config",
        headers={
            "Content-Disposition": "attachment; filename=emcc_calendar.mobileconfig",
            "Cache-Control": "no-store",
        },
    )


if __name__ == "__main__":
    # Railway passes the port dynamically as an environment variable
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
