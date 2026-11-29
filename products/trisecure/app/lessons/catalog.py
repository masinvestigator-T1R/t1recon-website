"""
Lesson catalog for TriSecure.

Each lesson teaches how to RECOGNIZE and AVOID fraud, phishing, social
engineering, and common attack patterns. No exploit instructions, no
payloads, no guidance for attacking others.
"""

from __future__ import annotations

from typing import Any, Dict, List


LESSONS: List[Dict[str, Any]] = [
    {
        "id": "phishing-basics",
        "title": "Spot phishing messages",
        "minutes": 8,
        "summary": "Learn the red flags in emails, texts, and chat messages that try to steal logins or money.",
        "objectives": [
            "Identify urgent language and unexpected attachment/link patterns",
            "Check sender domains and display-name spoofing",
            "Choose a safe next step instead of clicking",
        ],
        "content": [
            {
                "heading": "What phishing looks like",
                "body": (
                    "Phishing messages pretend to be a trusted brand, bank, employer, or colleague. "
                    "They push you to click a link, open a file, or share a code. Your goal is to "
                    "pause and verify — never to 'test' the link by opening it."
                ),
            },
            {
                "heading": "Red flags to train yourself to notice",
                "body": (
                    "• Unexpected urgency ('account locked in 1 hour')\n"
                    "• Generic greeting with a high-stakes request\n"
                    "• Mismatched display name vs. actual email domain\n"
                    "• Links that do not match the real company domain (hover to preview)\n"
                    "• Requests for passwords, one-time codes, or gift cards\n"
                    "• Attachments you did not ask for (invoices, 'secure documents')"
                ),
            },
            {
                "heading": "Safe response",
                "body": (
                    "Close the message. Open the real site from a bookmark or by typing the known address. "
                    "If it claims to be your workplace, call a known number — not a number in the message. "
                    "Report the message to your email provider or IT team."
                ),
            },
        ],
        "scenarios": [
            {
                "prompt": (
                    "You get an email: 'Your payroll deposit failed — confirm your banking within 30 minutes' "
                    "from payroll-help@companny-hr.com with a 'Confirm now' button. What should you do?"
                ),
                "choices": [
                    "Click Confirm now so you are not paid late",
                    "Reply with your bank details so they can fix it",
                    "Ignore the link; open payroll via the official HR portal or call known HR",
                    "Forward it to friends so they can check if it looks real",
                ],
                "answer": 2,
                "explain": (
                    "The misspelled domain and urgent deposit threat are classic phishing. "
                    "Use a known-good portal or phone number — never the link or reply path in the message."
                ),
            },
            {
                "prompt": "A text says your package is held and asks you to 'pay a small customs fee' via a short link. Best action?",
                "choices": [
                    "Pay quickly so the package is not returned",
                    "Open the link only on Wi-Fi",
                    "Delete/report; check tracking on the carrier's official app or site",
                    "Send a photo of your credit card to verify",
                ],
                "answer": 2,
                "explain": "Carrier fee texts with short links are a common scam. Verify only inside the official app/site you already trust.",
            },
        ],
    },
    {
        "id": "social-engineering",
        "title": "Recognize social engineering",
        "minutes": 10,
        "summary": "See how scammers use trust, fear, and authority — and how to break the script safely.",
        "objectives": [
            "Name common pressure tactics (authority, urgency, secrecy)",
            "Refuse out-of-band verification traps",
            "Practice a verification habit for money and credential requests",
        ],
        "content": [
            {
                "heading": "The pattern",
                "body": (
                    "Social engineering manipulates people, not software. Attackers pose as IT support, "
                    "executives, banks, police, or relatives. They ask you to bypass normal process "
                    "'just this once.' Defensive habit: slow down and verify through a channel you initiate."
                ),
            },
            {
                "heading": "Tactics to spot",
                "body": (
                    "• Authority: 'I'm from IT / the CRA / your CEO'\n"
                    "• Urgency: 'Do this before the audit / arrest / wire deadline'\n"
                    "• Secrecy: 'Don't tell anyone or you'll spoil the investigation'\n"
                    "• Helpfulness bait: 'I'll stay on the line while you install a remote tool'\n"
                    "• Reciprocity: small favor first, then a dangerous request"
                ),
            },
            {
                "heading": "Break the script",
                "body": (
                    "Hang up or end chat. Look up the organization yourself. Call back on a published number. "
                    "For money moves, use a second known person to confirm. Never install remote-access software "
                    "because a stranger told you to."
                ),
            },
        ],
        "scenarios": [
            {
                "prompt": (
                    "A caller says they are Microsoft support, your PC is infected, and you must install "
                    "their remote tool so they can 'clean it.' What do you do?"
                ),
                "choices": [
                    "Install the tool — they called you first so it must be real",
                    "Give them a one-time code from your authenticator app",
                    "Hang up; you did not request support — real vendors do not cold-call this way",
                    "Read them your password so they can check the account",
                ],
                "answer": 2,
                "explain": "Unsolicited 'tech support' remote-access calls are a well-known scam. Do not install their software or share codes.",
            }
        ],
    },
    {
        "id": "credential-traps",
        "title": "Fake login pages & credential traps",
        "minutes": 8,
        "summary": "Learn to spot lookalike sign-in pages and protect MFA codes.",
        "objectives": [
            "Inspect URL/TLS clues before typing credentials",
            "Treat unexpected MFA prompts as a warning",
            "Prefer bookmarks and password-manager fills",
        ],
        "content": [
            {
                "heading": "Lookalike pages",
                "body": (
                    "Fraud sites copy logos and layout. Check the address bar carefully: spelling, extra "
                    "subdomains, and odd top-level domains. Prefer opening sites from bookmarks or your "
                    "password manager's saved login."
                ),
            },
            {
                "heading": "MFA prompts you did not start",
                "body": (
                    "If your phone asks to approve a login you did not begin, tap No/Deny and change your "
                    "password from a known-good device. Never read a code to someone who called you."
                ),
            },
        ],
        "scenarios": [
            {
                "prompt": "You click an email link and land on a perfect copy of your bank login, but the URL is secure-bank-login.example-check.net. Next step?",
                "choices": [
                    "Log in — it looks identical and shows a lock icon somewhere on the page",
                    "Close it; open the bank via bookmark or official app",
                    "Enter a wrong password first to 'test' if it is fake",
                    "Email your password to the bank to ask if the page is real",
                ],
                "answer": 1,
                "explain": "Visual copies are easy. The domain is the tell. Use a bookmark/app; do not 'test' credentials on a suspicious page.",
            }
        ],
    },
    {
        "id": "payment-scams",
        "title": "Payment, gift-card, and wire scams",
        "minutes": 7,
        "summary": "Recognize requests that push irreversible payments and how to verify money moves.",
        "objectives": [
            "Spot gift-card and crypto payment pressure",
            "Verify invoice changes out-of-band",
            "Know that secrecy around payments is a warning sign",
        ],
        "content": [
            {
                "heading": "Irreversible payment pressure",
                "body": (
                    "Scammers prefer gift cards, crypto, and urgent wires because reversals are hard. "
                    "Government agencies and banks do not demand gift cards. A 'boss' email asking for "
                    "secret gift-card purchases is a classic fraud pattern — verify by phone using a known number."
                ),
            },
            {
                "heading": "Invoice redirect fraud",
                "body": (
                    "If a vendor suddenly sends new banking details, confirm with a known contact at that "
                    "company before paying. Do not rely on the email thread alone."
                ),
            },
        ],
        "scenarios": [
            {
                "prompt": "An email that looks like your CEO asks you to buy gift cards for a client surprise and keep it confidential. You should:",
                "choices": [
                    "Buy the cards — secrecy means it is important",
                    "Reply all with the card codes",
                    "Call or message the CEO on a known channel before spending anything",
                    "Send a photo of the cards to the email address",
                ],
                "answer": 2,
                "explain": "Gift-card CEO fraud relies on urgency and secrecy. Always confirm via a channel you already trust.",
            }
        ],
    },
    {
        "id": "account-takeover-signs",
        "title": "Signs of hacking attempts & account takeover",
        "minutes": 9,
        "summary": "Notice early warning signs that someone is trying to break into your accounts — and lock them down safely.",
        "objectives": [
            "Recognize password-reset and new-device alerts you did not cause",
            "Respond with password change + session revoke from a clean device",
            "Enable stronger MFA without sharing codes",
        ],
        "content": [
            {
                "heading": "Warning signs",
                "body": (
                    "• Password-reset emails you did not request\n"
                    "• Login alerts from unknown cities/devices\n"
                    "• Friends saying they got odd messages from your account\n"
                    "• Sent-mail folder with messages you did not write\n"
                    "• Disabled MFA or new recovery email you did not add"
                ),
            },
            {
                "heading": "Defensive response",
                "body": (
                    "From a device you trust: change the password, revoke other sessions, check recovery "
                    "options, and enable an authenticator app or hardware key. Tell contacts if your account "
                    "may have messaged them. Avoid links inside the suspicious alert email — use the app/site bookmark."
                ),
            },
        ],
        "scenarios": [
            {
                "prompt": "You receive 'New login from another country' and you have been home all day. Best first move?",
                "choices": [
                    "Ignore it",
                    "Click the email's 'review activity' link immediately",
                    "Open the service from a bookmark/app, review sessions, change password, revoke unknowns",
                    "Post your password in a forum to ask if it was leaked",
                ],
                "answer": 2,
                "explain": "Treat unexpected login alerts seriously, but manage the account through a known-good entry point — not the email link.",
            }
        ],
    },
    {
        "id": "everyday-hygiene",
        "title": "Everyday habits that block common attacks",
        "minutes": 6,
        "summary": "Simple ongoing habits: unique passwords, MFA, updates, and cautious sharing.",
        "objectives": [
            "Adopt unique passwords via a password manager",
            "Prefer MFA that is not SMS-only where possible",
            "Keep browsers and OS updated; be careful with shares",
        ],
        "content": [
            {
                "heading": "Habits that raise the bar",
                "body": (
                    "• Unique passwords per site (password manager)\n"
                    "• MFA on email, banking, cloud, and work SSO\n"
                    "• Automatic security updates\n"
                    "• Think before granting app permissions or cloud 'anyone with the link' shares\n"
                    "• Lock your screen; do not leave sessions open on shared devices"
                ),
            }
        ],
        "scenarios": [
            {
                "prompt": "Which habit most reduces damage if one site is breached?",
                "choices": [
                    "Reusing one strong password everywhere",
                    "Unique passwords per site plus MFA on email",
                    "Turning off updates to avoid change",
                    "Sharing passwords with coworkers in chat for convenience",
                ],
                "answer": 1,
                "explain": "Unique passwords contain a breach to one site; protecting email with MFA blocks many account-recovery takeovers.",
            }
        ],
    },
]


def list_lessons() -> List[Dict[str, Any]]:
    return [
        {
            "id": L["id"],
            "title": L["title"],
            "minutes": L["minutes"],
            "summary": L["summary"],
        }
        for L in LESSONS
    ]


def load_lesson(lesson_id: str) -> Dict[str, Any]:
    for L in LESSONS:
        if L["id"] == lesson_id:
            return L
    raise KeyError(lesson_id)
