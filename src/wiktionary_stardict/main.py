import logging
from contextlib import closing
from pathlib import Path

logging.basicConfig(format="%(asctime)s %(levelname)s: %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)


def get_xsl_path(edition: str, file: str) -> str:
    from importlib.resources import files

    return str(files("wiktionary_stardict") / "xslt" / edition / file)


def config_proc(proc):
    # https://www.saxonica.com/documentation13/index.html#!configuration/config-features
    # https://xerces.apache.org/xerces2-j/features.html
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/parserFeature?uri=http://apache.org/xml/features/nonvalidating/load-external-dtd",
        "false",
    )
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/parserFeature?uri=http://xml.org/sax/features/external-general-entities",
        "false",
    )
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/parserFeature?uri=http://xml.org/sax/features/external-parameter-entities",
        "false",
    )
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/allowedProtocols", "file"
    )
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/allow-external-functions", "false"
    )
    # https://docs.oracle.com/en/java/javase/25/security/java-api-xml-processing-jaxp-security-guide.html
    # JDK 25 has lower limits, set to 21's limits
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/parserProperty?uri=jdk.xml.maxGeneralEntitySizeLimit",
        "0",
    )
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/parserProperty?uri=jdk.xml.totalEntitySizeLimit",
        str(5 * (10**7)),
    )
    proc.set_configuration_property(
        "http://saxon.sf.net/feature/parserProperty?uri=jdk.xml.maxParameterEntitySizeLimit",
        "1000000",
    )


def init_worker(xsl_path: str, zim_path: Path | None, zim_xsl_path: Path | None):
    import atexit

    from requests import Session
    from saxonche import PySaxonProcessor

    from .zim import open_zim

    global proc, executable, zim, zim_xsl_exec, svg_xsl_exec, session
    proc = PySaxonProcessor(license=False)
    config_proc(proc)
    xsltproc = proc.new_xslt30_processor()
    executable = xsltproc.compile_stylesheet(stylesheet_file=xsl_path)
    if zim_path is not None:
        zim = open_zim(zim_path)
        zim_xsl_exec = xsltproc.compile_stylesheet(stylesheet_file=zim_xsl_path)
    else:
        zim = None
        zim_xsl_exec = None
    svg_xsl_exec = xsltproc.compile_stylesheet(
        stylesheet_file=get_xsl_path("", "svg.xsl")
    )
    session = Session()
    atexit.register(exit_worker)


def exit_worker():
    session.close()


def transform_worker(chunk_data) -> list[dict]:
    import json

    from saxonche import PySaxonApiError

    from .zim import get_zim_page

    json_result = transform(chunk_data, proc, executable, svg_xsl_exec, session)
    if zim is not None:
        for data in json_result:
            extra_forms = []
            for zim_page in data["zim_pages"]:
                page_text = get_zim_page(zim, zim_page)
                if page_text != "":
                    try:
                        zim_doc = proc.parse_xml(xml_text=page_text)
                        zim_result = zim_xsl_exec.transform_to_string(xdm_node=zim_doc)
                        extra_forms.extend(json.loads(zim_result))
                    except PySaxonApiError as err:
                        logger.error(f'Error in page: "{zim_page}" {err}')
            extra_forms = [f.strip() for f in extra_forms if f.strip() != ""]
            data["forms"] = list(dict.fromkeys(data["forms"] + extra_forms))

    return json_result


def transform(chunk_data, proc, executable, svg_xsl_exec, session) -> list[dict]:
    import json

    from saxonche import PySaxonApiError

    from .mathjax import tex2svg
    from .score import get_score_svg

    page_name = chunk_data["name"]
    try:
        document = proc.parse_xml(xml_text=chunk_data["html"])
        result = executable.transform_to_string(xdm_node=document)
    except PySaxonApiError as err:
        logger.error(f'Error in page: "{page_name}" {err}')
        return []
    json_result = json.loads(result)
    if json_result is None:
        logger.info(f'None result in page "{page_name}"')
        return []
    for data in json_result:
        data["page_name"] = page_name
        data["id"] = chunk_data["id"]
        data["forms"] = list(
            dict.fromkeys(f.strip() for f in data["forms"] if f.strip() != "")
        )
        svg_dict = {}
        for svg_data in data.get("svg", []):
            svg_body = svg_data.get("body", "").get("extsrc", "")
            match svg_data.get("name", ""):
                case "math" | "chem":
                    svg_dict[svg_body] = tex2svg(session, svg_data)
                case "score":
                    svg_dict[svg_body] = get_score_svg(page_name, svg_data)
        if len(svg_dict) > 0:
            try:
                doc = proc.parse_xml(xml_text=data["def"])
                svg_xsl_exec.set_parameter(
                    "data",
                    proc.make_string_value(json.dumps(svg_dict, ensure_ascii=False)),
                )
                data["def"] = svg_xsl_exec.transform_to_string(xdm_node=doc)
            except PySaxonApiError as err:
                logger.error(f'Add svg error in page: "{page_name}" {err}')

    return json_result


def iter_chunk_lines(page_names: set[str], f):
    import json

    dup_pages = 0
    total_pages = 0
    for line in f:
        data = json.loads(line)
        page_name = data["name"]
        total_pages += 1
        if page_name in page_names:
            dup_pages += 1
        else:
            page_names.add(page_name)
            yield data
    if dup_pages > 0:
        logger.info(f"{dup_pages} duplicated pages in {total_pages} pages")


def update_db(edition: str, db_path: Path):
    import sqlite3

    from .db import (
        create_indexes,
        create_sql_function,
        delete_links,
        delete_problematic_forms,
        insert_fragment_forms,
        update_index_num,
        update_index_num_desktop,
    )
    from .redirect import add_redirects, add_redirects_desktop

    gloss_code = edition.removesuffix("-desktop")
    is_desktop = edition.endswith("-desktop")
    with closing(sqlite3.connect(db_path)) as conn:
        create_sql_function(conn)
        create_indexes(conn)
        if is_desktop:
            update_index_num_desktop(conn)
        else:
            update_index_num(conn)
        delete_problematic_forms(conn)
        rdb_path = Path(f"build/{gloss_code}_redirect.db")
        if is_desktop:
            add_redirects_desktop(conn, rdb_path)
        else:
            add_redirects(conn, rdb_path)
            delete_links(conn)
            insert_fragment_forms(conn)
        conn.execute("PRAGMA optimize")
        conn.commit()


def init_mod_link_worker(is_desktop: bool):
    from saxonche import PySaxonProcessor

    global proc, executable
    proc = PySaxonProcessor(license=False)
    config_proc(proc)
    xsltproc = proc.new_xslt30_processor()
    executable = xsltproc.compile_stylesheet(
        stylesheet_file=get_xsl_path("", "mod_link.xsl")
    )
    executable.set_parameter("is-desktop", proc.make_boolean_value(is_desktop))


def mod_entry_link_href(data: tuple[int, str, list[str]]):
    import json

    id, xml, hrefs = data
    doc = proc.parse_xml(xml_text=xml)
    executable.set_parameter(
        "data", proc.make_string_value(json.dumps(hrefs, ensure_ascii=False))
    )
    return executable.transform_to_string(xdm_node=doc), id


def build(args):
    import json
    import sqlite3
    from concurrent.futures import ProcessPoolExecutor
    from functools import partial
    from os import process_cpu_count

    from .db import (
        init_db,
        insert_data,
        insert_data_desktop,
        iter_entry_with_links,
        update_entry_links,
    )
    from .edition import EDITIONS
    from .mathjax import shutdown_node, start_node
    from .redirect import download_redirect_db
    from .snapshot import download_chunk, get_chunk_zst_path, get_snapshot_chunks
    from .stardict import archive_images, create_stardict, download_last_release_images
    from .zim import create_zim, download_zim

    xsl_path = get_xsl_path(args.edition, "main.xsl")
    gloss_code = args.edition.removesuffix("-desktop")
    is_desktop = args.edition.endswith("-desktop")
    snapshot_identifier = f"{gloss_code}wiktionary_namespace_0"
    snapshot_date, chunk_num = get_snapshot_chunks(snapshot_identifier, args.page)
    conn_dict = {}
    zim_path = None
    zim_xsl_path = None
    redirect_db_path = download_redirect_db(gloss_code)
    if "zim_xsl" in EDITIONS[gloss_code]:
        zim_path = download_zim(gloss_code)
        zim_xsl_path = get_xsl_path(args.edition, EDITIONS[gloss_code]["zim_xsl"])

    page_names = set()
    node_process = start_node()
    with ProcessPoolExecutor(
        initializer=init_worker, initargs=(xsl_path, zim_path, zim_xsl_path)
    ) as executor:
        for chunk_idx in range(chunk_num):
            chunk_identifier = f"{snapshot_identifier}_chunk_{chunk_idx}"
            chunk_zst_path = get_chunk_zst_path(chunk_identifier)
            ndjson_path = chunk_zst_path.with_suffix(".ndjson")
            if not ndjson_path.exists() or len(args.page) > 0:
                download_chunk(gloss_code, chunk_identifier, chunk_zst_path, args.page)
            logger.info(f"start chunk {chunk_identifier}")
            with open(ndjson_path) as f:
                for results in executor.map(
                    transform_worker, iter_chunk_lines(page_names, f), chunksize=100
                ):
                    for data in results:
                        if data["lang"] not in conn_dict:
                            conn_dict[data["lang"]] = init_db(data["lang"])
                        if len(data["forms"]) > 0:
                            if is_desktop:
                                insert_data_desktop(
                                    conn_dict[data["lang"]],
                                    data["page_name"],
                                    data["id"],
                                    data["def"],
                                    data["forms"],
                                    data.get("form_of_only", False),
                                    data.get("form_of_targets", []),
                                    data["images"],
                                )
                            else:
                                insert_data(
                                    conn_dict[data["lang"]],
                                    data["page_name"],
                                    data["id"],
                                    data["def"],
                                    data["forms"],
                                    data.get("form_of_only", False),
                                    data.get("form_of_targets", []),
                                    data["images"],
                                    data["ids"],
                                    data["links"],
                                    data.get("extra_forms", []),
                                )
            if len(args.page) == 0:
                ndjson_path.unlink()
            logger.info(f"chunk {chunk_identifier} done")

    shutdown_node(node_process)
    page_names.clear()
    for conn in conn_dict.values():
        conn.commit()
        conn.close()
    db_paths = [Path(f"build/{lang}.db") for lang in conn_dict]
    with ProcessPoolExecutor(
        max_workers=min(len(conn_dict), process_cpu_count())
    ) as executor:
        list(executor.map(partial(update_db, args.edition), db_paths))

    with ProcessPoolExecutor(
        initializer=init_mod_link_worker, initargs=(is_desktop,)
    ) as executor:
        for db_path in db_paths:
            with closing(sqlite3.connect(db_path)) as conn:
                update_entry_links(
                    conn,
                    executor.map(
                        mod_entry_link_href, iter_entry_with_links(conn), chunksize=100
                    ),
                )
                conn.execute("PRAGMA optimize")
                conn.commit()

    if len(args.page) == 0:
        download_last_release_images(args.edition)
        redirect_db_path.unlink()
        if zim_path is not None:
            zim_path.unlink()
    dict_info = []
    with ProcessPoolExecutor(
        max_workers=min(len(conn_dict), process_cpu_count())
    ) as executor:
        dict_info = list(
            executor.map(
                partial(
                    create_zim if is_desktop else create_stardict,
                    args.edition,
                    snapshot_date,
                ),
                conn_dict.keys(),
            )
        )
    with open(f"build/{args.edition}.json", "w") as f:
        json.dump(dict_info, f, ensure_ascii=False, separators=(",", ":"))
    archive_images(args.edition)


def main():
    import argparse

    from .github_pages.main import create_github_pages

    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(required=True)
    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("edition")
    build_parser.add_argument("--page", action="append", default=[])
    build_parser.set_defaults(func=build)
    page_parser = subparsers.add_parser("page")
    page_parser.add_argument("tag")
    page_parser.set_defaults(func=create_github_pages)
    args = parser.parse_args()
    args.func(args)
