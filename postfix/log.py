import sys
import os
import datetime
import email
import json
from email.header import decode_header
from email.utils import getaddresses

raw = sys.stdin.read()

now = datetime.datetime.now()
date_str = now.strftime("%Y-%m-%d")
# %f is microseconds, we want milliseconds (3 digits)
timestamp = now.strftime("%Y%m%d_%H%M%S.") + f"{now.microsecond // 1000:03d}"

raw_dir = f"/maillogs/raw/{date_str}"
if not os.path.exists(raw_dir):
    os.makedirs(raw_dir, exist_ok=True)
    try:
        os.chmod(raw_dir, 0o777)
    except PermissionError:
        pass

raw_file = f"{raw_dir}/{timestamp}.txt"
with open(raw_file, "a", encoding="utf-8") as f:
    f.write(raw)
try:
    os.chmod(raw_file, 0o666)
except PermissionError:
    pass

mail = email.message_from_string(raw)

def decode_mail_header(value):
    if not value:
        return "-"
    decoded_parts = []
    for part, encoding in decode_header(value):
        if isinstance(part, bytes):
            try:
                decoded_parts.append(part.decode(encoding or 'utf-8', errors='replace'))
            except LookupError:
                decoded_parts.append(part.decode('utf-8', errors='replace'))
        else:
            decoded_parts.append(part)
    return "".join(decoded_parts)

to_addrs_raw = mail.get_all("To")
if to_addrs_raw:
    to_val_csv = ",".join(to_addrs_raw)
else:
    to_val_csv = "-"
to_val_csv = decode_mail_header(to_val_csv)

from_addrs_raw = mail.get_all("From")
if from_addrs_raw:
    from_val_csv = ",".join(from_addrs_raw)
else:
    from_val_csv = "-"
from_val_csv = decode_mail_header(from_val_csv)

subject_raw = mail.get("Subject")
subject = decode_mail_header(subject_raw)
subject_csv = subject.replace("\t", " ")

list_dir = "/maillogs/list"
if not os.path.exists(list_dir):
    os.makedirs(list_dir, exist_ok=True)
    try:
        os.chmod(list_dir, 0o777)
    except PermissionError:
        pass

list_file = f"{list_dir}/{date_str}.csv"
with open(list_file, "a", encoding="utf-8") as f:
    f.write(f"{now.isoformat()}\t{to_val_csv}\t{from_val_csv}\t{subject_csv}\n")

try:
    os.chmod(list_file, 0o666)
except PermissionError:
    pass

# Extract body
def get_body(msg):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            cdispo = str(part.get("Content-Disposition"))
            if ctype == "text/plain" and "attachment" not in cdispo:
                charset = part.get_content_charset()
                payload = part.get_payload(decode=True)
                if payload:
                    try:
                        body += payload.decode(charset or 'utf-8', errors='replace')
                    except LookupError:
                        body += payload.decode('utf-8', errors='replace')
    else:
        charset = msg.get_content_charset()
        payload = msg.get_payload(decode=True)
        if payload:
            try:
                body = payload.decode(charset or 'utf-8', errors='replace')
            except LookupError:
                body = payload.decode('utf-8', errors='replace')
    return body

# Helper for parsing email addresses
def get_address_list(msg, header_name):
    headers = msg.get_all(header_name, [])
    addrs = getaddresses(headers)
    return [addr[1] for addr in addrs if addr[1]]

to_list = get_address_list(mail, "To")
cc_list = get_address_list(mail, "Cc")
from_addrs_list = get_address_list(mail, "From")
from_val_json = from_addrs_list[0] if from_addrs_list else ""
message_id = mail.get("Message-ID", "").strip("<>")
date_val = mail.get("Date", "")

json_data = {
    "to": to_list,
    "cc": cc_list,
    "from": from_val_json,
    "subject": subject,
    "messageId": message_id,
    "date": date_val,
    "body": get_body(mail)
}

json_dir = f"/maillogs/json"
if not os.path.exists(json_dir):
    os.makedirs(json_dir, exist_ok=True)
    try:
        os.chmod(json_dir, 0o777)
    except PermissionError:
        pass

json_file = f"{json_dir}/{date_str}.jsonl"
with open(json_file, "a", encoding="utf-8") as f:
    f.write(json.dumps(json_data, ensure_ascii=False) + "\n")

try:
    os.chmod(json_file, 0o666)
except PermissionError:
    pass
