import pygame
import importlib
import random
import time
import sys

pygame.init()

# pygame 2.6.1 has a circular import bug (pygame.font <-> pygame.sysfont) on
# Python 3.14.  Import the underlying C extension directly to bypass it.
_ft = importlib.import_module("pygame._freetype")
_ft.init()

# --- Constants ---
WIDTH, HEIGHT = 960, 640
ROUNDS = 5

# Neon / synthwave palette
BG       = (  6,   4,  20)   # near-black deep purple
GRID_CLR = ( 18,  14,  45)   # subtle grid lines
WHITE    = (255, 255, 255)
LGRAY    = (175, 185, 215)
GRAY     = ( 85,  95, 135)
YELLOW   = (220, 255,   0)   # electric lime-yellow
ORANGE   = (255, 130,   0)   # neon orange
GREEN    = (  0, 255, 130)   # neon green
RED      = (255,  40,  85)   # neon red
P1_CLR   = (  0, 220, 255)   # electric cyan
P2_CLR   = (255,  30, 175)   # hot magenta
PANEL1   = (  0,  28,  42)   # dark cyan tint
PANEL2   = ( 42,   0,  34)   # dark magenta tint

SENTENCES = [
    "cats sleep on warm keyboards",
    "the quick fox jumps high",
    "dogs love chasing their tails",
    "pizza tastes best when fresh",
    "run fast and never stop",
    "birds soar high above clouds",
    "code runs clean at midnight",
    "stars burn bright in space",
    "time flies when having fun",
    "books unlock new secret worlds",
    "sleep tight and dream big",
    "music flows deep in soul",
    "laugh loud and live well",
    "dreams come true with work",
    "fire burns hot through night",
    "water flows swift down hills",
    "wind howls past the door",
    "sun sets over still lake",
    "keys click fast on desk",
    "words flow out like rivers",
    "frogs leap off wet rocks",
    "bears hunt fish in streams",
    "jazz plays soft through night",
    "wolves run free under stars",
]

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("TYPE BATTLE — 2-Player Showdown")
clock = pygame.time.Clock()


def _find_font(bold: bool) -> str:
    import os
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
            "/System/Library/Fonts/Courier.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Courier New.ttf",
            "/System/Library/Fonts/Courier.ttc",
            "/System/Library/Fonts/SFNSMono.ttf",
            "/System/Library/Fonts/Supplemental/Andale Mono.ttf",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            return p
    return candidates[-1]


_FONT_BOLD   = _find_font(bold=True)
_FONT_NORMAL = _find_font(bold=False)


class FTFont:
    """Thin wrapper around pygame._freetype.Font with a pygame.font-compatible API."""

    def __init__(self, size: int, bold: bool = False):
        self._f = _ft.Font(_FONT_BOLD if bold else _FONT_NORMAL, size)
        self._f.antialiased = True

    def render(self, text: str, _antialias, color):
        surf, _ = self._f.render(text, color)
        return surf

    def size(self, text: str):
        r = self._f.get_rect(text)
        return (r.width, r.height)

    def get_height(self) -> int:
        return self._f.get_sized_height()


F_BIG  = FTFont(54, bold=True)
F_MED  = FTFont(34, bold=True)
F_SM   = FTFont(24)
F_XS   = FTFont(18)
CHAR_W = F_MED.size("A")[0]


# --- Drawing helpers ---

def blit_center(surf, x, y):
    r = surf.get_rect(center=(x, y))
    screen.blit(surf, r)

def text(msg, font, color):
    return font.render(msg, True, color)

def draw_bg():
    screen.fill(BG)
    for gx in range(0, WIDTH + 1, 72):
        pygame.draw.line(screen, GRID_CLR, (gx, 0), (gx, HEIGHT))
    for gy in range(0, HEIGHT + 1, 56):
        pygame.draw.line(screen, GRID_CLR, (0, gy), (WIDTH, gy))

def blink(period=0.55):
    return int(time.time() / period) % 2 == 0

def player_color(n):
    return P1_CLR if n == 1 else P2_CLR

def dim(color, factor):
    """Return a darker version of color (factor 0.0–1.0)."""
    return tuple(int(c * factor) for c in color)

def draw_glowing_panel(rect, fill, clr, border_w=2, spread=5):
    """Filled panel with a multi-layer neon border glow."""
    pygame.draw.rect(screen, fill, rect, border_radius=14)
    for i in range(spread, 0, -1):
        glow_clr = dim(clr, i / spread * 0.55)
        r = pygame.Rect(rect.x - i, rect.y - i,
                        rect.width + i * 2, rect.height + i * 2)
        pygame.draw.rect(screen, glow_clr, r, 1, border_radius=14 + i)
    pygame.draw.rect(screen, clr, rect, border_w, border_radius=14)

def blit_glow(surf, cx, cy, glow_clr, spread=3):
    """Blit surf centered at (cx, cy) with a soft neon glow halo."""
    for dx in range(-spread, spread + 1, spread):
        for dy in range(-spread, spread + 1, spread):
            if dx == 0 and dy == 0:
                continue
            g = surf.copy()
            g.fill(glow_clr, special_flags=pygame.BLEND_RGB_MULT)
            screen.blit(g, g.get_rect(center=(cx + dx, cy + dy)),
                        special_flags=pygame.BLEND_RGB_ADD)
    screen.blit(surf, surf.get_rect(center=(cx, cy)))


# --- Sentence renderer (char-by-char coloring) ---

def draw_sentence(sentence, typed, cx, cy, cur_clr):
    total_w = len(sentence) * CHAR_W
    x = cx - total_w // 2
    h = F_MED.get_height()
    for i, ch in enumerate(sentence):
        if i < len(typed):
            color = GREEN if typed[i] == ch else RED
        else:
            color = LGRAY
        if i == len(typed):
            pygame.draw.rect(screen, dim(cur_clr, 0.35),
                             (x + i * CHAR_W - 2, cy - 3, CHAR_W + 3, h + 6),
                             border_radius=3)
        surf = F_MED.render(ch, True, color)
        screen.blit(surf, (x + i * CHAR_W, cy))


# --- Screens ---

def title_screen():
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN: return
                if e.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()

        draw_bg()

        # Animated title: alternate between cyan and magenta
        tc = P1_CLR if blink(0.5) else P2_CLR
        ts = text("TYPE BATTLE", F_BIG, tc)
        blit_glow(ts, WIDTH // 2, 108, dim(tc, 0.4), spread=4)

        blit_center(text("2-Player Typing Showdown", F_SM, YELLOW), WIDTH // 2, 178)

        lines = [
            (f"• {ROUNDS} rounds  —  same sentence, both players type it", LGRAY),
            ("• Fastest + most accurate wins the round",                    LGRAY),
            ("• Errors add a time penalty",                                 LGRAY),
            ("• Most round wins takes the crown!",                          LGRAY),
        ]
        for i, (msg, col) in enumerate(lines):
            blit_center(text(msg, F_XS, col), WIDTH // 2, 272 + i * 34)

        c = YELLOW if blink() else ORANGE
        blit_center(text("Press  ENTER  to  Start", F_MED, c), WIDTH // 2, 520)
        blit_center(text("ESC to quit", F_XS, GRAY),           WIDTH // 2, 567)

        pygame.display.flip()
        clock.tick(30)


def transition_screen(player_n, sentence):
    """'Get ready' screen — player must press Enter twice to prevent accidental starts."""
    pc = player_color(player_n)
    first_press = False

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                if e.key == pygame.K_RETURN:
                    if first_press:
                        return
                    first_press = True

        draw_bg()

        blit_center(text("Get ready,",          F_SM,  WHITE),  WIDTH // 2, 148)
        ts = text(f"Player {player_n}!", F_BIG, pc)
        blit_glow(ts, WIDTH // 2, 220, dim(pc, 0.4), spread=5)
        blit_center(text("Your sentence:",       F_SM,  LGRAY),  WIDTH // 2, 308)
        blit_center(text(f'"{sentence}"',         F_MED, YELLOW), WIDTH // 2, 360)

        if first_press:
            c = YELLOW if blink(0.3) else ORANGE
            blit_center(text("Press ENTER again to begin!", F_MED, c), WIDTH // 2, 465)
        else:
            c = pc if blink(0.6) else WHITE
            blit_center(text("Press ENTER when ready…",    F_SM,  c), WIDTH // 2, 465)

        pygame.display.flip()
        clock.tick(30)


def typing_screen(player_n, sentence):
    """Live typing screen. Returns (typed_str, elapsed_seconds)."""
    transition_screen(player_n, sentence)

    typed      = ""
    start_time = time.time()
    pc         = player_color(player_n)
    bar_w      = 600
    bar_x      = WIDTH // 2 - bar_w // 2

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                elif e.key == pygame.K_BACKSPACE:
                    typed = typed[:-1]
                elif e.key == pygame.K_RETURN:
                    return typed, time.time() - start_time
                else:
                    ch = e.unicode
                    if ch and ch.isprintable() and len(typed) < len(sentence):
                        typed += ch
                        if typed == sentence:
                            elapsed = time.time() - start_time
                            draw_typing_frame(player_n, sentence, typed,
                                              start_time, pc, bar_x, bar_w)
                            pygame.display.flip()
                            pygame.time.wait(350)
                            return typed, elapsed

        draw_typing_frame(player_n, sentence, typed, start_time, pc, bar_x, bar_w)
        pygame.display.flip()
        clock.tick(60)


def draw_typing_frame(player_n, sentence, typed, start_time, pc, bar_x, bar_w):
    draw_bg()
    elapsed = time.time() - start_time

    # Header
    ts = text(f"Player {player_n}", F_MED, pc)
    blit_glow(ts, WIDTH // 2, 58, dim(pc, 0.5), spread=3)

    # Sentence
    draw_sentence(sentence, typed, WIDTH // 2, 148, pc)

    # Input box
    box_rect = pygame.Rect(110, 248, 740, 74)
    draw_glowing_panel(box_rect, (18, 22, 55), pc, border_w=2, spread=4)

    cursor  = "|" if blink(0.5) else " "
    ts = F_MED.render(typed + cursor, True, WHITE)
    screen.blit(ts, ts.get_rect(center=box_rect.center))

    blit_center(text("Backspace to correct  ·  Enter to submit early",
                     F_XS, GRAY), WIDTH // 2, 344)

    # Timer — color shifts from green → orange → red
    if elapsed < 5:
        tcol = GREEN
    elif elapsed < 10:
        tcol = YELLOW
    else:
        tcol = RED
    blit_center(text(f"{elapsed:.1f}s", F_SM, tcol), WIDTH // 2, 392)

    # Progress bar (gradient: filled portion uses player color)
    progress = len(typed) / max(len(sentence), 1)
    pygame.draw.rect(screen, (22, 18, 55), (bar_x, 436, bar_w, 20), border_radius=10)
    if progress > 0:
        fill_w = int(bar_w * progress)
        pygame.draw.rect(screen, pc, (bar_x, 436, fill_w, 20), border_radius=10)
        # bright leading edge
        pygame.draw.rect(screen, WHITE,
                         (bar_x + fill_w - 4, 436, 4, 20), border_radius=10)
    blit_center(text("progress", F_XS, GRAY), WIDTH // 2, 470)


# --- Stats helpers ---

def accuracy(sentence, typed):
    if not typed:
        return 0.0
    correct = sum(a == b for a, b in zip(sentence, typed))
    return correct / len(sentence) * 100

def wpm(sentence, elapsed):
    return (len(sentence.split()) / elapsed * 60) if elapsed > 0 else 0

def score(elapsed, acc):
    """Lower is better: penalise errors."""
    return elapsed + max(0, 100 - acc) * 0.25


# --- Round results ---

def round_result_screen(rnd, sentence, p1t, p2t, p1a, p2a, wins):
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN: return
                if e.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()

        draw_bg()

        ts = text(f"Round {rnd} Results", F_BIG, YELLOW)
        blit_glow(ts, WIDTH // 2, 56, dim(YELLOW, 0.35), spread=4)
        blit_center(text(f'"{sentence}"', F_SM, LGRAY), WIDTH // 2, 116)

        for i, (pt, pa, px, pc, panel) in enumerate([
            (p1t, p1a,  70, P1_CLR, PANEL1),
            (p2t, p2a, 510, P2_CLR, PANEL2),
        ]):
            cx = px + 180
            r  = pygame.Rect(px, 140, 360, 158)
            draw_glowing_panel(r, panel, pc, border_w=2, spread=5)
            blit_center(text(f"Player {i+1}",            F_MED, pc),    cx, 172)
            blit_center(text(f"{pt:.2f} s",              F_MED, WHITE), cx, 214)
            blit_center(text(f"Accuracy  {pa:.0f}%",     F_SM,  LGRAY), cx, 256)
            blit_center(text(f"WPM  {wpm(sentence,pt):.0f}", F_SM, LGRAY), cx, 283)

        s1, s2 = score(p1t, p1a), score(p2t, p2a)
        if s1 < s2:
            wmsg, wc = "Player 1 wins the round!", P1_CLR
        elif s2 < s1:
            wmsg, wc = "Player 2 wins the round!", P2_CLR
        else:
            wmsg, wc = "Round tied — no points!", YELLOW
        ws = text(wmsg, F_MED, wc)
        blit_glow(ws, WIDTH // 2, 344, dim(wc, 0.4), spread=3)

        blit_center(text("Wins:", F_SM, LGRAY), WIDTH // 2, 400)
        w_str = f"Player 1   {wins[0]}  —  {wins[1]}   Player 2"
        blit_center(text(w_str, F_MED, WHITE), WIDTH // 2, 436)

        c = LGRAY if blink(0.6) else GRAY
        blit_center(text("Press ENTER to continue", F_SM, c), WIDTH // 2, 520)

        pygame.display.flip()
        clock.tick(30)


def final_screen(wins):
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN: return True
                if e.key == pygame.K_ESCAPE: return False

        draw_bg()

        tc = YELLOW if blink(0.45) else ORANGE
        ts = text("GAME  OVER", F_BIG, tc)
        blit_glow(ts, WIDTH // 2, 70, dim(tc, 0.4), spread=5)

        for i, (px, pc, panel) in enumerate([
            ( 70, P1_CLR, PANEL1),
            (510, P2_CLR, PANEL2),
        ]):
            cx = px + 180
            r  = pygame.Rect(px, 130, 360, 122)
            draw_glowing_panel(r, panel, pc, border_w=2, spread=6)
            blit_center(text(f"Player {i+1}", F_MED, pc), cx, 164)
            ws = text(f"{wins[i]} win{'s' if wins[i] != 1 else ''}", F_BIG, WHITE)
            blit_glow(ws, cx, 212, dim(pc, 0.5), spread=3)

        if wins[0] > wins[1]:
            champ, cc = "Player 1  is  Champion!", P1_CLR
        elif wins[1] > wins[0]:
            champ, cc = "Player 2  is  Champion!", P2_CLR
        else:
            champ, cc = "It's a Tie!  Both legends!", YELLOW
        cs = text(champ, F_MED, cc)
        blit_glow(cs, WIDTH // 2, 308, dim(cc, 0.4), spread=4)

        sc = YELLOW if blink(0.6) else ORANGE
        blit_center(text("*  *  *  *  *", F_BIG, sc), WIDTH // 2, 372)

        blit_center(text("ENTER to play again", F_SM, LGRAY if blink(0.6) else GRAY),
                    WIDTH // 2, 462)
        blit_center(text("ESC to quit", F_XS, GRAY), WIDTH // 2, 507)

        pygame.display.flip()
        clock.tick(30)


# --- Main game loop ---

def play():
    wins = [0, 0]
    used: list[str] = []

    for rnd in range(1, ROUNDS + 1):
        avail = [s for s in SENTENCES if s not in used]
        if not avail:
            avail = SENTENCES[:]
            used  = []
        sentence = random.choice(avail)
        used.append(sentence)

        p1_typed, p1t = typing_screen(1, sentence)
        p2_typed, p2t = typing_screen(2, sentence)

        p1a = accuracy(sentence, p1_typed)
        p2a = accuracy(sentence, p2_typed)

        s1, s2 = score(p1t, p1a), score(p2t, p2a)
        if s1 < s2:
            wins[0] += 1
        elif s2 < s1:
            wins[1] += 1

        round_result_screen(rnd, sentence, p1t, p2t, p1a, p2a, wins)

    return wins


def main():
    while True:
        title_screen()
        wins = play()
        if not final_screen(wins):
            break
    pygame.quit()


if __name__ == "__main__":
    main()
