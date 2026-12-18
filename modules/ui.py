import sys, time, shutil, threading, itertools, contextlib
TTY = sys.stdout.isatty()
C = {"reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m", "cyan": "\033[38;5;81m", "teal": "\033[38;5;44m", "white": "\033[38;5;255m", "grey": "\033[38;5;245m", "dark": "\033[38;5;240m", "green": "\033[38;5;84m", "yellow": "\033[38;5;221m", "red": "\033[38;5;203m"}
def col(t, c="white"):
    return f"{C.get(c, '')}{t}{C['reset']}" if TTY else str(t)
def width():
    return max(64, min(shutil.get_terminal_size().columns, 104))
BANNER = [
"    █████╗ ██████╗  ██████╗ ██╗   ██╗███████╗██╗   ██╗███████╗██╗██╗     ",
"   ██╔══██╗██╔══██╗██╔════╝ ██║   ██║██╔════╝██║   ██║██╔════╝██║██║     ",
"   ███████║██████╔╝██║  ███╗██║   ██║███████╗██║   ██║█████╗  ██║██║     ",
"   ██╔══██║██╔══██╗██║   ██║██║   ██║╚════██║╚██╗ ██╔╝██╔══╝  ██║██║     ",
"   ██║  ██║██║  ██║╚██████╔╝╚██████╔╝███████║ ╚████╔╝ ███████╗██║███████╗",
"   ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝  ╚═════╝ ╚══════╝  ╚═══╝  ╚══════╝╚═╝╚══════╝"]
def banner(animate=True):
    shades = ["teal", "cyan", "cyan", "white", "white", "grey"]
    print()
    for line, shade in zip(BANNER, shades):
        print(col(line, shade))
        if animate and TTY:
            time.sleep(0.035)
    print(col("   ARGUSVEIL", "bold") + col("  ·  See everything public. Reveal nothing private.", "grey"))
    print(col("   by Mr Mohsin Raza · BS Cyber Security @ UCP, Lahore", "dark"))
    print(col("   " + "─" * (width() - 3), "dark"))
    print(col("   Public-data OSINT for authorized research. Same username ≠ same person.", "grey"))
def section(t):
    print()
    print(col("  " + t, "cyan"))
    print(col("  " + "─" * min(width() - 2, max(24, len(t) + 2)), "dark"))
def panel(title, rows):
    rows = [(str(k), str(v)) for k, v in rows if v not in (None, "", [], {})]
    if not rows:
        return
    w = width() - 2
    print(col("  ╭─ ", "dark") + col(title, "cyan") + col(" " + "─" * max(0, w - len(title) - 4) + "╮", "dark"))
    key_w = min(26, max(len(k) for k, v in rows) + 1)
    for k, v in rows:
        text = f"{k:<{key_w}} {v}"
        while len(text) > w - 4:
            cut = text.rfind(" ", key_w + 8, w - 4)
            if cut <= key_w:
                cut = w - 4
            print(col("  │ ", "dark") + text[:cut] + " " * max(0, w - 4 - cut) + col(" │", "dark"))
            text = " " * (key_w + 1) + text[cut:].lstrip()
        print(col("  │ ", "dark") + col(text[:key_w], "grey") + text[key_w:] + " " * max(0, w - 4 - len(text)) + col(" │", "dark"))
    print(col("  ╰" + "─" * (w - 1) + "╯", "dark"))
def table(headers, rows):
    if not rows:
        return
    rows = [[str(x) for x in r] for r in rows]
    widths = [max(len(headers[i]), max(len(r[i]) for r in rows)) for i in range(len(headers))]
    total = sum(widths) + 3 * len(headers)
    limit = width() - 2
    while total > limit and max(widths) > 12:
        widths[widths.index(max(widths))] -= 1
        total -= 1
    def line(cells, color="white"):
        out = "  "
        for cell, w in zip(cells, widths):
            text = cell if len(cell) <= w else cell[:w - 1] + "…"
            out += col(f"{text:<{w}}", color) + "   "
        print(out.rstrip())
    line(headers, "cyan")
    print(col("  " + "─" * min(limit, total), "dark"))
    for r in rows:
        line(r)
def kv(k, v):
    if v not in (None, "", [], {}):
        print(f"  {col(str(k), 'grey'):<34} {v}")
def ok(t):
    print("  " + col("✓", "green") + " " + str(t))
def warn(t):
    print("  " + col("!", "yellow") + " " + str(t))
def bad(t):
    print("  " + col("✗", "red") + " " + str(t))
def info(t):
    print("  " + col("·", "cyan") + " " + str(t))
def typing(t, delay=0.008):
    if not TTY:
        print(t)
        return
    for ch in t:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    print()
@contextlib.contextmanager
def spinner(label="Working"):
    if not TTY:
        yield
        return
    stop = threading.Event()
    def spin():
        for frame in itertools.cycle("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"):
            if stop.is_set():
                break
            sys.stdout.write(f"\r  {col(frame, 'cyan')} {col(label, 'grey')}   ")
            sys.stdout.flush()
            time.sleep(0.08)
        sys.stdout.write("\r" + " " * (len(label) + 10) + "\r")
        sys.stdout.flush()
    thread = threading.Thread(target=spin, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=1)
class Progress:
    def __init__(self, total, label="Scanning"):
        self.total = max(total, 1)
        self.done = 0
        self.label = label
        self.t0 = time.time()
    def tick(self, name=""):
        self.done += 1
        if not TTY:
            if self.done % 100 == 0 or self.done == self.total:
                print(f"  {self.label} {self.done}/{self.total}")
            return
        pct = self.done * 100 // self.total
        filled = pct * 28 // 100
        bar = col("━" * filled, "cyan") + col("━" * (28 - filled), "dark")
        sys.stdout.write(f"\r  {bar} {pct:3d}%  {self.done}/{self.total}  {col(str(name)[:30], 'grey'):<30}")
        sys.stdout.flush()
        if self.done == self.total:
            print(f"\n  {col('Done in %.1fs' % (time.time() - self.t0), 'grey')}")
