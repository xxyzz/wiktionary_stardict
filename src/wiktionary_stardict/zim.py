from collections.abc import Iterator
from pathlib import Path

from libzim.writer import Item

from .stardict import DictInfo


def download_zim(edition: str) -> Path:
    import subprocess

    zim_path = get_zim_path(edition)
    if not zim_path.exists():
        subprocess.run(
            [
                "gh",
                "release",
                "download",
                "-D",
                "build",
                "-p",
                f"{edition}.zim",
                "-R",
                "xxyzz/snapshot",
            ],
            check=True,
        )
    return zim_path


def open_zim(path: Path):
    from libzim.reader import Archive

    return Archive(path)


def get_zim_path(edition: str) -> Path:
    return Path(f"build/{edition}.zim")


def get_zim_page(zim, title: str) -> str:
    if not zim.has_entry_by_title(title):
        return ""
    entry = zim.get_entry_by_title(title)
    item = entry.get_item()
    return bytes(item.content).decode("UTF-8")


class MyItem(Item):
    def __init__(self, title, path, content, mimetype, fpath):
        super().__init__()
        self.title = title
        self.path = path
        self.content = content
        self.mimetype = mimetype
        self.fpath = fpath

    def get_path(self):
        return self.path

    def get_title(self):
        return self.title

    def get_mimetype(self):
        return self.mimetype

    def get_contentprovider(self):
        from libzim.writer import FileProvider, StringProvider

        if self.fpath is not None:
            return FileProvider(self.fpath)
        return StringProvider(self.content)

    def get_hints(self):
        from libzim.writer import Hint

        return {Hint.FRONT_ARTICLE: self.fpath is None}


def create_zim(edition: str, snapshot_date: str, lemma_lang: str) -> DictInfo:
    import shutil
    import sqlite3
    from contextlib import closing
    from datetime import UTC, datetime

    from libzim.writer import Compression, Creator, Hint
    from mediawiki_langcodes import name_to_code

    from .db import iter_entries, iter_forms
    from .edition import EDITIONS
    from .main import logger
    from .snapshot import init_requests_session
    from .stardict import download_image, get_css_path

    gloss_code = edition.removesuffix("-desktop")
    lemma_code = name_to_code(lemma_lang, gloss_code)
    zim_name = (
        EDITIONS[gloss_code]["wiki_name"]
        + f" {lemma_lang}-{EDITIONS[gloss_code]['lang_name']}"
    )
    zim_path = Path(f"build/{lemma_code}-{edition}.zim")
    db_path = Path(f"build/{lemma_lang}.db")
    res_path = Path(f"build/{lemma_code}-{edition}")
    wordcount = 0
    synwordcount = 0
    logger.info(f"start creating {zim_path.name} file")
    with (
        Creator(zim_path)
        .config_compression(Compression.zstd)
        .config_indexing(False, EDITIONS[gloss_code]["lang_code"]) as creator,
        closing(sqlite3.connect(db_path)) as conn,
        init_requests_session() as session,
    ):
        # https://www.openzim.org/wiki/Metadata
        for name, value in {
            "Name": zim_name,
            "Title": zim_name,
            "Creator": "xxyzz",
            "Publisher": "xxyzz",
            "Date": datetime.now(UTC).strftime("%Y-%m-%d"),
            "Description": f"Snapshot {snapshot_date}, Wiktionary license CC BY-SA 4.0",
            "Language": EDITIONS[gloss_code]["lang_code"],
        }.items():
            creator.add_metadata(name, value)
        creator.add_illustration(b"\x89PNG\x0d\x0a\x1a\x0a", 48)
        for index, (definition, title, images) in enumerate(iter_entries(conn)):
            creator.add_item(MyItem(title, str(index), definition, "text/html", None))
            wordcount += 1
            for image in images:
                img_path = download_image(res_path, image, edition, session, title)
                if img_path is not None:
                    try:
                        creator.add_item(
                            MyItem(
                                img_path.name,
                                img_path.name,
                                "",
                                img_mime_type(img_path),
                                img_path,
                            )
                        )
                    except RuntimeError:
                        pass
        for form, target_id in iter_forms(conn):
            synwordcount += 1
            try:
                creator.add_alias(
                    form, form, str(target_id), {Hint.FRONT_ARTICLE: True}
                )
            except RuntimeError:
                pass
        css_path = get_css_path(edition)
        if css_path.exists():
            creator.add_item(
                MyItem(css_path.name, css_path.name, "", "text/css", css_path)
            )
        for js_path in get_js_paths(edition):
            creator.add_item(
                MyItem(
                    js_path.name, js_path.name, "", "application/javascript", js_path
                )
            )

    res_dst_path = Path(f"build/{lemma_lang}_res_images")
    if res_dst_path.is_dir():
        shutil.rmtree(res_dst_path)
    if res_path.is_dir():
        for img_path in res_path.iterdir():
            if img_path.name.endswith("_fail"):
                img_path.unlink()
        shutil.move(res_path, res_dst_path)
    db_path.unlink()
    logger.info(
        f"{lemma_lang} {zim_path.name} file created {wordcount=} {synwordcount=}"
    )
    return {
        "bookname": zim_name,
        "wordcount": wordcount,
        "synwordcount": synwordcount,
        "filename": zim_path.name,
        "filesize": zim_path.stat().st_size,
    }


def img_mime_type(img_path: Path) -> str:
    # https://commons.wikimedia.org/wiki/Commons:File_types
    match img_path.suffix.lower():
        case ".gif":
            return "image/gif"
        case ".jpg" | ".jpeg" | ".jpe" | ".jif" | ".jfif" | ".jfi":
            return "image/jpeg"
        case ".png":
            return "image/png"
        case ".svg" | ".svgz":
            return "image/svg+xml"
        case ".tiff" | ".tif":
            return "image/tiff"
        case ".webp":
            return "image/webp"
        case ".xcf":
            return "image/x-xcf"
        case _:
            return ""


def get_js_paths(edition: str) -> Iterator[Path]:
    from importlib.resources import files

    return (files("wiktionary_stardict") / "js" / edition).glob("*.js")
