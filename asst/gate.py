"""Approvals. A question goes only to the process that draws the Omarchy bar, with a one-use token; only that token says Yes.

The public socket can refuse but never approve. What this does not stop: a program running as the user that fakes a mouse
click, or rewrites the pill itself. The gate is against the model, untrusted text and stray scripts, not a taken-over account.
"""
import hmac, json, os, secrets, socket, struct, subprocess, threading, time

BAR = "omarchy-bar"
TOO_FAST_S = 0.35     # a click already on its way when the card appears is not an answer
NOBODY_S = 4          # how long to wait for a pill before giving up on the question


def bar_pid():
    """The one process that draws the bar, from Hyprland. The sandbox can't read another program's path, and names can be faked."""
    mons = json.loads(subprocess.run(["hyprctl", "-j", "layers"], capture_output=True, text=True, timeout=5).stdout)
    pids = {l["pid"] for m in mons.values() for ls in m["levels"].values() for l in ls if l["namespace"] == BAR}
    if len(pids) != 1:
        raise PermissionError(f"{len(pids)} processes draw a layer called {BAR}")
    return pids.pop()


def peer(conn):
    pid, uid, _ = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    return pid, uid


def is_pill(conn):
    try:
        pid, uid = peer(conn)
        return uid == os.getuid() and pid == bar_pid()
    except Exception as e:
        print(f"gate: refused a connection ({e})", flush=True)
        return False


class Gate:
    def __init__(self, path, trusted=is_pill, timeout=30):
        self.trusted, self.timeout = trusted, timeout
        self.lock = threading.Lock(); self.conns = []
        self.question = None   # {"token", "action", "detail", "asked"} while one is open
        self.box, self.on_box = None, None   # emails on show: {"box": token, …}, and who handles their buttons
        self.answer = None; self.answered = threading.Event(); self.seen = threading.Event()
        if os.path.exists(path):
            os.unlink(path)
        self.sock = socket.socket(socket.AF_UNIX); self.sock.bind(path); os.chmod(path, 0o600); self.sock.listen(4)
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            conn, _ = self.sock.accept()
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        if not self.trusted(conn):
            conn.close(); return
        with self.lock:
            self.conns.append(conn)
            if self.question:
                self._tell(conn, self.question)
        try:
            for line in conn.makefile():
                try:
                    if "box" in (d := json.loads(line)):
                        if self.trusted(conn) and self.box and hmac.compare_digest(str(d["box"]).encode(), self.box.encode()) and self.on_box:
                            self._press(str(d.get("act")), str(d.get("id")))
                        continue
                    token, answer = str(d["token"]), d["answer"]
                except (ValueError, KeyError, TypeError):
                    continue
                if self.trusted(conn):  # asked again: a pid can be reused
                    self._settle(token, answer)
        except OSError:
            pass
        finally:
            with self.lock:
                if conn in self.conns:
                    self.conns.remove(conn)
                gone = not self.conns and self.box
            conn.close()
            if gone and self.on_box:
                self._press("closed", "")  # the bar is gone, and the box with it

    def _press(self, act, mail_id):
        """In order, because "closed" follows at once on some buttons; only reading aloud takes long and gets its own thread."""
        def go():
            try:
                self.on_box(act, mail_id)
            except Exception as e:
                print(f"email box: {act} failed ({type(e).__name__})", flush=True)
        threading.Thread(target=go, daemon=True).start() if act == "read" else go()

    def _tell(self, conn, q):
        try:
            conn.sendall((json.dumps({k: q[k] for k in ("token", "action", "detail")}) + "\n").encode()); self.seen.set()
        except OSError:
            pass

    def _settle(self, token, answer):
        with self.lock:
            q = self.question
            if not q or not hmac.compare_digest(token.encode(), q["token"].encode()) or answer not in ("yes", "no"):
                return
            age = time.monotonic() - q["asked"]
            if answer == "yes" and not TOO_FAST_S <= age <= self.timeout:
                return
            self.question, self.answer = None, answer  # used up
            self.answered.set()

    def show(self, mails, opened=-1):
        """Emails for the pill to show. Like a question, they go only to the process that draws the bar. False if there is none."""
        with self.lock:
            self.box = secrets.token_urlsafe(24); sent = 0; line = (json.dumps({"box": self.box, "mails": mails, "open": opened}) + "\n").encode()
            for c in self.conns:
                try:
                    c.sendall(line); sent += 1
                except OSError:
                    pass
            return sent > 0

    def refuse(self):
        """The public "no": anyone may stop an action."""
        with self.lock:
            if self.question:
                self.question, self.answer = None, "no"; self.answered.set()

    def ask(self, action, detail=""):
        """Blocks. Returns "yes", "no", "timeout", or "nobody" if no pill is there to ask."""
        with self.lock:
            self.answer = None; self.answered.clear(); self.seen.clear()
            self.question = {"token": secrets.token_urlsafe(24), "action": action, "detail": detail, "asked": time.monotonic()}
            for c in self.conns:
                self._tell(c, self.question)
        if not self.seen.wait(min(NOBODY_S, self.timeout)) and not self.answered.is_set():
            out = "nobody"
        else:
            out = None if self.answered.wait(self.timeout) else "timeout"
        with self.lock:
            out = self.answer or out or "timeout"; self.question = None
            for c in self.conns:
                try:
                    c.sendall(b'{"done": true}\n')
                except OSError:
                    pass
        return out
