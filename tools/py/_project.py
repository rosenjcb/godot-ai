"""The game's PixelLab identity (art/pixellab_project.json) and the manifest checks that use it.
Spec: docs/pixellab-project.spec.md. The same rules as art/pixellab_project.gd (the tests' side); keep the two in step.

art/pixellab_project.json (game-owned, written by the setup-project skill):
    { "name": "Kpop Dog Walkers", "folder_id": "<PixelLab folder or game project uuid>", "tag": "kpop-dog-walkers" }

Every entry of anims/pixellab.json and props/pixellab.json carries "project": "<tag>". The tools have no
PixelLab API key (downloads need none), so they can't see folders or tags: filing and tagging on PixelLab
are MCP calls the skills make, and these checks cover what the repo records.
"""
import os
import re

from _common import read_json, warn

PATH = 'art/pixellab_project.json'
MANIFESTS = ('anims/pixellab.json', 'props/pixellab.json')
STATUS_TAGS = ('pilot', 'in-game', 'unused')
_UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
_SLUG = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')


def slug(name):
    """The tag for a game name: 'Kpop Dog Walkers' -> 'kpop-dog-walkers'."""
    return re.sub(r'[^a-z0-9]+', '-', (name or '').lower()).strip('-')[:50].strip('-')


def identity_problems(ident):
    """What is wrong with an identity dict ([] when it is valid)."""
    if not isinstance(ident, dict):
        return ['%s is not a JSON object' % PATH]
    out = []
    if not str(ident.get('name') or '').strip():
        out.append('%s: "name" is empty' % PATH)
    if not _UUID.match(str(ident.get('folder_id') or '')):
        out.append('%s: "folder_id" is not a PixelLab project uuid (list_projects)' % PATH)
    tag = str(ident.get('tag') or '')
    if not _SLUG.match(tag) or len(tag) > 50:
        out.append('%s: "tag" must be the game\'s slug, lowercase words joined by "-", at most 50 characters (got "%s")' % (PATH, tag))
    elif tag in STATUS_TAGS:
        out.append('%s: "tag" can\'t be a status tag (%s)' % (PATH, ', '.join(STATUS_TAGS)))
    return out


def load(root):
    """The identity dict, or None when the game has none yet."""
    return read_json(os.path.join(root, PATH), None)


def tag_of(root):
    """This game's tag for a new manifest entry, or None (with a warning) when there is no valid identity."""
    ident = load(root)
    if ident is None:
        warn('no %s: the new entry gets no "project". Set up the PixelLab identity (setup-project skill, '
             'docs/pixellab-project.spec.md)' % PATH)
        return None
    if identity_problems(ident):
        warn('; '.join(identity_problems(ident)))
        return None
    return ident['tag']


def entries(root):
    """Every manifest entry as (manifest, label, entry dict)."""
    out = []
    anims = read_json(os.path.join(root, MANIFESTS[0]), {}) or {}
    for folder, e in anims.items():
        if isinstance(e, dict):
            out.append((MANIFESTS[0], folder, e))
    props = read_json(os.path.join(root, MANIFESTS[1]), {}) or {}
    for key, lst in props.items():
        for i, e in enumerate(lst if isinstance(lst, list) else [lst]):
            if isinstance(e, dict):
                out.append((MANIFESTS[1], '%s [%d]' % (key, i), e))
    return out


def entry_problem(e, tag):
    """'' when the entry belongs to this game, else what is wrong."""
    p = e.get('project')
    if not p:
        return 'no "project"'
    if p != tag:
        return '"project" is "%s", not this game\'s "%s"' % (p, tag)
    return ''


def pixellab_assets(root):
    """The PixelLab library assets the manifests use, as [(asset id, kind, label)]; kind is character, object
    (map_object/object: tag them) or job (a source_job/detail_job: file it if add_to_project takes it)."""
    out, seen = [], set()

    def add(i, kind, label):
        if i and i not in seen:
            seen.add(i)
            out.append((i, kind, label))
    for man, label, e in entries(root):
        if man == MANIFESTS[0]:
            add(e.get('id'), 'character', label)
            continue
        if e.get('kind') in ('map_object', 'object'):
            add(e.get('id'), 'object', label)
        for k in ('source_job', 'detail_job'):
            v = e.get(k)
            for j in (v if isinstance(v, list) else [v]):
                add(j, 'job', label)
    return out
