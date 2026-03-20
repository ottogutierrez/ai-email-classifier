import sys
import os
from dotenv import load_dotenv
from imap_tools import MailBox, consts
from ollama import Client

load_dotenv()

# imap config
username = os.getenv("USERNAME")
app_password = os.getenv("APP_SPECIFIC_PASSWORD")
mail_server = "imap.mail.me.com"

# ollama config
ollama_host = "http://localhost:11434"
ollama_model = "llama3.2:3b"

class Categories:
    SUBSCRIPTION = "subscription"
    NOT_SUBSCRIPTION = "not a subscription"
    UNCERTAIN = "not certain"

def get_ollama_client():
    client = Client(host=ollama_host)
    return client

def get_model_prompt(msg) -> str:
    return f"""
- Classify whether this email is a subscription-style email.
- A subscription-style email is typically a newsletter, promotional offer, marketing campaign, mailing-list update, or recurring broad audience communication that a user may want to unsubscribe from.
- Do not classify the email as a subscription just because it is sent in bulk or contains footer links.
- Emails such as payment confirmations, receipts, invoices, order confirmations, account updates, onboarding/welcome emails, legal notices, policy updates, and security alerts should normally be classified as 'not a subscription' unless there is clear evidence that they are promotional mailing-list content.
- If uncertain, return 'not certain'
- Return only one exact label as one of:
    - subscription
    - not a subscription
    - not certain
Use only provided subject and structural evidence:
- subject: {msg['subject']}
- from: {msg['from']}
- text: {(msg['text'][:50]+'...' if len(msg['text'])>50 else msg['text'])}
"""

def fetch_today_mail():
    messages=[]
    try:
        with MailBox(mail_server).login(username, app_password,'Inbox') as mailbox:
            #fetch messages
            # use fetch(limit=n)
            for msg in  mailbox.fetch(
                mark_seen=False, 
                limit=10,
                sort=consts.SortCriteria.ARRIVAL_DT_DESC
                ):
                print(f"Subject: {msg.subject}")
                print(f"From: {msg.from_}")
                messages.append(extract_email_feature(msg))
    except Exception as e:
        print(f"An error ocurred: {e}")
        sys.exit()
    print("Successfully read emails.")
    return messages

def move_mails_to_folder(uids:[],folder:str):
    try:
        with MailBox(mail_server).login(username, app_password,'Inbox') as mailbox:
            mailbox.move(uids,folder)
    except Exception as e:
        print(f"An error ocurred: {e}")
        sys.exit()
    print(f"Successfully moved {len(uids)} messages to the {folder} folder")

def extract_email_feature(msg):
    return {
            "subject":msg.subject,
            "from":msg.from_,
            "text":msg.text,
            "uid":msg.uid
            }

def normalize_category_label(raw_text):
    norm_label = raw_text.strip().lower()
    if norm_label in [Categories.SUBSCRIPTION, Categories.NOT_SUBSCRIPTION, Categories.UNCERTAIN]:
        return norm_label
    return Categories.UNCERTAIN


def classify_email(msg)->Categories:
    if any(word in msg["subject"].lower() for word in ["account","agreement", "policy","security","statement","receipt","billing"]):
        return Categories.NOT_SUBSCRIPTION, "rule", None
    if "unsubscribe" in msg["text"].lower():
        return Categories.SUBSCRIPTION, "rule", None
    prompt = get_model_prompt(msg)
    client = get_ollama_client()
    try:
        response = client.generate(model= ollama_model ,prompt= prompt)
    except Exception as e:
        print(f"An error ocurred: {e}")
        return Categories.UNCERTAIN, "error", e
    label_text = response["response"]
    return normalize_category_label(label_text), "model", label_text


def main():
    messages = fetch_today_mail()
    messages_uids_to_move=[]
    # classify messages
    for msg in messages:
        classification, source, raw_output = classify_email(msg)
        debug_suffix = f"| raw: {raw_output}" if raw_output else ""
        print(f"From: {msg['from']} -> {msg['subject']}")
        print(f"---------> classified as {classification} via {source} {debug_suffix}")
        if classification == Categories.SUBSCRIPTION:
            print("** moving to folder**")
            messages_uids_to_move.append(msg['uid'])
    # move messages to the Subscription Folder
    if len(messages_uids_to_move)>0:
        move_mails_to_folder(messages_uids_to_move,"00-Subscriptions")  

if __name__ == "__main__":
    main()
    
