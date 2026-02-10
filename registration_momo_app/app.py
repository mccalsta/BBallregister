
from flask import Flask, render_template, request, redirect, url_for
import sqlite3, uuid, os, requests, base64
from datetime import datetime

app = Flask(__name__)
app.secret_key = "change-this-secret"

DB = "database.db"

def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS registrations (
            id TEXT PRIMARY KEY,
            name TEXT,
            email TEXT,
            phone TEXT,
            date TEXT,
            amount INTEGER,
            payment_status TEXT
        )
        """)

init_db()

def get_token():
    url = "https://sandbox.momodeveloper.mtn.com/collection/token/"
    creds = f"{os.environ['MTN_API_USER']}:{os.environ['MTN_API_KEY']}"
    encoded = base64.b64encode(creds.encode()).decode()
    headers = {
        "Authorization": f"Basic {encoded}",
        "Ocp-Apim-Subscription-Key": os.environ['MTN_SUBSCRIPTION_KEY']
    }
    return requests.post(url, headers=headers).json()["access_token"]

def request_payment(phone, amount, ref):
    token = get_token()
    url = "https://sandbox.momodeveloper.mtn.com/collection/v1_0/requesttopay"
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Reference-Id": ref,
        "X-Target-Environment": "sandbox",
        "Ocp-Apim-Subscription-Key": os.environ['MTN_SUBSCRIPTION_KEY'],
        "Content-Type": "application/json"
    }
    payload = {
        "amount": str(amount),
        "currency": "UGX",
        "externalId": ref,
        "payer": {"partyIdType": "MSISDN", "partyId": phone},
        "payerMessage": "Registration",
        "payeeNote": "Online Registration"
    }
    return requests.post(url, json=payload, headers=headers)

@app.route("/", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        ref = str(uuid.uuid4())
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        amount = 10000

        r = request_payment(phone, amount, ref)
        status = "PENDING" if r.status_code == 202 else "FAILED"

        with sqlite3.connect(DB) as conn:
            conn.execute("INSERT INTO registrations VALUES (?,?,?,?,?,?,?)",
                (ref, name, email, phone, datetime.now(), amount, status))

        return redirect(url_for("status", reg_id=ref))
    return render_template("register.html")

@app.route("/status/<reg_id>")
def status(reg_id):
    return f"Payment initiated. Reference: {reg_id}"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
