# AI Email Classifier

This project connects to an IMAP inbox, classifies recent emails as subscription-style or not, and moves subscription emails into an existing folder.

## What It Does

- Reads recent emails from the `Inbox`
- Uses a hybrid classifier:
  - rule-based checks for obvious transactional/account emails
  - rule-based checks for obvious unsubscribe-style emails
  - local LLM fallback through Ollama for ambiguous cases
- Moves emails classified as `subscription` into the `00-Subscriptions` folder

## Current Labels

- `subscription`
- `not a subscription`
- `not certain`

Only emails classified as `subscription` are moved.

## Requirements

- Python 3
- An IMAP account reachable at `imap.mail.me.com`
- An app-specific password stored in environment variables
- Ollama running locally at `http://localhost:11434`
- The Ollama Python package installed
- The model `llama3.2:3b` pulled locally
- An existing IMAP folder named `00-Subscriptions`

## Environment Variables

Create a `.env` file with:

```env
USERNAME=your_email_username
APP_SPECIFIC_PASSWORD=your_app_specific_password
```

## Install Dependencies

```bash
pip install python-dotenv imap-tools ollama
```

## Ollama Setup

Make sure Ollama is running, then pull the model:

```bash
ollama pull llama3.2:3b
```

## Run

```bash
python main.py
```

## How Classification Works

The classifier uses this order:

1. If the subject looks like an account, agreement, policy, security, statement, receipt, or billing message, classify as `not a subscription`.
2. If the email body contains `unsubscribe`, classify as `subscription`.
3. Otherwise, send a short evidence summary to the local Ollama model.

For each email, the script prints:

- sender
- subject
- final classification
- whether the result came from a rule or from the model

## Notes

- This is intentionally conservative for account/security/payment-style email.
- The rules and prompt were tuned against real inbox examples.
- If the Ollama call fails, the email is classified as `not certain`.
