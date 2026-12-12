"""HTTP API routers."""

from . import avatar, chat, memory, models, profile, system, voice

ALL = [system.router, profile.router, chat.router, memory.router, models.router, voice.router, avatar.router]
