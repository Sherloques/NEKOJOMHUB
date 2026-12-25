"""
NekojomHuB - game launcher.

This is the heart of the multi-instance system. For each account we obtain a
short-lived authentication ticket from the account's `.ROBLOSECURITY` cookie
and then open the `roblox-player://` URI. Because the launch carries a valid
ticket (exactly like Roblox Account Manager does) the client does NOT prompt
for "human verification" on join.

Only Windows can actually open the roblox-player protocol; on other platforms
we log the URI instead so the logic can be exercised/tested.
"""
import os
import random
import re
import time

import requests

from neko import config as C
from neko.config import AUTH_TICKET_URL, IS_WINDOWS, log

# Matches place ids and job ids out of common Roblox URLs.
PLACE_RE = re.compile(r"/games/(\d+)")
JOB_RE = re.compile(r"(?:server|gameId)/([0-9a-f-]{36})", re.IGNORECASE)
JOB_QUERY_RE = re.compile(r"(?:serverId|gameId|jobId)=([0-9a-fA-F-]{36})", re.IGNORECASE)
PRIVATE_RE = re.compile(r"privateServerLinkCode=([A-Za-z0-9]+)")


def get_auth_ticket(cookie: str, timeout: float = 10.0):
    """Return a fresh authentication ticket for the given cookie, or None."""
    if not cookie:
        return None
    s = requests.Session()
    s.cookies.set(".ROBLOSECURITY", cookie, domain=".roblox.com")
    s.headers.update({
        "User-Agent": f"{C.APP_NAME}/{C.APP_VERSION}",
        "Content-Type": "application/json",
        "Referer": "https://www.roblox.com/",
    })
    try:
        r = s.post(AUTH_TICKET_URL, timeout=timeout)
        if r.status_code == 403 and "x-csrf-token" in r.headers:
            s.headers["x-csrf-token"] = r.headers["x-csrf-token"]
            r = s.post(AUTH_TICKET_URL, timeout=timeout)
        ticket = r.headers.get("rbx-authentication-ticket")
        if ticket:
            return ticket
        log("No auth ticket in response (signed out?):", r.status_code)
        return None
    except Exception as e:
        log("auth ticket request failed:", e)
        return None


def build_uri(ticket: str, place_id: str, job_id: str = None) -> str:
    """Construct the roblox-player:// URI used to launch the client."""
    btid = random.randint(100000000, 999999999)
    launch_time = int(time.time() * 1000)
    uri = (
        f"roblox-player:1/launchtoken={ticket}"
        f"/browsertrackerid={btid}"
        f"/robloxLocale=en_us/gameLocale=en_us"
        f"/launchtime={launch_time}"
        f"/placeid/{place_id}"
        f"/authticket/{ticket}/"
    )
    if job_id:
        uri += f"GameId/{job_id}/"
    return uri


def parse_game_link(url: str):
    """Extract (place_id, job_id) from a Roblox game / server link."""
    place = PLACE_RE.search(url)
    job = JOB_RE.search(url) or JOB_QUERY_RE.search(url)
    private = PRIVATE_RE.search(url)
    return (
        place.group(1) if place else "",
        job.group(1) if job else "",
        private.group(1) if private else "",
    )


def launch(cookie: str, place_id: str, job_id: str = None,
           dry_run: bool = False) -> bool:
    """Launch Roblox for one account. Returns True on success."""
    if not place_id:
        log("launch: missing place_id")
        return False
    ticket = get_auth_ticket(cookie)
    if not ticket:
        return False
    uri = build_uri(ticket, place_id, job_id)
    if dry_run or not IS_WINDOWS:
        log("DRY-RUN launch URI:", uri)
        return True
    try:
        os.startfile(uri)
        return True
    except Exception as e:
        log("failed to launch:", e)
        return False


def launch_account(account, place_id: str = None, job_id: str = None,
                  dry_run: bool = False) -> bool:
    """Convenience wrapper using an Account object."""
    pid = place_id or account.place_id
    return launch(account.cookie, pid, job_id, dry_run=dry_run)
