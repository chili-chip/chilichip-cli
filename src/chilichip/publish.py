"""Upload .blit builds of a C++ game to Chili Platform and follow their review.

These calls need an upload token (chu_...): the owner makes one for one game, on
the game's page on the website. The device token from `chilichip login` only
reads the library, so it can't upload anything. An upload token can upload
builds, read them and put an approved one on the testing branch. Players get a
build only when the owner sets it live on public, on the website.
"""
from __future__ import annotations

import binascii
import os
import pathlib
import sys
import uuid

import click

from . import ChilichipError
from .console import blit_code_range, check_blit, read_blit
from .platform_api import Platform, PlatformError, sha256

TOKEN_VARIABLE = 'CHILI_PLATFORM_TOKEN'
TOKEN_PREFIX = 'chu_'
MAX_BUILD_BYTES = 8 * 1024 * 1024  # as in chili-platform src/games/builds.py
NOTE_LENGTH = 500
UPLOAD_TIMEOUT = 120  # the platform checks the whole file before it answers
REVIEW_NAMES = {'pending': 'waiting for review', 'approved': 'approved', 'rejected': 'rejected'}


def interactive():
    return sys.stdin.isatty()


def game_page(url, game):
    """The game's page for its owner: builds, upload tokens, testers and going live."""
    return f'{url}/sdk-games/{game}'


def upload_token(page):
    """The token from the environment, or typed in without echo. It is never an option:
    command lines end up in the shell history and in process lists."""
    token = os.environ.get(TOKEN_VARIABLE, '').strip()
    if not token and interactive():
        token = click.prompt(f'Upload token (make one at {page})', hide_input=True).strip()
    if not token:
        raise ChilichipError(
            f'No upload token. Make one under "Upload tokens for CI" at {page} '
            f'and put it in the {TOKEN_VARIABLE} environment variable.')
    if not token.startswith(TOKEN_PREFIX):
        raise ChilichipError(
            f'This is not an upload token: those start with {TOKEN_PREFIX}. Make one at {page}')
    return token


def check_build(path):
    """Refuse a file the platform or the console would refuse. Returns its BlitInfo."""
    path = pathlib.Path(path)
    if path.stat().st_size > MAX_BUILD_BYTES:
        raise ChilichipError(f'{path.name} is too big: a build can have up to {MAX_BUILD_BYTES // 1024 ** 2} MB.')
    info = read_blit(path)
    check_blit(info, path.name)

    data = path.read_bytes()
    start, end = blit_code_range(data)
    if end > len(data):
        raise ChilichipError(f'{path.name} is cut short. Build it again.')
    if data[end:end + 8] != b'BLITMETA':
        raise ChilichipError(
            f'{path.name} has no metadata (title, author, version). '
            'Build it with blit_metadata() in CMakeLists.txt, as the game template does.')
    if info.checksum is None:
        raise ChilichipError(f'The metadata of {path.name} is cut short or damaged. Build it again.')
    if binascii.crc32(data[start:end]) != info.checksum:
        raise ChilichipError(f'{path.name} is damaged: its checksum does not match. Build it again.')
    if info.category == 'launcher':
        raise ChilichipError(
            f'{path.name} has the category "launcher", which is only for the console\'s home screen. '
            'Set another category (for example game) in metadata.yml.')
    return info


def short_note(note):
    note = note.strip()
    return note if len(note) <= NOTE_LENGTH else note[:NOTE_LENGTH - 3] + '...'


def multipart(data, note):
    """The upload as multipart/form-data (RFC 7578). Returns (body, content type)."""
    boundary = uuid.uuid4().hex
    body = b''.join([
        f'--{boundary}\r\nContent-Disposition: form-data; name="note"\r\n'
        'Content-Type: text/plain; charset=utf-8\r\n\r\n'.encode(), note.encode(),
        f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="game.blit"\r\n'
        'Content-Type: application/octet-stream\r\n\r\n'.encode(), data,
        f'\r\n--{boundary}--\r\n'.encode(),
    ])
    return body, f'multipart/form-data; boundary={boundary}'


def reason(body):
    """The text of an API error: {"detail": "..."} or {"field": ["...", ...]}."""
    lines = []
    for value in body.values() if isinstance(body, dict) else []:
        lines += [str(v) for v in value] if isinstance(value, list) else [str(value)]
    return ' '.join(lines) or 'The platform gave no reason.'


class Publisher(Platform):
    """The build endpoints of one game, with its upload token."""

    auth_scheme = 'Bearer'
    unknown_token = ('The platform does not know this upload token: it was revoked or copied wrong. '
                     'Make a new one on the game\'s page.')

    def builds(self, game):
        """{'builds': [newest first], 'branches': {'public': 3, 'testing': None}, ...}"""
        status, body = self.json('GET', f'/api/games/{game}/builds/')
        if status == 404:
            raise PlatformError(
                f'This token does not work for game {game}. The id is the number at the end of the '
                f'game\'s address, {game_page(self.url, "<id>")}, and each game has its own tokens.')
        if status != 200:
            raise PlatformError(f'Cannot read the builds ({status}). {reason(body)}')
        return body

    def upload(self, game, data, note=''):
        content, content_type = multipart(data, note)
        status, body = self.json('POST', f'/api/games/{game}/builds/', content=content,
                                 content_type=content_type, timeout=UPLOAD_TIMEOUT)
        if status != 201:
            raise PlatformError(f'The platform refused the build ({status}). {reason(body)}')
        return body

    def set_testing(self, game, number):
        status, body = self.json('POST', f'/api/games/{game}/builds/{number}/live/', {'branch': 'testing'})
        if status == 404:
            raise PlatformError(f'There is no build {number} in game {game}. See: chilichip builds --game {game}')
        if status != 200:
            raise PlatformError(f'Cannot set build {number} live ({status}). {reason(body)}')
        return body


def publish(client, game, path, note='', echo=click.echo):
    """Check the file, then upload it, unless the game already has this exact file."""
    data = pathlib.Path(path).read_bytes()
    digest = sha256(data)
    existing = next((b for b in client.builds(game)['builds'] if b['sha256'] == digest), None)
    if existing:
        if existing['review_status'] == 'rejected':
            why = f' "{existing["review_note"]}"' if existing['review_note'] else ''
            raise PlatformError(
                f'A reviewer rejected this exact file (build {existing["number"]}).{why} '
                'Fix the game and build it again.')
        echo(f'This file is already uploaded as build {existing["number"]}.')
        return existing

    short = short_note(note)
    if len(note.strip()) > NOTE_LENGTH:
        echo(f'The note is cut to {NOTE_LENGTH} characters.')
    return client.upload(game, data, short)
