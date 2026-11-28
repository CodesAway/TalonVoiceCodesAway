from talon import Context, Module

mod = Module()
ctx = Context()

apps = mod.apps
apps.google_photos = """
app: chrome
and title: /photos\\.google\\.com/
"""

ctx.matches = r"""
app: google_photos
"""


@ctx.action_class("user")
class UserActions:
    pass
