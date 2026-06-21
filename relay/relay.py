#!/usr/bin/env python3
"""Git relay: lets a cloud session delete agent-* branches and open PRs through this Mac.

Cloud side, run inside the repository:
  relay.py delete <branch> [--commit <sha>]
  relay.py open-pr <branch> <dev-base> --file <path or ->   (line 1 title, then a blank line and the body)
  relay.py status <id>

Mac side:
  relay.py serve | once | install | uninstall

A request is a branch relay/<id> holding only request.md; the answer is reply.md on the same branch.
Exit codes: 0 done, 1 refused or failed, 2 no answer yet.
"""
import argparse
import base64
import importlib.util
import json
import os
import plistlib
import re
import secrets
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPOS = HERE / "repos.txt"
LABEL = "com.claude.git-relay"
PLIST = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
LOG = Path.home() / "Library/Logs/claude-git-relay.log"
POLL_SECONDS = 20
WAIT_SECONDS = 100
KEEP_REPLY_SECONDS = 600
MAX_REQUEST_BYTES = 60_000
MAX_ATTEMPTS = 5
WORK_BRANCH = re.compile(r"agent-[A-Za-z0-9][A-Za-z0-9._-]*\Z")
BASE_BRANCH = re.compile(r"dev-[A-Za-z0-9][A-Za-z0-9._-]*\Z")
COMMIT = re.compile(r"[0-9a-f]{7,40}\Z")


class Refused(Exception):
    pass


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def attribution(text):
    spec = importlib.util.spec_from_file_location("no_attribution", HERE.parent / "hooks/no-attribution.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.find(text)


def repos():
    return [line.strip() for line in REPOS.read_text().splitlines() if line.strip() and not line.startswith("#")]


def valid(pattern, name):
    return bool(pattern.match(name)) and ".." not in name and not name.endswith((".", ".lock"))


def build_request(fields, body=""):
    return "".join(f"{key}: {value}\n" for key, value in fields.items()) + (f"\n{body.strip()}\n" if body.strip() else "")


def parse_request(text):
    head, _, body = text.replace("\r\n", "\n").partition("\n\n")
    fields = {}
    for line in head.strip().split("\n"):
        key, sep, value = line.partition(":")
        if not sep or key.strip() in fields:
            raise Refused(f"cannot read the line '{line[:80]}'")
        fields[key.strip()] = value.strip()
    return fields, body.strip()


def gh(method, path, payload=None):
    command = ["gh", "api", "-X", method, path]
    if payload is not None:
        command += ["--input", "-"]
    result = subprocess.run(
        command, input=json.dumps(payload) if payload is not None else None,
        capture_output=True, text=True, timeout=60,
    )
    if result.returncode != 0:
        match = re.search(r"HTTP (\d{3})", result.stderr)
        detail = result.stderr.strip().splitlines()[-1] if result.stderr.strip() else "gh failed"
        try:
            data = json.loads(result.stdout)
            errors = [e.get("message") for e in data.get("errors", []) if isinstance(e, dict) and e.get("message")]
            detail = "; ".join([data.get("message", detail)] + errors)
        except (ValueError, AttributeError):
            pass
        raise ApiError(int(match.group(1)) if match else 0, detail)
    return json.loads(result.stdout) if result.stdout.strip() else None


def branch_tip(repo, branch):
    try:
        return gh("GET", f"repos/{repo}/git/ref/heads/{branch}")["object"]["sha"]
    except ApiError as error:
        if error.status == 404:
            return None
        raise


def open_prs(repo, **query):
    text = "&".join(f"{key}={value}" for key, value in query.items())
    return gh("GET", f"repos/{repo}/pulls?state=open&{text}")


def do_delete(repo, fields, body):
    branch, commit = fields["branch"], fields["commit"]
    if not valid(COMMIT, commit):
        raise Refused("commit must be 7 to 40 hex characters")
    tip = branch_tip(repo, branch)
    if tip is None:
        return f"{branch} was already gone"
    if not tip.startswith(commit):
        raise Refused(f"{branch} has moved to {tip[:9]}; merge the new work, then ask again")
    owner = repo.split("/")[0]
    for pr in open_prs(repo, head=f"{owner}:{branch}") + open_prs(repo, base=branch):
        raise Refused(f"{branch} is used by open PR #{pr['number']}")
    gh("DELETE", f"repos/{repo}/git/refs/heads/{branch}")
    return f"deleted {branch}, it was at {tip}"


def do_open_pr(repo, fields, body):
    branch, base, title = fields["branch"], fields["base"], fields["title"]
    if not valid(BASE_BRANCH, base):
        raise Refused("base must be a dev-* branch")
    if not title or len(title) > 250:
        raise Refused("title must be 1 to 250 characters")
    found = attribution(title + "\n" + body)
    if found:
        raise Refused("the PR text carries " + ", ".join(found))
    for name in (branch, base):
        if branch_tip(repo, name) is None:
            raise Refused(f"{name} does not exist on GitHub")
    compare = gh("GET", f"repos/{repo}/compare/{base}...{branch}")
    if compare["ahead_by"] == 0:
        raise Refused(f"{branch} has no commits that {base} lacks")
    marked = [c["sha"][:9] for c in compare["commits"] if attribution(c["commit"]["message"])]
    if marked:
        raise Refused("Claude attribution in the message of " + ", ".join(marked[:5]) + "; reword and push first")
    existing = open_prs(repo, head=f"{repo.split('/')[0]}:{branch}")
    if existing:
        pr = existing[0]
        if pr["base"]["ref"] != base:
            raise Refused(f"PR #{pr['number']} is already open into {pr['base']['ref']}")
        gh("PATCH", f"repos/{repo}/pulls/{pr['number']}", {"title": title, "body": body})
        return f"updated #{pr['number']} {pr['html_url']}"
    pr = gh("POST", f"repos/{repo}/pulls", {"title": title, "body": body, "head": branch, "base": base})
    return f"opened #{pr['number']} {pr['html_url']}"


ACTIONS = {
    "delete": (do_delete, {"action", "branch", "commit"}),
    "open-pr": (do_open_pr, {"action", "branch", "base", "title"}),
}


def answer(repo, text):
    try:
        fields, body = parse_request(text)
        action = fields.get("action", "")
        if action not in ACTIONS:
            raise Refused(f"unknown action '{action[:40]}'; use delete or open-pr")
        run, expected = ACTIONS[action]
        if set(fields) != expected:
            raise Refused(f"{action} needs exactly these fields: " + ", ".join(sorted(expected)))
        if not valid(WORK_BRANCH, fields["branch"]):
            raise Refused("only agent-* branches are allowed")
        return "done: " + run(repo, fields, body)
    except Refused as refusal:
        return f"refused: {refusal}"
    except ApiError as error:
        if error.status in (403, 404, 409, 422):
            return f"refused: GitHub said '{error}'"
        raise


def log(message):
    print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message, flush=True)


def handle(repo, ref, sha, answered, attempts):
    branch = ref.removeprefix("refs/heads/")
    key = (repo, branch)
    if key not in answered:
        tree = {f["path"]: f for f in gh("GET", f"repos/{repo}/git/trees/{sha}")["tree"]}
        if "request.md" not in tree or not set(tree) <= {"request.md", "reply.md"}:
            answered[key] = None
            log(f"{repo} {branch}: not a relay request, ignored")
            return
        if "reply.md" in tree:
            date = gh("GET", f"repos/{repo}/git/commits/{sha}")["committer"]["date"]
            answered[key] = datetime.fromisoformat(date.replace("Z", "+00:00")).timestamp()
        else:
            if tree["request.md"].get("size", 0) > MAX_REQUEST_BYTES:
                reply = "refused: request.md is too large"
            else:
                blob = gh("GET", f"repos/{repo}/git/blobs/{tree['request.md']['sha']}")
                text = base64.b64decode(blob["content"]).decode("utf-8", "replace")
                try:
                    reply = answer(repo, text)
                except (ApiError, subprocess.TimeoutExpired) as error:
                    attempts[key] = attempts.get(key, 0) + 1
                    if attempts[key] < MAX_ATTEMPTS:
                        raise
                    reply = f"refused: gave up after {MAX_ATTEMPTS} attempts, last error '{error}'"
            log(f"{repo} {branch}: {reply}")
            gh("PUT", f"repos/{repo}/contents/reply.md", {
                "message": "relay reply", "branch": branch,
                "content": base64.b64encode((reply + "\n").encode()).decode(),
            })
            answered[key] = time.time()
    if answered[key] and time.time() - answered[key] > KEEP_REPLY_SECONDS:
        gh("DELETE", f"repos/{repo}/git/refs/heads/{branch}")
        del answered[key]


def sweep(answered, attempts):
    for repo in repos():
        try:
            refs = gh("GET", f"repos/{repo}/git/matching-refs/heads/relay/")
        except Exception as error:
            log(f"{repo}: {error}")
            continue
        for item in refs:
            try:
                handle(repo, item["ref"], item["object"]["sha"], answered, attempts)
            except Exception as error:
                log(f"{repo} {item['ref']}: {error!r}, will retry")


def stamp():
    return [p.stat().st_mtime_ns for p in (Path(__file__), HERE.parent / "hooks/no-attribution.py")]


def serve():
    answered, attempts, started = {}, {}, stamp()
    log("relay started for " + ", ".join(repos()))
    while True:
        if stamp() != started:
            log("relay code changed, restarting")
            return 0
        sweep(answered, attempts)
        time.sleep(POLL_SECONDS)


def install():
    tool = shutil.which("gh")
    if sys.platform != "darwin" or not tool:
        print("install needs macOS and gh on the PATH")
        return 1
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": ["/usr/bin/python3", str(HERE / "relay.py"), "serve"],
        "EnvironmentVariables": {"PATH": f"{Path(tool).parent}:/usr/bin:/bin"},
        "RunAtLoad": True, "KeepAlive": True,
        "StandardOutPath": str(LOG), "StandardErrorPath": str(LOG),
    }))
    domain = f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)
    code = subprocess.run(["launchctl", "bootstrap", domain, str(PLIST)]).returncode
    print(f"relay running, log: {LOG}" if code == 0 else "launchctl could not start the relay")
    return code


def uninstall():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    PLIST.unlink(missing_ok=True)
    print("relay removed")
    return 0


def git(*args, stdin=None, check=True):
    result = subprocess.run(["git", *args], input=stdin, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise Refused(f"git {args[0]} failed: {result.stderr.strip()[-300:]}")
    return result.stdout.strip() if result.returncode == 0 else ""


def read_reply(request_id):
    if not git("ls-remote", "origin", f"refs/heads/relay/{request_id}"):
        raise Refused(f"relay/{request_id} is gone: answers are kept for {KEEP_REPLY_SECONDS // 60} minutes. Check the result on GitHub")
    git("fetch", "--quiet", "--no-tags", "origin", f"refs/heads/relay/{request_id}")
    return git("show", "FETCH_HEAD:reply.md", check=False)


def report(request_id, wait):
    deadline = time.time() + wait
    while True:
        reply = read_reply(request_id)
        if reply:
            print(reply)
            return 0 if reply.startswith("done:") else 1
        if time.time() >= deadline:
            print(f"no answer yet; check again with: python3 {HERE / 'relay.py'} status {request_id}")
            return 2
        time.sleep(5)


def send(request):
    url = git("remote", "get-url", "origin").removesuffix(".git").rstrip("/")
    name = "/".join(re.split(r"[/:]", url)[-2:])
    if name.lower() not in [repo.lower() for repo in repos()]:
        raise Refused(f"{name} is not in relay/repos.txt; hand this step to the user")
    blob = git("hash-object", "-w", "--stdin", stdin=request)
    tree = git("mktree", stdin=f"100644 blob {blob}\trequest.md\n")
    commit = git("commit-tree", tree, "-m", "relay request")
    request_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
    git("push", "--quiet", "origin", f"{commit}:refs/heads/relay/{request_id}")
    print(f"sent relay/{request_id}", flush=True)
    return request_id


def request_delete(args):
    if not valid(WORK_BRANCH, args.branch):
        raise Refused("only agent-* branches are allowed")
    commit = args.commit
    if not commit:
        commit = git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{args.branch}", check=False)
        merged = commit and subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], capture_output=True).returncode == 0
        if not merged:
            raise Refused(f"origin/{args.branch} is not merged into HEAD as is; if it was squashed or rebased in, pass --commit <the commit you merged>")
    return build_request({"action": "delete", "branch": args.branch, "commit": commit})


def request_open_pr(args):
    if not valid(WORK_BRANCH, args.branch) or not valid(BASE_BRANCH, args.base):
        raise Refused("a PR goes from an agent-* branch into a dev-* branch")
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    title, _, body = text.strip().partition("\n")
    found = attribution(text)
    if found:
        raise Refused("the PR text carries " + ", ".join(found))
    return build_request({"action": "open-pr", "branch": args.branch, "base": args.base, "title": title.strip()}, body)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    delete = commands.add_parser("delete")
    delete.add_argument("branch")
    delete.add_argument("--commit")
    open_pr = commands.add_parser("open-pr")
    open_pr.add_argument("branch")
    open_pr.add_argument("base")
    open_pr.add_argument("--file", required=True)
    commands.add_parser("status").add_argument("id")
    for name in ("serve", "once", "install", "uninstall"):
        commands.add_parser(name)
    args = parser.parse_args()
    if args.command == "serve":
        return serve()
    if args.command == "once":
        return sweep({}, {})
    if args.command == "install":
        return install()
    if args.command == "uninstall":
        return uninstall()
    try:
        if args.command == "status":
            return report(args.id.removeprefix("relay/"), 0)
        request = request_delete(args) if args.command == "delete" else request_open_pr(args)
        return report(send(request), WAIT_SECONDS)
    except (Refused, OSError) as error:
        print(f"not sent or not read: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
