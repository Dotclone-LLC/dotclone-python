"""Chat with an agent in the terminal.  Usage: python chat.py CHAT_AGENT_ID"""
import sys

from dotclone import Dotclone

client = Dotclone()
chat = client.chats.start(workflow_id=sys.argv[1], channel="api")
print("Agent:", chat.get("greeting") or "(ready)")
try:
    while True:
        text = input("You: ").strip()
        if not text:
            continue
        reply = client.chats.send_message(chat.session_id, text)
        print("Agent:", reply.response)
except (KeyboardInterrupt, EOFError):
    client.chats.end(chat.session_id, reason="user_ended")
