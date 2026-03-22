#!/usr/bin/env python
# coding: utf-8

# In[1]:


# -----------------------------
# CELL 1 — IMPORTS + SETUP
# -----------------------------

# AUTO INSTALL PYGAME
import sys
import subprocess

def install(package):
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

try:
    import pygame
except ImportError:
    print("Installing pygame...")
    install("pygame")
    import pygame

# -----------------------------
# STANDARD IMPORTS
# -----------------------------
import random
import copy

# -----------------------------
# INIT PYGAME
# -----------------------------
pygame.init()
pygame.font.init()

# -----------------------------
# BOARD CONFIG (7x4)
# -----------------------------
BOARD_ROWS = 7
BOARD_COLS = 4
SQUARE_SIZE = 100

BOARD_WIDTH = BOARD_COLS * SQUARE_SIZE
BOARD_HEIGHT = BOARD_ROWS * SQUARE_SIZE

SIDE_PANEL_WIDTH = 260
WINDOW_WIDTH = BOARD_WIDTH + SIDE_PANEL_WIDTH
WINDOW_HEIGHT = BOARD_HEIGHT

# -----------------------------
# DISPLAY
# -----------------------------
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Mini Chess 4x7")

# -----------------------------
# FPS
# -----------------------------
FPS = 60
clock = pygame.time.Clock()

# -----------------------------
# COLORS
# -----------------------------
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)

SELECT_COLOR = (246, 246, 105)
LAST_MOVE_COLOR = (186, 202, 68)
CHECK_COLOR = (255, 100, 100)

LEGAL_MOVE_DOT_COLOR = (50, 50, 50)
LEGAL_CAPTURE_RING_COLOR = (200, 50, 50)

PANEL_BG = (40, 40, 40)
PANEL_BORDER = (80, 80, 80)
TEXT_COLOR = (220, 220, 220)

BUTTON_COLOR = (70, 70, 70)
BUTTON_HOVER_COLOR = (100, 100, 100)
BUTTON_TEXT_COLOR = (255, 255, 255)

BG_COLOR = (20, 20, 20)

# -----------------------------
# FONTS
# -----------------------------
FONT_SMALL = pygame.font.SysFont("arial", 18)
FONT_MEDIUM = pygame.font.SysFont("arial", 26)
FONT_LARGE = pygame.font.SysFont("arial", 32)

# -----------------------------
# GAME CONSTANTS
# -----------------------------
WHITE = "white"
BLACK = "black"

START_TIME_SECONDS = 5 * 60  # 5 minutes

# -----------------------------
# PIECE LABELS (for debug/fallback)
# -----------------------------
PIECE_LABELS = {
    "king": "K",
    "queen": "Q",
    "rook": "R",
    "bishop": "B",
    "knight": "N",
    "pawn": "P"
}

# -----------------------------
# RANDOM BACK RANK OPTIONS
# -----------------------------
RANDOM_BACK_RANK_POOL = ["rook", "bishop", "knight"]

# -----------------------------
# HELPERS
# -----------------------------
def opponent(color):
    return BLACK if color == WHITE else WHITE

def in_bounds(r, c):
    return 0 <= r < BOARD_ROWS and 0 <= c < BOARD_COLS

def make_piece(piece_type, color):
    return {"type": piece_type, "color": color}

def format_time(seconds):
    minutes = int(seconds) // 60
    secs = int(seconds) % 60
    return f"{minutes:02d}:{secs:02d}"

print("Cell 1 loaded successfully")
print("Board size:", BOARD_ROWS, "x", BOARD_COLS)


# In[2]:


# -----------------------------
# CELL 2 — BOARD INITIALIZATION (4x7)
# -----------------------------

def create_empty_board():
    return [[None for _ in range(BOARD_COLS)] for _ in range(BOARD_ROWS)]


def generate_back_rank(color):
    """
    4-column back rank:
    - Queen at col 1
    - King at col 2
    - Random pieces at col 0 and col 3
    """
    back_rank = [None] * BOARD_COLS

    # Fixed center pieces
    back_rank[1] = make_piece("queen", color)
    back_rank[2] = make_piece("king", color)

    # Random outer pieces
    for col in [0, 3]:
        piece_type = random.choice(RANDOM_BACK_RANK_POOL)
        back_rank[col] = make_piece(piece_type, color)

    return back_rank


def generate_pawn_rank(color):
    return [make_piece("pawn", color) for _ in range(BOARD_COLS)]


def initialize_board():
    board = create_empty_board()

    # Black setup
    board[0] = generate_back_rank(BLACK)
    board[1] = generate_pawn_rank(BLACK)

    # White setup
    board[5] = generate_pawn_rank(WHITE)
    board[6] = generate_back_rank(WHITE)

    return board


# -----------------------------
# DEBUG PRINT (for validation)
# -----------------------------
def print_board(board):
    for row in board:
        print([
            f"{p['color'][0].upper()}{PIECE_LABELS[p['type']]}" if p else "--"
            for p in row
        ])
    print()


# -----------------------------
# RUN TEST
# -----------------------------
board = initialize_board()
print_board(board)


# In[3]:


# -----------------------------
# CELL 3 — MOVE GENERATION
# -----------------------------

def get_pawn_moves(board, row, col, color):
    moves = []
    direction = -1 if color == WHITE else 1

    # forward move
    new_row = row + direction
    if in_bounds(new_row, col) and board[new_row][col] is None:
        moves.append((new_row, col))

    # diagonal captures
    for dc in [-1, 1]:
        new_col = col + dc
        if in_bounds(new_row, new_col):
            target = board[new_row][new_col]
            if target and target["color"] != color:
                moves.append((new_row, new_col))

    return moves


def get_knight_moves(board, row, col, color):
    moves = []
    offsets = [
        (-2, -1), (-2, 1),
        (-1, -2), (-1, 2),
        (1, -2),  (1, 2),
        (2, -1),  (2, 1)
    ]

    for dr, dc in offsets:
        r, c = row + dr, col + dc
        if in_bounds(r, c):
            if board[r][c] is None or board[r][c]["color"] != color:
                moves.append((r, c))

    return moves


def get_sliding_moves(board, row, col, color, directions):
    moves = []

    for dr, dc in directions:
        r, c = row + dr, col + dc
        while in_bounds(r, c):
            if board[r][c] is None:
                moves.append((r, c))
            else:
                if board[r][c]["color"] != color:
                    moves.append((r, c))
                break
            r += dr
            c += dc

    return moves


def get_bishop_moves(board, row, col, color):
    directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    return get_sliding_moves(board, row, col, color, directions)


def get_rook_moves(board, row, col, color):
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    return get_sliding_moves(board, row, col, color, directions)


def get_queen_moves(board, row, col, color):
    return get_bishop_moves(board, row, col, color) + get_rook_moves(board, row, col, color)


def get_king_moves(board, row, col, color):
    moves = []
    directions = [
        (-1, -1), (-1, 0), (-1, 1),
        (0, -1),           (0, 1),
        (1, -1),  (1, 0),  (1, 1)
    ]

    for dr, dc in directions:
        r, c = row + dr, col + dc
        if in_bounds(r, c):
            if board[r][c] is None or board[r][c]["color"] != color:
                moves.append((r, c))

    return moves


def get_piece_moves(board, row, col):
    piece = board[row][col]
    if piece is None:
        return []

    piece_type = piece["type"]
    color = piece["color"]

    if piece_type == "pawn":
        return get_pawn_moves(board, row, col, color)
    elif piece_type == "knight":
        return get_knight_moves(board, row, col, color)
    elif piece_type == "bishop":
        return get_bishop_moves(board, row, col, color)
    elif piece_type == "rook":
        return get_rook_moves(board, row, col, color)
    elif piece_type == "queen":
        return get_queen_moves(board, row, col, color)
    elif piece_type == "king":
        return get_king_moves(board, row, col, color)

    return []


# -----------------------------
# DEBUG TEST
# -----------------------------
def debug_moves(board):
    print("Sample moves for White pieces:\n")
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            piece = board[r][c]
            if piece and piece["color"] == WHITE:
                moves = get_piece_moves(board, r, c)
                if moves:
                    print(f"{piece['type']} at {(r, c)} -> {moves}")


debug_moves(board)


# In[4]:


# -----------------------------
# CELL 4 — CHECK / LEGAL MOVE LOGIC
# -----------------------------

def find_king(board, color):
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            piece = board[r][c]
            if piece and piece["color"] == color and piece["type"] == "king":
                return (r, c)
    return None


def make_temporary_move(board, from_row, from_col, to_row, to_col):
    new_board = copy.deepcopy(board)

    piece = new_board[from_row][from_col]
    new_board[to_row][to_col] = piece
    new_board[from_row][from_col] = None

    # auto promote pawn → queen
    if piece and piece["type"] == "pawn":
        if piece["color"] == WHITE and to_row == 0:
            new_board[to_row][to_col] = make_piece("queen", WHITE)
        elif piece["color"] == BLACK and to_row == BOARD_ROWS - 1:
            new_board[to_row][to_col] = make_piece("queen", BLACK)

    return new_board


def is_square_attacked(board, target_row, target_col, by_color):
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            piece = board[r][c]
            if piece and piece["color"] == by_color:
                moves = get_piece_moves(board, r, c)
                if (target_row, target_col) in moves:
                    return True
    return False


def is_in_check(board, color):
    king_pos = find_king(board, color)
    if king_pos is None:
        return False

    kr, kc = king_pos
    return is_square_attacked(board, kr, kc, opponent(color))


def get_legal_moves(board, row, col):
    piece = board[row][col]
    if piece is None:
        return []

    color = piece["color"]
    candidate_moves = get_piece_moves(board, row, col)
    legal_moves = []

    for to_row, to_col in candidate_moves:
        temp_board = make_temporary_move(board, row, col, to_row, to_col)
        if not is_in_check(temp_board, color):
            legal_moves.append((to_row, to_col))

    return legal_moves


def player_has_legal_moves(board, color):
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            piece = board[r][c]
            if piece and piece["color"] == color:
                if get_legal_moves(board, r, c):
                    return True
    return False


def get_game_status(board, turn):
    """
    Returns:
    - "playing"
    - "checkmate"
    - "stalemate"
    """
    in_check = is_in_check(board, turn)
    has_moves = player_has_legal_moves(board, turn)

    if has_moves:
        return "playing"
    elif in_check:
        return "checkmate"
    else:
        return "stalemate"


# -----------------------------
# DEBUG TEST
# -----------------------------
print("White in check:", is_in_check(board, WHITE))
print("Black in check:", is_in_check(board, BLACK))
print("White has legal moves:", player_has_legal_moves(board, WHITE))
print("Black has legal moves:", player_has_legal_moves(board, BLACK))
print("Game status for White turn:", get_game_status(board, WHITE))
print("Game status for Black turn:", get_game_status(board, BLACK))


# In[5]:


# -----------------------------
# CELL 5 — DRAWING + IMAGE ASSETS
# -----------------------------

import os

ASSET_PATH = r"C:\Users\prani\Downloads\chess_assets_better"

PIECE_IMAGES = {}

FILE_MAP = {
    ("white", "king"): "white_king.png",
    ("white", "queen"): "white_queen.png",
    ("white", "rook"): "white_rook.png",
    ("white", "bishop"): "white_bishop.png",
    ("white", "knight"): "white_knight.png",
    ("white", "pawn"): "white_pawn.png",

    ("black", "king"): "black_king.png",
    ("black", "queen"): "black_queen.png",
    ("black", "rook"): "black_rook.png",
    ("black", "bishop"): "black_bishop.png",
    ("black", "knight"): "black_knight.png",
    ("black", "pawn"): "black_pawn.png",
}


def load_piece_images():
    global PIECE_IMAGES
    PIECE_IMAGES = {}

    for key, filename in FILE_MAP.items():
        full_path = os.path.join(ASSET_PATH, filename)
        try:
            img = pygame.image.load(full_path).convert_alpha()
            img = pygame.transform.smoothscale(img, (SQUARE_SIZE - 12, SQUARE_SIZE - 12))
            PIECE_IMAGES[key] = img
        except Exception as e:
            print(f"Failed to load {filename}: {e}")

load_piece_images()


def draw_board(board, selected=None, legal_moves=None, last_move=None, check_pos=None):
    if legal_moves is None:
        legal_moves = []

    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            x = c * SQUARE_SIZE
            y = r * SQUARE_SIZE

            square_color = LIGHT_SQUARE if (r + c) % 2 == 0 else DARK_SQUARE
            pygame.draw.rect(screen, square_color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

            if last_move:
                (fr, fc), (tr, tc) = last_move
                if (r, c) == (fr, fc) or (r, c) == (tr, tc):
                    pygame.draw.rect(screen, LAST_MOVE_COLOR, (x, y, SQUARE_SIZE, SQUARE_SIZE), 4)

            if selected == (r, c):
                pygame.draw.rect(screen, SELECT_COLOR, (x, y, SQUARE_SIZE, SQUARE_SIZE), 4)

            if check_pos == (r, c):
                pygame.draw.rect(screen, CHECK_COLOR, (x, y, SQUARE_SIZE, SQUARE_SIZE), 4)

            if (r, c) in legal_moves:
                center = (x + SQUARE_SIZE // 2, y + SQUARE_SIZE // 2)
                if board[r][c] is None:
                    pygame.draw.circle(screen, LEGAL_MOVE_DOT_COLOR, center, 8)
                else:
                    pygame.draw.circle(screen, LEGAL_CAPTURE_RING_COLOR, center, 22, 3)


def draw_pieces(board):
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            piece = board[r][c]
            if piece:
                key = (piece["color"], piece["type"])

                if key in PIECE_IMAGES:
                    img = PIECE_IMAGES[key]
                    x = c * SQUARE_SIZE + (SQUARE_SIZE - img.get_width()) // 2
                    y = r * SQUARE_SIZE + (SQUARE_SIZE - img.get_height()) // 2
                    screen.blit(img, (x, y))
                else:
                    label = PIECE_LABELS[piece["type"]]
                    text_color = (0, 0, 0) if piece["color"] == WHITE else (255, 255, 255)
                    text = FONT_MEDIUM.render(label, True, text_color)
                    rect = text.get_rect(center=(c * SQUARE_SIZE + 50, r * SQUARE_SIZE + 50))
                    screen.blit(text, rect)


class Button:
    def __init__(self, x, y, w, h, text):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text

    def draw(self, mouse_pos):
        color = BUTTON_HOVER_COLOR if self.rect.collidepoint(mouse_pos) else BUTTON_COLOR
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, PANEL_BORDER, self.rect, 2)

        text_surface = FONT_SMALL.render(self.text, True, BUTTON_TEXT_COLOR)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)


def draw_panel(turn, white_time, black_time, game_result=None):
    panel_x = BOARD_WIDTH
    pygame.draw.rect(screen, PANEL_BG, (panel_x, 0, SIDE_PANEL_WIDTH, WINDOW_HEIGHT))

    mouse_pos = pygame.mouse.get_pos()

    black_text = FONT_LARGE.render(format_time(black_time), True, TEXT_COLOR)
    screen.blit(black_text, (panel_x + 40, 40))

    turn_text = FONT_MEDIUM.render(f"{turn.capitalize()} to move", True, TEXT_COLOR)
    screen.blit(turn_text, (panel_x + 20, 120))

    takeback_btn = Button(panel_x + 40, 180, 180, 40, "Takeback")
    resign_btn = Button(panel_x + 40, 240, 180, 40, "Resign")
    newgame_btn = Button(panel_x + 40, 300, 180, 40, "New Game")

    takeback_btn.draw(mouse_pos)
    resign_btn.draw(mouse_pos)
    newgame_btn.draw(mouse_pos)

    if game_result:
        result_text = FONT_SMALL.render(game_result, True, (255, 200, 200))
        screen.blit(result_text, (panel_x + 20, 380))

    white_text = FONT_LARGE.render(format_time(white_time), True, TEXT_COLOR)
    screen.blit(white_text, (panel_x + 40, WINDOW_HEIGHT - 80))

    return takeback_btn, resign_btn, newgame_btn


def draw_start_overlay(state):
    if state["game_started"]:
        return None

    overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT))
    overlay.set_alpha(180)
    overlay.fill((0, 0, 0))
    screen.blit(overlay, (0, 0))

    btn_w, btn_h = 200, 60
    btn_x = BOARD_WIDTH // 2 - btn_w // 2
    btn_y = BOARD_HEIGHT // 2 - btn_h // 2

    start_button = pygame.Rect(btn_x, btn_y, btn_w, btn_h)

    mouse_pos = pygame.mouse.get_pos()
    color = BUTTON_HOVER_COLOR if start_button.collidepoint(mouse_pos) else BUTTON_COLOR

    pygame.draw.rect(screen, color, start_button)
    pygame.draw.rect(screen, PANEL_BORDER, start_button, 2)

    text = FONT_MEDIUM.render("Start Game", True, BUTTON_TEXT_COLOR)
    text_rect = text.get_rect(center=start_button.center)
    screen.blit(text, text_rect)

    return start_button


print("Cell 5 loaded successfully")
print("Loaded images:", len(PIECE_IMAGES))


# In[6]:


# -----------------------------
# CELL 6 — GAME STATE HELPERS
# -----------------------------

def create_initial_game_state():
    return {
        "board": initialize_board(),
        "turn": WHITE,
        "selected": None,
        "legal_moves": [],
        "last_move": None,
        "white_time": START_TIME_SECONDS,
        "black_time": START_TIME_SECONDS,
        "game_over": False,
        "result_text": None,
        "history": [],
        "game_started": False
    }


def snapshot_state(state):
    return {
        "board": copy.deepcopy(state["board"]),
        "turn": state["turn"],
        "selected": None,
        "legal_moves": [],
        "last_move": state["last_move"],
        "white_time": state["white_time"],
        "black_time": state["black_time"],
        "game_over": state["game_over"],
        "result_text": state["result_text"],
        "game_started": state["game_started"]
    }


def restore_snapshot(state, snap):
    state["board"] = copy.deepcopy(snap["board"])
    state["turn"] = snap["turn"]
    state["selected"] = snap["selected"]
    state["legal_moves"] = snap["legal_moves"]
    state["last_move"] = snap["last_move"]
    state["white_time"] = snap["white_time"]
    state["black_time"] = snap["black_time"]
    state["game_over"] = snap["game_over"]
    state["result_text"] = snap["result_text"]
    state["game_started"] = snap["game_started"]


def apply_move(state, from_pos, to_pos):
    board = state["board"]
    fr, fc = from_pos
    tr, tc = to_pos

    piece = board[fr][fc]
    board[tr][tc] = piece
    board[fr][fc] = None

    # auto promotion to queen
    if piece["type"] == "pawn":
        if piece["color"] == WHITE and tr == 0:
            board[tr][tc] = make_piece("queen", WHITE)
        elif piece["color"] == BLACK and tr == BOARD_ROWS - 1:
            board[tr][tc] = make_piece("queen", BLACK)

    state["last_move"] = ((fr, fc), (tr, tc))
    state["selected"] = None
    state["legal_moves"] = []
    state["turn"] = opponent(state["turn"])


def takeback_move(state):
    if state["history"]:
        snap = state["history"].pop()
        restore_snapshot(state, snap)


def update_clock(state, dt_seconds):
    if state["game_over"] or not state["game_started"]:
        return

    if state["turn"] == WHITE:
        state["white_time"] -= dt_seconds
        if state["white_time"] <= 0:
            state["white_time"] = 0
            state["game_over"] = True
            state["result_text"] = "Black wins on time"
    else:
        state["black_time"] -= dt_seconds
        if state["black_time"] <= 0:
            state["black_time"] = 0
            state["game_over"] = True
            state["result_text"] = "White wins on time"


def update_game_end_status(state):
    if state["game_over"]:
        return

    status = get_game_status(state["board"], state["turn"])

    if status == "checkmate":
        winner = opponent(state["turn"]).capitalize()
        state["game_over"] = True
        state["result_text"] = f"{winner} wins by checkmate"
    elif status == "stalemate":
        state["game_over"] = True
        state["result_text"] = "Draw by stalemate"


game_state = create_initial_game_state()
print("Cell 6 loaded successfully")
print("Initial turn:", game_state["turn"])
print("White time:", format_time(game_state["white_time"]))
print("Black time:", format_time(game_state["black_time"]))


# In[ ]:


# -----------------------------
# CELL 7 — MAIN GAME LOOP (FINAL STABLE)
# -----------------------------

game_state = create_initial_game_state()
running = True

while running:
    dt = clock.tick(FPS) / 1000.0

    # update timer
    update_clock(game_state, dt)

    # check position highlight
    check_pos = None
    if is_in_check(game_state["board"], game_state["turn"]):
        check_pos = find_king(game_state["board"], game_state["turn"])

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_t:
                takeback_move(game_state)

            elif event.key == pygame.K_r:
                if not game_state["game_over"] and game_state["game_started"]:
                    winner = opponent(game_state["turn"]).capitalize()
                    game_state["game_over"] = True
                    game_state["result_text"] = f"{winner} wins by resignation"

            elif event.key == pygame.K_n:
                game_state = create_initial_game_state()

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_x, mouse_y = event.pos

            # start button
            if not game_state["game_started"]:
                btn_w, btn_h = 200, 60
                btn_x = BOARD_WIDTH // 2 - btn_w // 2
                btn_y = BOARD_HEIGHT // 2 - btn_h // 2
                start_rect = pygame.Rect(btn_x, btn_y, btn_w, btn_h)

                if start_rect.collidepoint(event.pos):
                    game_state["game_started"] = True
                continue

            # current panel buttons
            takeback_btn, resign_btn, newgame_btn = draw_panel(
                game_state["turn"],
                game_state["white_time"],
                game_state["black_time"],
                game_state["result_text"]
            )

            # takeback
            if takeback_btn.is_clicked(event.pos):
                takeback_move(game_state)
                continue

            # resign
            if resign_btn.is_clicked(event.pos):
                if not game_state["game_over"]:
                    winner = opponent(game_state["turn"]).capitalize()
                    game_state["game_over"] = True
                    game_state["result_text"] = f"{winner} wins by resignation"
                continue

            # new game
            if newgame_btn.is_clicked(event.pos):
                game_state = create_initial_game_state()
                continue

            # board click
            if mouse_x < BOARD_WIDTH and mouse_y < BOARD_HEIGHT and not game_state["game_over"]:
                row = mouse_y // SQUARE_SIZE
                col = mouse_x // SQUARE_SIZE
                clicked_piece = game_state["board"][row][col]

                # move selected piece if destination is legal
                if game_state["selected"] and (row, col) in game_state["legal_moves"]:
                    game_state["history"].append(snapshot_state(game_state))
                    apply_move(game_state, game_state["selected"], (row, col))
                    update_game_end_status(game_state)

                else:
                    # select own piece
                    if clicked_piece and clicked_piece["color"] == game_state["turn"]:
                        game_state["selected"] = (row, col)
                        game_state["legal_moves"] = get_legal_moves(
                            game_state["board"], row, col
                        )
                    else:
                        game_state["selected"] = None
                        game_state["legal_moves"] = []

    # draw everything
    screen.fill(BG_COLOR)

    draw_board(
        game_state["board"],
        selected=game_state["selected"],
        legal_moves=game_state["legal_moves"],
        last_move=game_state["last_move"],
        check_pos=check_pos
    )

    draw_pieces(game_state["board"])

    draw_panel(
        game_state["turn"],
        game_state["white_time"],
        game_state["black_time"],
        game_state["result_text"]
    )

    draw_start_overlay(game_state)

    pygame.display.flip()

pygame.quit()
print("Game closed")


# In[ ]:





# In[ ]:




