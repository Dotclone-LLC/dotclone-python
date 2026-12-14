"""Place one outbound call.  Usage: python place_call.py AGENT_ID +14155551234"""
import sys

from dotclone import Dotclone, InsufficientCreditsError

client = Dotclone()  # DOTCLONE_API_KEY
try:
    result = client.calls.create(workflow_id=sys.argv[1], to_number=sys.argv[2])
    print(result)
except InsufficientCreditsError:
    print("Not enough credit. Top up in the Dotclone app.")
