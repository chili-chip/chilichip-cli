"""chilichip publish, builds and set-live against a fake chili-platform over HTTP."""
import hashlib
import struct

import mock
import pytest
from click.testing import CliRunner
from fakes import FakeBuilds

from chilichip import ChilichipError, cli, publish


@pytest.fixture
def blit(test_resources):
    return test_resources / 'doom-fire-vgc.blit'


@pytest.fixture
def platform(monkeypatch):
    with FakeBuilds() as fake:
        monkeypatch.setenv('CHILICHIP_PLATFORM_URL', fake.url)
        monkeypatch.setenv('CHILI_PLATFORM_TOKEN', fake.token)
        yield fake


def invoke(*args, **kwargs):
    return CliRunner().invoke(cli.main, [str(a) for a in args], **kwargs)


# publish


def test_publish_uploads_the_build(platform, blit):
    result = invoke('publish', blit, '--game', 12, '--note', 'Żółta papryka\n"quoted"')
    assert result.exit_code == 0, result.output

    (name, data, note), = platform.uploads
    assert name.endswith('.blit')
    assert data == blit.read_bytes()
    assert note == 'Żółta papryka\n"quoted"'

    assert 'Doom Fire v1.0.0' in result.output
    assert 'build 1' in result.output
    assert 'waiting for review' in result.output
    assert f'{platform.url}/sdk-games/12' in result.output
    assert platform.token not in result.output


def test_publish_cuts_a_long_note(platform, blit):
    # GitHub release notes are often longer than the 500 characters the platform takes
    result = invoke('publish', blit, '--game', 12, '--note', 'x' * 700)
    assert result.exit_code == 0, result.output
    note = platform.uploads[0][2]
    assert len(note) == 500
    assert note.endswith('...')
    assert '500 characters' in result.output


def test_publish_the_same_file_twice_uploads_it_once(platform, blit):
    # a re-run of a CI job must not use up another of the game's 20 builds
    assert invoke('publish', blit, '--game', 12).exit_code == 0
    result = invoke('publish', blit, '--game', 12)
    assert result.exit_code == 0, result.output
    assert 'already uploaded as build 1' in result.output
    assert len(platform.uploads) == 1


def test_publish_a_rejected_file_again_fails(platform, blit):
    sha256 = hashlib.sha256(blit.read_bytes()).hexdigest()
    platform.builds = [platform.row(3, sha256=sha256, review_status='rejected', review_note='Crashes on MENU.')]
    result = invoke('publish', blit, '--game', 12)
    assert result.exit_code == 1
    assert 'rejected' in result.output
    assert 'Crashes on MENU.' in result.output
    assert not platform.uploads


def test_publish_needs_a_token(platform, blit, monkeypatch):
    monkeypatch.delenv('CHILI_PLATFORM_TOKEN')
    result = invoke('publish', blit, '--game', 12)
    assert result.exit_code == 1
    assert 'CHILI_PLATFORM_TOKEN' in result.output
    assert f'{platform.url}/sdk-games/12' in result.output  # where to make one
    assert not platform.requests


def test_publish_asks_for_the_token_in_a_terminal(platform, blit, monkeypatch):
    monkeypatch.delenv('CHILI_PLATFORM_TOKEN')
    monkeypatch.setattr(publish, 'interactive', lambda: True)
    result = invoke('publish', blit, '--game', 12, input=platform.token + '\n')
    assert result.exit_code == 0, result.output
    assert platform.token not in result.output  # typed without echo
    assert len(platform.uploads) == 1


def test_a_token_that_is_not_an_upload_token_is_not_sent(platform, blit, monkeypatch):
    monkeypatch.setenv('CHILI_PLATFORM_TOKEN', 'ghp_some-other-secret')
    result = invoke('publish', blit, '--game', 12)
    assert result.exit_code == 1
    assert 'chu_' in result.output
    assert 'ghp_some-other-secret' not in result.output
    assert not platform.requests


def test_a_pasted_token_may_have_spaces_around_it(platform, blit, monkeypatch):
    monkeypatch.setenv('CHILI_PLATFORM_TOKEN', f' {platform.token}\n')
    assert invoke('publish', blit, '--game', 12).exit_code == 0


def test_revoked_token(platform, blit, monkeypatch):
    monkeypatch.setenv('CHILI_PLATFORM_TOKEN', 'chu_old')
    result = invoke('publish', blit, '--game', 12)
    assert result.exit_code == 1
    assert 'revoked' in result.output
    assert 'chilichip login' not in result.output  # login doesn't help here


def test_wrong_game(platform, blit):
    result = invoke('publish', blit, '--game', 99)
    assert result.exit_code == 1
    assert 'game 99' in result.output
    assert not platform.uploads


@pytest.mark.parametrize('status, body, message', [
    (400, {'file': ['The file is damaged.']}, 'The file is damaged.'),
    (409, {'detail': 'A game keeps 20 builds. Delete an old one before uploading.'}, 'A game keeps 20 builds.'),
    (429, {'detail': 'Request was throttled.'}, 'Request was throttled.'),
    (403, b'<html>blocked</html>', '403'),
])
def test_publish_shows_why_the_platform_refused(platform, blit, status, body, message):
    platform.refuse_upload = (status, body)
    result = invoke('publish', blit, '--game', 12)
    assert result.exit_code == 1
    assert message in result.output
    assert 'Traceback' not in result.output


# local checks, before anything is sent


def damaged(data):
    """The same game with one byte of code changed: the header is fine, the CRC32 is not."""
    data = bytearray(data)
    data[2000] ^= 0xFF
    return bytes(data)


def without_metadata(data):
    end, = struct.unpack_from('<I', data, 16)
    return data[:end & 0x1FFFFFF]


@pytest.mark.parametrize('change, message', [
    (lambda data: b'not a game', 'not a .blit file'),
    (damaged, 'damaged'),
    (without_metadata, 'no metadata'),
    (lambda data: data[:-400], 'metadata'),
    (lambda data: data[:len(data) // 2], 'cut short'),
    (lambda data: data.replace(b'BLITTYPE' + data.split(b'BLITTYPE')[1][:17],
                               b'BLITTYPE' + b'launcher'.ljust(17, b'\0')), 'launcher'),
    (lambda data: data + bytes(8 * 1024 * 1024), '8 MB'),
])
def test_publish_checks_the_file_first(platform, blit, tmp_path, change, message):
    path = tmp_path / 'game.blit'
    path.write_bytes(change(blit.read_bytes()))
    result = invoke('publish', path, '--game', 12)
    assert result.exit_code == 1, result.output
    assert message in result.output
    assert not platform.requests


def test_publish_refuses_a_32blit_build(platform, test_resources):
    result = invoke('publish', test_resources / 'doom-fire.blit', '--game', 12)
    assert result.exit_code == 1
    assert 'vgc-blit' in result.output
    assert not platform.requests


def test_publish_needs_a_file_and_a_game(platform, blit):
    assert invoke('publish', 'missing.blit', '--game', 12).exit_code == 2
    assert invoke('publish', blit).exit_code == 2


# builds


def test_builds_lists_review_status_and_branches(platform):
    platform.builds = [
        platform.row(3),
        platform.row(2, review_status='rejected', review_note='Crashes on MENU.'),
        platform.row(1, review_status='approved', scan_status='passed'),
    ]
    platform.branches = {'public': 1, 'testing': 1}
    result = invoke('builds', '--game', 12)
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert 'waiting for review' in lines[0]
    assert 'rejected' in lines[1] and 'Crashes on MENU.' in result.output
    approved = next(line for line in lines if 'approved' in line)
    assert 'v1.1.0' in approved and 'public' in approved and 'testing' in approved


def test_builds_when_there_are_none(platform):
    result = invoke('builds', '--game', 12)
    assert result.exit_code == 0
    assert 'chilichip publish' in result.output


# set-live


def test_set_live_puts_an_approved_build_on_testing(platform):
    platform.builds = [platform.row(1, review_status='approved')]
    result = invoke('set-live', 1, '--game', 12)
    assert result.exit_code == 0, result.output
    assert platform.branches == {'public': None, 'testing': 1}
    assert 'testing' in result.output


def test_set_live_needs_an_approved_build(platform):
    platform.builds = [platform.row(1)]
    result = invoke('set-live', 1, '--game', 12)
    assert result.exit_code == 1
    assert 'Only an approved build can go live' in result.output


def test_set_live_unknown_build(platform):
    result = invoke('set-live', 7, '--game', 12)
    assert result.exit_code == 1
    assert 'build 7' in result.output


def test_the_token_is_not_sent_to_a_redirect_target(platform):
    # urllib repeats normal headers on a redirect, also to another host
    with mock.patch('urllib.request.urlopen', side_effect=OSError('stop')) as urlopen:
        with pytest.raises(ChilichipError):
            publish.Publisher(platform.url, platform.token).builds(12)
    request = urlopen.call_args.args[0]
    assert 'Authorization' not in request.headers
    assert request.unredirected_hdrs['Authorization'] == f'Bearer {platform.token}'
