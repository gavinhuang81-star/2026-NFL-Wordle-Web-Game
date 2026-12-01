
from dataclasses import dataclass
from drafter import *
import csv
import random
import builtins


# -------------------------
# Website Release Settings
# -------------------------

set_website_title("NFL Wordle")
set_site_information(
    author="Gavin Huang",
    description="A fun NFL guessing game that tests your knowledge of NFL players.",
    sources="NFL Wiki",
    planning=[
        "https://docs.google.com/document/d/1WLKggvBcYxs9t1NtnHWWkuGYT-8f8L77ovIJg9lSEzg/edit?tab=t.0#heading=h.1xxqmmg350hh",
        "https://docs.google.com/document/d/1UceyvjJcuawI-39dIBKixagTJEXM2ApqOAafSKuADRM/edit?usp=sharing"],
    links=["https://github.com/gavinhuang81-star/2026-NFL-Wordle-Web-Game.git"])
hide_debug_information()
set_website_framed(False)


# -------------------------
# Dataclasses
# -------------------------

@dataclass
class Guess:
    player_name: str
    results: list[str]


@dataclass
class State:
    gamemode: int
    answer_id: str
    guesses: list[Guess]
    game_over: bool
    message: str
    hard_mode: bool
    players: list["Player"]
    developer_mode: bool
    search_results: list[str]
    hint_used: bool
    hint_message: str
    player_id_index: dict[str, int]
    player_label_index: dict[str, int]
    search_names: list[list[str]]
    search_index: dict[str, list[int]]
    search_full_index: dict[str, list[int]]


@dataclass
class Teamlist:
    current_team: str
    past_team: list[str]


@dataclass
class Player_numbers:
    current_number: int | None
    past_number: list[int]


@dataclass
class Draft:
    year: int
    draft_round: int | None
    pick_number: int | None
    is_drafted: bool
    team: str


@dataclass
class Player:
    player_id: str
    name: str
    teams: Teamlist
    position: str
    jersey_numbers: Player_numbers
    college: str
    draft: Draft | None
    experience: int | None


# -------------------------
# Data Loading
# -------------------------

def optional_int(value: str) -> int | None:
    value = (value or "").strip()

    if value.lower() in ("", "nan", "none", "null"):
        return None

    try:
        return int(float(value))
    except ValueError:
        return None


def load_players() -> list[Player]:
    loaded_players = []

    with builtins.open(
        "2026 active player(NFL) - Sheet1.csv",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            draft_year = optional_int(row["draft_year"])

            if draft_year is None:
                draft = None
            else:
                draft = Draft(
                    year=draft_year,
                    draft_round=optional_int(row["draft_round"]),
                    pick_number=optional_int(row["draft_pick"]),
                    is_drafted=True,
                    team=row["draft_team"] or ""
                )

            player = Player(
                player_id=row["gsis_id"],
                name=row["display_name"],
                teams=Teamlist(
                    current_team=row["latest_team"] or "",
                    past_team=[]
                ),
                position=row["position"] or "",
                jersey_numbers=Player_numbers(
                    current_number=optional_int(row["jersey_number"]),
                    past_number=[]
                ),
                college=row["college_name"] or "",
                draft=draft,
                experience=optional_int(row["years_of_experience"])
            )

            if player.player_id and player.name:
                loaded_players.append(player)

    return loaded_players


# -------------------------
# Helper Functions
# -------------------------

def player_label(player: Player) -> str:
    return player.name + " (" + player.position + ")"


def get_draft_year(player: Player) -> int | None:
    if player.draft is None:
        return None

    return player.draft.year


def get_draft_number(player: Player) -> int | None:
    if player.draft is None:
        return None

    return player.draft.pick_number


def max_guesses_for(state: State) -> int:
    return 4 if state.hard_mode else 6


# -------------------------
# Search Players
# -------------------------

def search_players(
    players: list[Player],
    search_names: list[list[str]],
    search_index: dict[str, list[int]],
    search_full_index: dict[str, list[int]],
    search: str,
    position_filter: str
) -> list[str]:
    parts = search.lower().strip().split()
    if not parts:
        indexes = range(len(players))
    elif len(parts) == 1:
        indexes = search_index.get(parts[0], [])
    else:
        indexes = search_full_index.get(parts[0] + " " + parts[-1])
        if indexes is None:
            first = search_index.get(parts[0], [])
            last = set(search_index.get(parts[-1] + "|LAST", []))
            indexes = (i for i in first if i in last)

    results = []
    all_positions = position_filter == "All Positions"
    position_filter = position_filter.upper()

    for index in indexes:
        player = players[index]
        if not all_positions and player.position.upper() != position_filter:
            continue
        name = search_names[index]
        if not name:
            continue
        if len(parts) == 1 or (name[0].startswith(parts[0]) and name[-1].startswith(parts[-1])):
            results.append(player_label(player))
            if len(results) == 10:
                break
    return results


# -------------------------
# Find Players
# -------------------------

def random_player(players: list[Player]) -> Player:
    return random.choice(players)


def find_player_by_id(players: list[Player], player_id: str, player_id_index: dict[str, int]) -> Player | None:

    index = player_id_index.get(player_id)
    if index is None:
        return None
    return players[index]


def find_player(players: list[Player], label: str, player_label_index: dict[str, int]) -> Player | None:

    index = player_label_index.get(label.lower())
    if index is None:
        return None
    return players[index]


# -------------------------
# Comparison Functions
# -------------------------

def compare_values(answer, guess, category, display_value):
    value = str(display_value)
    if answer is None or guess is None:
        return category + "|N/A|" + value
    if answer == guess:
        return category + "|✓|" + value
    return category + ("|↑|" if answer > guess else "|↓|") + value


def compare_exact(answer, guess, category, display_value):
    return category + ("|✓|" if answer == guess else "|✗|") + str(display_value)


def position_group(position: str) -> str:
    p = position.upper().strip()
    if p in {"QB", "RB", "FB", "WR", "TE", "C", "G", "T", "OL", "OT", "OG", "LT", "LG", "RG", "RT"}:
        return "Offense"
    if p in {"DL", "DE", "DT", "NT", "EDGE", "LB", "ILB", "OLB", "CB", "DB", "S", "FS", "SS"}:
        return "Defense"
    if p in {"K", "P", "LS"}:
        return "Special Teams"
    return "Unknown"


def compare_position(answer: str, guess: str) -> str:
    a = position_group(answer)
    g = position_group(guess)
    if a == "Unknown" or g == "Unknown" or a == "Special Teams" or g == "Special Teams":
        status = "GRAY"
    else:
        status = "GREEN" if a == g else "YELLOW"
    return "Position|" + status + "|" + guess


# -------------------------
# Game Functions
# -------------------------

def new_game(state: State) -> State:

    if not state.players:
        state.message = "No player data was loaded."
        return state

    answer = random_player(state.players)

    state.answer_id = answer.player_id
    state.guesses = []
    state.game_over = False
    state.message = ""
    state.search_results = []
    state.hint_used = False
    state.hint_message = ""

    return state


def check_guess(answer: Player, guess: Player, hard_mode: bool) -> list[str]:
    results = []
    if hard_mode:
        ay = get_draft_year(answer)
        gy = get_draft_year(guess)
        results.append(compare_values(ay, gy, "Draft Year", gy))
        an = get_draft_number(answer)
        gn = get_draft_number(guess)
        results.append(compare_values(an, gn, "Draft Number", gn))
        results.append(compare_position(answer.position, guess.position))
    else:
        results.append(compare_position(answer.position, guess.position))
        results.append(compare_values(answer.jersey_numbers.current_number, guess.jersey_numbers.current_number, "Number", guess.jersey_numbers.current_number))
        ay = get_draft_year(answer)
        gy = get_draft_year(guess)
        results.append(compare_values(ay, gy, "Draft Year", gy))
        results.append(compare_exact(answer.teams.current_team, guess.teams.current_team, "Team", guess.teams.current_team))
        results.append(compare_values(answer.experience, guess.experience, "Experience", guess.experience))
        results.append(compare_exact(answer.college, guess.college, "College", guess.college))
        results.append(compare_exact(answer.player_id, guess.player_id, "Name", guess.name))
    return results


# -------------------------
# Display Functions
# -------------------------

def make_result_box(result: str):
    category, status, value = result.split("|", 2)
    if status == "GREEN" or status == "✓":
        background, mark = "lightgreen", "✓"
    elif status == "YELLOW":
        background, mark = "yellow", "?"
    elif status == "GRAY":
        background, mark = "lightgray", "?"
    elif status == "RED" or status == "✗":
        background, mark = "lightcoral", "✗"
    else:
        background, mark = "white", status
    return Div(
        change_text_size(Header(category, 3), "12px"),
        change_text_size(value, "14px"),
        change_text_size(mark, "12px"),
        style_border="2px solid gray", style_border_radius="8px",
        style_padding="10px", style_margin="4px",
        style_background_color=background)


def display_guess(guess_info: Guess):
    return Div(
        *(make_result_box(result) for result in guess_info.results),
        style_display="flex", style_flex_direction="row",
        style_flex_wrap="nowrap", style_justify_content="center",
        style_gap="5px")


# -------------------------
# Home Page
# -------------------------

@route
def index(state: State) -> Page:

    return Page(state, [
        Div(
            Header("NFL Wordle"),
            "Guess the mystery NFL player!",
            style_text_align="center"
        ),

        Div(
            Button("Normal Mode", "/normal_mode"),
            Button("Hard Mode", "/hard_mode_route"),
            Button("Instructions", "/instructions"),
            style_text_align="center"
        )
    ])


# -------------------------
# Game Page
# -------------------------

@route
def gamemode1(state: State) -> Page:

    if not state.players:
        return Page(state, [
            "No player data was loaded. Check your CSV file.",
            Button("Home", "/")
        ])

    if state.answer_id == "":
        state = new_game(state)

    content = [
        Div(
            Header("NFL Wordle"),
            "Difficulty: " + (
                "Hard Mode" if state.hard_mode else "Normal Mode"
            ),
            "Guesses remaining: " + str(
                max(0, max_guesses_for(state) - len(state.guesses))
            ),
            style_text_align="center"
        )
    ]

    if not state.game_over:
        content.extend([
            Header("Search for a Player"),
            TextBox("player_search", ""),
            "Filter by position:",
            SelectBox("position_filter", [
                "All Positions", "QB", "RB", "FB", "WR",
                "TE", "OL", "C", "G", "T", "OT", "DL", "DE",
                "DT", "LB", "CB", "DB", "S", "FS",
                "SS", "K", "P", "LS"]),
            Button("Search", "/search")])

        if state.search_results:
            content.append(Header("Matching Players"))
            content.append(SelectBox("player_guess", state.search_results))
            content.append(Button("Submit Guess", "/guess"))

        content.append(
            Button("Get Hint", "/hint", disabled=state.hint_used)
        )

    if state.hint_message:
        content.append(Div(
            state.hint_message,
            style_text_align="center"
        ))

    if state.developer_mode:
        answer = find_player_by_id(
            state.players, state.answer_id, state.player_id_index)
        if answer is not None:
            content.append("Developer Answer: " + player_label(answer))

    content.append(Header("Guesses"))

    for guess_info in state.guesses:
        content.append(guess_info.player_name)
        content.append(display_guess(guess_info))

    if state.message:
        content.append(state.message)

    if state.game_over:
        content.append(Button("New Game", "/new_game_route"))

    content.append(Button("Home", "/"))
    return Page(state, content)


# -------------------------
# Search Route
# -------------------------

@route
def search(state: State, player_search: str, position_filter: str) -> Page:

    state.search_results = search_players(
        state.players,
        state.search_names,
        state.search_index,
        state.search_full_index,
        player_search,
        position_filter)

    if not state.search_results:
        state.message = "No players found. Try another name or position."
    else:
        state.message = ""

    return gamemode1(state)


# -------------------------
# Guess Route
# -------------------------

@route
def guess(state: State, player_guess: str) -> Page:

    if state.game_over:
        return gamemode1(state)

    answer = find_player_by_id(
        state.players, state.answer_id, state.player_id_index)
    guessed_player = find_player(
        state.players, player_guess, state.player_label_index)

    if answer is None or guessed_player is None:
        state.message = "Could not find that player. Search again."
        return gamemode1(state)

    results = check_guess(answer, guessed_player, state.hard_mode)

    state.guesses.append(Guess(
        player_name=player_label(guessed_player),
        results=results))
    state.search_results = []

    if guessed_player.player_id == answer.player_id:
        state.message = "Correct! You guessed the player!"
        state.game_over = True
    elif len(state.guesses) >= max_guesses_for(state):
        state.message = (
            "Game over! The correct answer was " + answer.name
        )
        state.game_over = True
    else:
        state.message = "Incorrect! Try again."

    return gamemode1(state)


# -------------------------
# Hint Route
# -------------------------

@route
def hint(state: State) -> Page:

    if state.game_over:
        return gamemode1(state)

    if state.hint_used:
        state.hint_message = "You have already used your hint."
        return gamemode1(state)

    answer = find_player_by_id(
        state.players, state.answer_id, state.player_id_index
    )

    if answer is not None:
        clues = []

        if answer.teams.current_team:
            clues.append("Current Team: " + answer.teams.current_team)
        if answer.college:
            clues.append("College: " + answer.college)
        if answer.position:
            clues.append("Position: " + answer.position)

        if clues:
            state.hint_message = "Hint: " + random.choice(clues)
            state.hint_used = True
        else:
            state.hint_message = "No hint information is available."

    return gamemode1(state)


# -------------------------
# New Game Route
# -------------------------

@route
def new_game_route(state: State) -> Page:

    if not state.players:
        return index(state)

    state = new_game(state)

    return gamemode1(state)


# -------------------------
# Difficulty Routes
# -------------------------

@route
def normal_mode(state: State) -> Page:

    if not state.players:
        return index(state)

    state.hard_mode = False
    state.gamemode = 1

    state = new_game(state)

    return gamemode1(state)


@route
def hard_mode_route(state: State) -> Page:

    if not state.players:
        return index(state)

    state.hard_mode = True
    state.gamemode = 2

    state = new_game(state)

    return gamemode1(state)


# -------------------------
# Instructions
# -------------------------

@route
def instructions(state: State) -> Page:

    return Page(state, [
        Div(
            Header("How to Play"),
            "1. Search for an NFL player.",
            "2. Optionally filter by position.",
            "3. Select a player from the matching results.",
            "4. Submit your guess and compare the clues.",
            Header("Game Modes"),
            "Normal Mode: 6 guesses and 7 categories.",
            "Hard Mode: 4 guesses and 3 categories.",
            Header("Normal Mode Categories"),
            "Position: Shows whether the position matches or belongs to the same group.",
            "Number: Shows whether the jersey number is higher or lower.",
            "Draft Year: Shows whether the draft year is higher or lower.",
            "Team: Shows whether the current team matches.",
            "Experience: Shows whether years of experience are higher or lower.",
            "College: Shows whether the college matches.",
            "Name: Shows whether you guessed the correct player.",
            Header("Hard Mode Categories"),
            "Draft Year: Shows whether the draft year is higher or lower.",
            "Draft Number: Shows whether the overall draft pick is higher or lower.",
            "Position: Shows whether the position matches or belongs to the same group.",
            Header("Position Colors"),
            "Green: Same position group.",
            "Yellow: Different offense/defense groups.",
            "Gray: Unknown position or special teams compared with another group.",
            Header("Hints"),
            "You can use one hint per game.",
            "A hint reveals the mystery player's current team, college, or position.",
            Div(
                Button("Play Game", "/gamemode1"),
                Button("Home", "/"),
                style_text_align="center"
            ),
            style_text_align="center"
        )
    ])

# Start Server

def make_initial_state() -> State:
    # Preserve the original CSV loading process: load the data once.
    players = load_players()

    # Build indexes once so lookups do not repeatedly scan every player.
    player_id_index = {}
    player_label_index = {}
    search_names = []
    search_index = {}
    search_full_index = {}

    for index, player in enumerate(players):
        player_id_index[player.player_id] = index
        player_label_index[player_label(player).lower()] = index

        name_parts = player.name.lower().split()
        search_names.append(name_parts)
        if len(name_parts) > 1:
            full_name = " ".join(name_parts)
            search_full_index.setdefault(full_name, []).append(index)

        # Store every prefix of the first name.
        if name_parts:
            first_name = name_parts[0]
            for end in range(1, len(first_name) + 1):
                prefix = first_name[:end]
                search_index.setdefault(prefix, []).append(index)

            # Store every prefix of the last name separately.
            if len(name_parts) > 1:
                last_name = name_parts[-1]
                for end in range(1, len(last_name) + 1):
                    prefix = last_name[:end] + "|LAST"
                    search_index.setdefault(prefix, []).append(index)

    return State(
        gamemode=1,
        answer_id="",
        guesses=[],
        game_over=False,
        message="",
        hard_mode=False,
        players=players,
        developer_mode=False,
        search_results=[],
        hint_used=False,
        hint_message="",
        player_id_index=player_id_index,
        player_label_index=player_label_index,
        search_names=search_names,
        search_index=search_index,
        search_full_index=search_full_index
    )


# Set developer_mode to True temporarily when testing.
start_server(make_initial_state())



