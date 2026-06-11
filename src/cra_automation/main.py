"""CLI da automação de upload no CRA-PR."""

import argparse
import datetime
import logging
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from . import cra
from .config import LOGS_DIR, load_credentials


def _setup_logging() -> None:
    LOGS_DIR.mkdir(exist_ok=True)
    logfile = LOGS_DIR / f"{datetime.date.today():%Y-%m-%d}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(logfile, encoding="utf-8")],
    )


def _coletar_arquivos(args: argparse.Namespace) -> list[Path]:
    if args.file:
        arquivo = Path(args.file).expanduser().resolve()
        if not arquivo.is_file():
            sys.exit(f"Arquivo não encontrado: {arquivo}")
        return [arquivo]

    diretorio = Path(args.dir).expanduser().resolve()
    if not diretorio.is_dir():
        sys.exit(f"Diretório não encontrado: {diretorio}")
    arquivos = sorted(p for p in diretorio.iterdir() if p.is_file() and not p.name.startswith("."))
    if not arquivos:
        sys.exit(f"Nenhum arquivo para enviar em {diretorio}")
    return arquivos


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload de arquivos no CRA-PR (Upload Confirmação)")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--dir", default="arquivos", help="Diretório com os arquivos a enviar (padrão: ./arquivos)")
    grupo.add_argument("--file", help="Envia um único arquivo")
    parser.add_argument("--headless", action="store_true", help="Roda sem abrir a janela do navegador")
    parser.add_argument(
        "--discover",
        action="store_true",
        help="Modo assistido: loga e abre o Inspector para mapear a tela de upload",
    )
    args = parser.parse_args()

    _setup_logging()
    creds = load_credentials()
    arquivos = [] if args.discover else _coletar_arquivos(args)

    falhas = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=args.headless and not args.discover)
        page = browser.new_page()

        def _aceitar_dialogo(dialog):
            logging.getLogger("cra").info(
                "Diálogo do site (%s): %s — aceito", dialog.type, dialog.message
            )
            dialog.accept()

        page.on("dialog", _aceitar_dialogo)
        try:
            cra.login(page, creds)

            if args.discover:
                cra.discover(page)
            else:
                for arquivo in arquivos:
                    try:
                        resultado = cra.upload_arquivo(page, arquivo)
                    except cra.CraError as exc:
                        falhas += 1
                        cra.registrar_falha(arquivo, exc)
                        print(f"[FALHA] {arquivo.name}: {exc}", file=sys.stderr)
                        continue
                    if resultado.sucesso:
                        print(f"[OK] {arquivo.name}: {resultado.mensagem}")
                    elif resultado.sucesso is False:
                        falhas += 1
                        print(f"[RECUSADO] {arquivo.name}: {resultado.mensagem}", file=sys.stderr)
                    else:
                        falhas += 1
                        print(
                            f"[INDEFINIDO] {arquivo.name}: {resultado.mensagem}", file=sys.stderr
                        )
        except cra.CraError as exc:
            sys.exit(f"Erro: {exc}")
        finally:
            browser.close()

    if falhas:
        sys.exit(f"{falhas} arquivo(s) com falha")


if __name__ == "__main__":
    main()
