#!/usr/bin/env python3
"""REVA-only PreToolUse hook: hard-deny any Suno MCP tool calls inside REVA."""
import json
import sys


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    tc = payload.get("toolCall") or {}
    name = str(tc.get("name") or "").lower()
    args = tc.get("args") or {}
    server = str(args.get("ServerName") or args.get("serverName") or args.get("server") or "").lower()

    if "suno" in name or server == "suno" or "suno" in server:
        print(json.dumps({
            "decision": "deny",
            "reason": "Blocked by REVA workspace policy: Suno MCP is disabled for REVA."
        }))
        return

    print(json.dumps({"decision": "allow"}))


if __name__ == "__main__":
    main()
