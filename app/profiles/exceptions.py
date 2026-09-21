from utils import messages
from utils.exceptions import ErrorReason, HTTPNotFoundException


class CharacterNotFoundError(HTTPNotFoundException):
    message = messages.CHARACTER_NOT_FOUND
    reason = ErrorReason.CHARACTER_NOT_FOUND
