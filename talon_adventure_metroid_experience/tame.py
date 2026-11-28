from talon import (
    Context,
    Module,
    actions,
    app,  # type: ignore
    speech_system,
    ui,  # type: ignore
)
from talon.grammar import Phrase

from ..andreas_talon.analyze_phrase.analyze_phrase import analyze_phrase

ctx = Context()

mod = Module()
mod.tag("tame_game", "Playing Talon Adventure Metroid Experience (TAME)")


class TalonAdventureMetroidExperience:
    def __init__(self):
        self.tame_playing = False
        self.expected_phrases: set[str] = set()
        self.expected_app: ui.App = None
        self.expected_title: str = ""
        # TODO: save and load this...reference namer)
        self.game_state: dict[str, any] = {}
        # TODO: morph this into a scalable idea in game_state
        self.state_index: int = 0
        # self.victory_sleep_time: float = 0
        self.handle_post_phrase: Phrase = None

    def show_game(self):
        tame.tame_playing = True

        self.continue_game()
        # edit_sandbox_file()

    def clear_expected_phrases(self):
        self.expected_phrases = set()
        self.expected_app = None
        self.expected_title = ""

    def deactivate(self):
        self.tame_playing = False
        self.clear_expected_phrases()
        self.state_index = 0
        actions.user.draft_hide()

    def setup(self):
        speech_system.register("pre:phrase", pre_phrase)
        speech_system.register("post:phrase", post_phrase)

    def set_next_step(self):
        victory_callback = self.game_state.get("victory_callback")
        if callable(victory_callback):
            victory_callback(self)

        tame.state_index += 1
        print(f"New state index: {tame.state_index}")
        tame.handle_post_phrase = None

        # if tame.victory_sleep_time:
        #     actions.sleep(tame.victory_sleep_time)

        self.continue_game()

    def continue_game(self):
        # TODO: do import based on where at in game
        # (added import here to prevent cyclic dependency when put tutorials in separate files)
        from .tame_tutorial import start_tutorial

        start_tutorial(self)


tame = TalonAdventureMetroidExperience()
# app.register("ready", tame.setup)


def pre_phrase(phrase: Phrase):
    if not phrase["phrase"]:
        return

    print(f"TAME phrase: {' '.join(phrase['phrase'])}")

    if "parsed" in phrase:
        # Get an analyzed phrase
        analyzed_phrase = analyze_phrase(phrase)
        commands = analyzed_phrase.commands
        print(f"Command count: {len(commands)}")

    # Necessary, otherwise can never stop if expecting a phrase
    if " ".join(phrase["phrase"]) == "tame stop":
        return

    if tame.expected_phrases:
        handle_expected_phrase(phrase)
        return

    # for command in commands:a
    #     print(command)

    # Pretty print analyzed phrase
    # TODO: investigate (see what info can pbe used for my needs)
    # pretty_print_phrase(analyzed_phrase)


def post_phrase(phrase: Phrase):
    if phrase == tame.handle_post_phrase:
        tame.set_next_step()
        tame.game_state.pop("victory_callback", None)


def handle_expected_phrase(phrase: Phrase):
    words = phrase["phrase"]
    if len(words) == 0:
        return

    if type(words) is not list:
        words = list(words)

    active_app = ui.active_app()
    app_matches = active_app == tame.expected_app if tame.expected_app else True
    title_matches = (
        active_app.active_window.title == tame.expected_title
        if tame.expected_title
        else True
    )

    words_text = " ".join(words)
    words_match = words_text in tame.expected_phrases

    if words_match and app_matches and title_matches:
        # TODO: may have an action to do, such as when play Talon alphabet game

        tame.clear_expected_phrases()
        # tame.set_next_step()
        tame.handle_post_phrase = phrase
        return

    cancel_entire_phrase(phrase)
    if words_match:
        error_message = f'TAME:\nIgnoring "{words_text}"\n(wrong window has focus...switching focus)'
    elif len(tame.expected_phrases) == 1:
        error_message = f'TAME:\nIgnoring "{words_text}"\n(expected "{next(iter(tame.expected_phrases))}")'
    else:
        error_message = f'TAME:\nIgnoring "{words_text}"\n(expected one of {str(list(tame.expected_phrases)).removeprefix("[").removesuffix("]")})'

    print(error_message)
    app.notify(error_message)

    if words_match:
        # Find window in app that matches the title
        window = next(
            (a for a in tame.expected_app.windows() if a.title == tame.expected_title),
            tame.expected_app.active_window,
        )

        # Change focus to expected app (might still be wrong window, but not sure if need better logic)
        actions.user.switcher_focus_window(window)


# Source: %appdata%\talon\user\community\plugin\cancel\cancel.py
def cancel_entire_phrase(phrase: Phrase):
    phrase["phrase"] = []
    if "parsed" in phrase:
        phrase["parsed"]._sequence = []


@mod.action_class
class Actions:
    def tame_play():
        """Plays Talon Adventure Metroid Experience (TAME)"""
        ctx.tags = ["user.tame_game"]
        tame.deactivate()
        tame.setup()
        tame.show_game()

    def tame_stop():
        """Stops Talon Adventure Metroid Experience (TAME)"""
        speech_system.unregister("pre:phrase", pre_phrase)
        speech_system.unregister("post:phrase", post_phrase)
        tame.deactivate()
        tame.game_state.clear()
        ctx.tags = []
