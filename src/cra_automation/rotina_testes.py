"""Rotina de mapeamento de retornos do CRA-PR (`cra-testar-retornos`).

Envia casos de teste controlados à tela de Upload Confirmação e registra a
resposta de cada um em logs/retornos.jsonl (+ screenshot e HTML em paginas/),
para alimentar o catálogo RETORNOS.md.

Casos seguros (rodam por padrão): arquivos com NOME fora do Padrão Febraban.
O site valida o nome antes de qualquer processamento, então são recusados sem
efeito de negócio — servem de regressão da detecção de recusa e de canário da
captura de evidências.

Casos com efeito real no CRA (exigem flag explícita):
  --arquivo-real PATH   envia um arquivo verdadeiro da operação (captura o
                        retorno de sucesso — ou de duplicidade, se o arquivo
                        já tiver sido carregado por outro canal).
  --duplicado           reenvia o arquivo real uma 2ª vez na mesma execução,
                        para capturar o retorno de duplicidade.
"""

import argparse
import logging
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from . import cra
from .config import PROJECT_ROOT, RETORNOS_JSONL, load_credentials
from .main import _setup_logging

ARQUIVOS_TESTE_DIR = PROJECT_ROOT / "arquivos_teste"

CONTEUDO_INOFENSIVO = "arquivo de teste da automacao - pode ignorar\n"

# caso -> (nome do arquivo gerado, o que esperamos do site)
CASOS_SEGUROS = {
    "nome_fora_do_padrao": ("teste_rotina.txt", "recusa pelo nome (Padrão Febraban)"),
    "nome_sem_extensao": ("TESTEROTINA", "recusa pelo nome (Padrão Febraban)"),
}

ROTULOS = {True: "OK", False: "RECUSADO", None: "INDEFINIDO"}


def _montar_plano(args: argparse.Namespace, parser: argparse.ArgumentParser) -> list[tuple[str, Path, str]]:
    plano: list[tuple[str, Path, str]] = []

    if args.casos.strip().lower() != "nenhum":
        ARQUIVOS_TESTE_DIR.mkdir(exist_ok=True)
        for caso in (c.strip() for c in args.casos.split(",") if c.strip()):
            if caso not in CASOS_SEGUROS:
                parser.error(f"caso desconhecido: {caso} (disponíveis: {', '.join(CASOS_SEGUROS)})")
            nome, expectativa = CASOS_SEGUROS[caso]
            arquivo = ARQUIVOS_TESTE_DIR / nome
            arquivo.write_text(CONTEUDO_INOFENSIVO, encoding="utf-8")
            plano.append((caso, arquivo, expectativa))

    if args.arquivo_real:
        real = Path(args.arquivo_real).expanduser().resolve()
        if not real.is_file():
            sys.exit(f"Arquivo não encontrado: {real}")
        plano.append(("arquivo_real", real, "sucesso (ou duplicidade, se já carregado)"))
        if args.duplicado:
            plano.append(("duplicado", real, "recusa por duplicidade"))

    if not plano:
        sys.exit("Nada a executar: nenhum caso selecionado")
    return plano


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Mapeia retornos do CRA-PR: envia casos de teste e registra a resposta do site"
    )
    parser.add_argument(
        "--casos",
        default=",".join(CASOS_SEGUROS),
        help="casos seguros a executar, separados por vírgula (padrão: todos; "
        f"'nenhum' pula). Disponíveis: {', '.join(CASOS_SEGUROS)}",
    )
    parser.add_argument(
        "--arquivo-real",
        help="envia também este arquivo verdadeiro da operação — TEM EFEITO REAL no CRA",
    )
    parser.add_argument(
        "--duplicado",
        action="store_true",
        help="reenvia o arquivo de --arquivo-real uma 2ª vez (captura o retorno de duplicidade)",
    )
    parser.add_argument("--janela", action="store_true", help="abre o navegador visível (padrão: headless)")
    args = parser.parse_args()

    if args.duplicado and not args.arquivo_real:
        parser.error("--duplicado exige --arquivo-real")
    plano = _montar_plano(args, parser)

    _setup_logging()
    creds = load_credentials()

    resultados: list[tuple[str, str]] = []  # (rótulo, mensagem do site)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=not args.janela)
        page = browser.new_page()

        def _aceitar_dialogo(dialog):
            logging.getLogger("cra").info(
                "Diálogo do site (%s): %s — aceito", dialog.type, dialog.message
            )
            dialog.accept()

        page.on("dialog", _aceitar_dialogo)
        try:
            cra.login(page, creds)
            for caso, arquivo, _ in plano:
                try:
                    resultado = cra.upload_arquivo(page, arquivo, caso=caso)
                    resultados.append((ROTULOS[resultado.sucesso], resultado.mensagem))
                except cra.CraError as exc:
                    cra.registrar_falha(arquivo, exc, caso=caso)
                    resultados.append(("FALHA", str(exc)))
        except cra.CraError as exc:
            sys.exit(f"Erro: {exc}")
        finally:
            browser.close()

    print("\n=== Resumo do mapeamento ===")
    for (caso, arquivo, expectativa), (rotulo, msg) in zip(plano, resultados):
        print(f"[{rotulo}] {caso} ({arquivo.name})")
        print(f"    esperado: {expectativa}")
        print(f"    site:     {msg}")
    print(f"\nRegistros detalhados: {RETORNOS_JSONL} (+ screenshots/ e paginas/)")
    print("Retorno novo? Atualize RETORNOS.md e, se preciso, _extrair_resultado() em cra.py.")

    falhas = sum(1 for rotulo, _ in resultados if rotulo == "FALHA")
    if falhas:
        sys.exit(f"{falhas} caso(s) sem resposta do site (FALHA)")


if __name__ == "__main__":
    main()
