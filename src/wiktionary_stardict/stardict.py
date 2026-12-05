from pathlib import Path
from sqlite3 import Connection
from typing import TypedDict


def download_image(
    res_path: Path, url: str, edition: str, session, title: str
) -> Path | None:
    import re
    import urllib.parse

    from requests.exceptions import RequestException

    from .main import logger

    filename = url.rsplit("/", maxsplit=1)[-1]
    if "?" in filename:
        filename = filename[: filename.index("?")]
    filename = urllib.parse.unquote(re.sub(r"\..*\.", ".", filename))
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("/"):
        url = f"https://{edition.removesuffix('-desktop')}.wiktionary.org/{url.lstrip('/')}"
    url = set_thumbnail_size(url)
    if not res_path.is_dir():
        res_path.mkdir()
    file_path = res_path / filename
    fail_path = res_path / (filename + "_fail")
    if not (file_path.is_file() or fail_path.is_file()):
        cache_path = Path(f"build/{edition}_images/{filename}")
        if cache_path.is_file():
            cache_path.copy(file_path)
            logger.info(f"Use cached image {filename} for page '{title}'")
            return file_path
        else:
            try:
                r = session.get(url)
                if r.ok:
                    with open(file_path, "wb") as f:
                        f.write(r.content)
                    logger.info(f"Download image {filename} for page '{title}'")
                    return file_path
                else:
                    logger.warning(
                        f'Download image "{url}" in page "{title}" failed: '
                        f"{r.status_code=} {r.reason=} {r.text=}"
                    )
                    fail_path.touch()
            except RequestException as e:
                logger.warning(f'Download image "{url}" in page "{title}" failed: {e}')
                fail_path.touch()
    return None


def set_thumbnail_size(url: str) -> str:
    # https://www.mediawiki.org/wiki/Common_thumbnail_sizes
    import re

    url_prefix, filename = url.rsplit("/", maxsplit=1)
    m = re.match(r"(\d+)px-", filename)
    if "/thumb/" in url and m is not None:
        orig_size = int(m.group(1))
        new_size = orig_size
        found_size = False
        for allowed_size in (20, 40, 60, 120, 250, 330, 500, 960, 1280, 1920, 3840):
            if orig_size <= allowed_size:
                new_size = allowed_size
                found_size = True
                break
        if not found_size:
            new_size = 3840
        filename = f"{new_size}{filename[m.end(1) :]}"

    return f"{url_prefix}/{filename}"


class DictInfo(TypedDict):
    bookname: str
    wordcount: int
    synwordcount: int
    filename: str
    filesize: int


def create_stardict(edition: str, snapshot_date: str, lemma_lang: str) -> DictInfo:
    import shutil
    import sqlite3
    import tarfile
    from contextlib import closing
    from pathlib import Path

    from mediawiki_langcodes import name_to_code

    from .edition import EDITIONS
    from .main import logger

    lemma_code = name_to_code(lemma_lang, edition)
    folder_name = f"{lemma_code}-{edition}"
    out_path = Path("build") / folder_name
    if out_path.exists():
        shutil.rmtree(out_path)
    out_path.mkdir(parents=True)
    db_path = Path(f"build/{lemma_lang}.db")
    bookname = (
        EDITIONS[edition]["wiki_name"]
        + f" {lemma_lang}-{EDITIONS[edition]['lang_name']}"
    )
    with closing(sqlite3.connect(db_path)) as conn:
        logger.info(f"start creating {folder_name} dict and idx files")
        wordcount, idxfilesize, use_64_bits_offset = create_dict_idx_file(
            out_path, conn, edition
        )
        logger.info(
            f"{lemma_lang} {folder_name} dict and idx files created {wordcount=}"
        )
        synwordcount = create_syn_file(out_path, conn)
        logger.info(f"{lemma_lang} {folder_name} syn file created {synwordcount=}")
        create_ifo_file(
            out_path,
            bookname,
            wordcount,
            synwordcount,
            idxfilesize,
            snapshot_date,
            64 if use_64_bits_offset else 32,
        )
    res_path = out_path / "res"
    css_path = get_css_path(edition)
    if css_path.exists():
        css_path.copy(out_path / f"{folder_name}.css")
    tar_path = out_path.with_suffix(".tar.zst")
    if tar_path.exists():
        tar_path.unlink()
    with tarfile.open(name=tar_path, mode="x:zst") as tar:
        tar.add(out_path, arcname=".")
    res_dst_path = Path(f"build/{lemma_lang}_res_images")
    if res_dst_path.is_dir():
        shutil.rmtree(res_dst_path)
    if res_path.is_dir():
        shutil.move(res_path, res_dst_path)
    shutil.rmtree(out_path)
    db_path.unlink()
    return {
        "bookname": bookname,
        "wordcount": wordcount,
        "synwordcount": synwordcount,
        "filename": tar_path.name,
        "filesize": tar_path.stat().st_size,
    }


def get_css_path(edition: str) -> Path:
    from importlib.resources import files

    return files("wiktionary_stardict") / "css" / edition / "style.css"


def convert_number(number: int, use_64_bits: bool = False) -> bytes:
    import struct

    return struct.pack("!Q" if use_64_bits else "!I", number)


def create_dict_idx_file(
    folder: Path, conn: Connection, edition: str
) -> tuple[int, int, bool]:
    from idzip import IdzipFile
    from idzip.compressor import IdzipWriter

    from .db import check_def_len, iter_entries
    from .main import logger
    from .snapshot import init_requests_session

    dict_path = folder / (folder.name + ".dict")
    idx_path = folder / (folder.name + ".idx")
    res_path = folder / "res"
    use_64_bits_offset = check_def_len(conn)
    if use_64_bits_offset:
        logger.warning(f"{folder.name} uses 64 bits offset")
    IdzipWriter.enforce_extension = False
    with (
        IdzipFile(str(dict_path), "wb") as dict_f,
        open(idx_path, "wb") as idx_f,
        init_requests_session() as session,
    ):
        offset = 0
        wordcount = 0
        for definition, title, images in iter_entries(conn):
            def_bytes = definition.encode("utf-8")
            dict_f.write(def_bytes)
            def_len = len(def_bytes)
            idx_f.write(
                title.encode("utf-8")
                + b"\0"
                + convert_number(offset, use_64_bits_offset)
                + convert_number(def_len)
            )
            offset += def_len
            wordcount += 1
            for image in images:
                download_image(res_path, image, edition, session, title)

    dict_path.rename(dict_path.with_suffix(".dict.dz"))
    return wordcount, idx_path.stat().st_size, use_64_bits_offset


def create_syn_file(folder: Path, conn: Connection) -> int:
    from .db import iter_forms

    syn_path = folder / (folder.name + ".syn")
    synwordcount = 0
    with open(syn_path, "wb") as f:
        for form, index in iter_forms(conn):
            f.write(form.encode("utf-8") + b"\0" + convert_number(index))
            synwordcount += 1
    return synwordcount


def create_ifo_file(
    folder: Path,
    bookname: str,
    wordcount: int,
    synwordcount: int,
    idxfilesize: int,
    snapshot_date: str,
    idxoffsetbits: int,
):
    from datetime import date

    with open(folder / (folder.name + ".ifo"), "w") as f:
        f.write(f"""StarDict's dict ifo file
version=3.0.0
bookname={bookname}
wordcount={wordcount}
synwordcount={synwordcount}
idxfilesize={idxfilesize}
idxoffsetbits={idxoffsetbits}
author=xxyzz
website=https://xxyzz.github.io/wiktionary_stardict/
description=Snapshot {snapshot_date}, Wiktionary license CC BY-SA 4.0
date={date.today().isoformat()}
sametypesequence=h
""")


def download_last_release_images(edition: str):
    import shutil
    import subprocess
    import tarfile

    from .main import logger

    zst_name = f"{edition}_images.tar.zst"
    subprocess.run(
        ["gh", "release", "download", "-D", "build", "-p", zst_name], check=False
    )
    zst_path = Path("build") / zst_name
    if zst_path.is_file():
        archive_folder = Path(f"build/{edition}_images")
        if archive_folder.is_dir():
            shutil.rmtree(archive_folder)
        with tarfile.open(name=zst_path, mode="r") as tar:
            tar.extractall(archive_folder)
        logger.info(f"Cache image folder: {archive_folder.resolve()}")
        zst_path.unlink()


def archive_images(edition: str):
    import shutil
    import tarfile

    from .main import logger

    archive_folder = Path(f"build/{edition}_images")
    if archive_folder.is_dir():
        logger.info(
            f"Cached {sum(1 for path in archive_folder.iterdir() if path.is_file())} images"
        )
        shutil.rmtree(archive_folder)
    archive_folder.mkdir()
    has_file = False
    for images_dir in Path("build").glob("*_res_images"):
        for image in images_dir.iterdir():
            if image.is_file() and not image.name.endswith("_fail"):
                image.move(archive_folder / image.name)
                has_file = True
        shutil.rmtree(images_dir)
    if has_file:
        tar_path = archive_folder.with_suffix(".tar.zst")
        tar_path.unlink(True)
        with tarfile.open(name=tar_path, mode="x:zst") as tar:
            tar.add(archive_folder, arcname=".")
        logger.info(
            f"Total {sum(1 for path in archive_folder.iterdir() if path.is_file())} images"
        )
    shutil.rmtree(archive_folder)
