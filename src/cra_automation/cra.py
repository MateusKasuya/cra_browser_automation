"""Interações com o site do CRA-PR: login, navegação e upload."""

import datetime
import logging
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError

from .config import DISCOVERY_DIR, SCREENSHOTS_DIR, URL_ADMIN, Credentials

logger = logging.getLogger("cra")


class CraError(Exception):
    """Falha em uma etapa da automação no site do CRA."""


def _timestamp() -> str:
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def screenshot(page: Page, name: str) -> Path:
    SCREENSHOTS_DIR.mkdir(exist_ok=True)
    path = SCREENSHOTS_DIR / f"{_timestamp()}_{name}.png"
    page.screenshot(path=str(path), full_page=True)
    return path


def login(page: Page, creds: Credentials) -> None:
    logger.info("Acessando %s", URL_ADMIN)
    page.goto(URL_ADMIN, wait_until="domcontentloaded")
    page.fill("#login", creds.login)
    page.fill("#senha", creds.senha)
    page.click("#confirmar")
    page.wait_for_load_state("domcontentloaded")

    # Se o formulário de login continua na tela, o acesso foi negado.
    try:
        page.wait_for_selector("#senha", state="detached", timeout=10_000)
    except PlaywrightTimeoutError:
        erro = page.locator(".alert-danger, .alert").first
        msg = erro.inner_text().strip() if erro.count() else "motivo não identificado"
        path = screenshot(page, "falha_login")
        raise CraError(f"Login falhou: {msg} (screenshot: {path})")
    logger.info("Login realizado com sucesso")


def discover(page: Page) -> None:
    """Abre o Playwright Inspector para o usuário navegar até a tela de upload.

    Após o usuário pressionar Resume no Inspector, salva HTML e screenshot da
    página atual em discovery/ para mapearmos os seletores definitivos.
    """
    DISCOVERY_DIR.mkdir(exist_ok=True)
    print(
        "\n>>> Navegue no navegador até: Menu > Confirmação > Upload Confirmação\n"
        ">>> Quando estiver na tela de upload, clique em 'Resume' (▶) no Playwright Inspector.\n"
    )
    page.pause()

    # Captura todas as abas e frames: a tela de upload pode estar em iframe
    # (fancybox) ou ter aberto em outra aba.
    ts = _timestamp()
    info_lines = []
    for i, pg in enumerate(page.context.pages):
        try:
            pg.screenshot(path=str(DISCOVERY_DIR / f"{ts}_pagina{i}.png"), full_page=True)
        except Exception as exc:
            info_lines.append(f"pagina{i}: screenshot falhou: {exc}")
        for j, frame in enumerate(pg.frames):
            nome = f"{ts}_pagina{i}_frame{j}.html"
            try:
                (DISCOVERY_DIR / nome).write_text(frame.content(), encoding="utf-8")
                info_lines.append(f"{nome}: {frame.url}")
            except Exception as exc:
                info_lines.append(f"{nome}: captura falhou: {exc}")
    (DISCOVERY_DIR / f"{ts}_info.txt").write_text("\n".join(info_lines) + "\n", encoding="utf-8")
    print(f"Capturas salvas em {DISCOVERY_DIR}/:")
    print("\n".join(info_lines))


UPLOAD_LINK_TEXT = "Upload confirmação"


def navegar_para_upload_confirmacao(page: Page) -> None:
    """Abre a tela Menu > Confirmação > Upload Confirmação.

    O link existe no menu lateral de qualquer página pós-login (mesmo com o
    submenu recolhido), então lemos o href e navegamos direto, sem depender
    de animação de menu.
    """
    link = page.locator(".page-sidebar-menu a", has_text=UPLOAD_LINK_TEXT).first
    try:
        link.wait_for(state="attached", timeout=10_000)
    except PlaywrightTimeoutError:
        path = screenshot(page, "menu_nao_encontrado")
        raise CraError(
            f"Link '{UPLOAD_LINK_TEXT}' não encontrado no menu lateral (screenshot: {path})"
        )
    href = link.get_attribute("href")
    page.goto(urljoin(page.url, href), wait_until="domcontentloaded")
    page.wait_for_selector("#enviarArquivo", timeout=15_000)
    logger.info("Tela de Upload Confirmação aberta")


@dataclass
class ResultadoUpload:
    arquivo: str
    mensagem: str
    # True = aceito, False = recusado pelo site, None = não classificado
    # (sem alerta reconhecido — exige conferência humana no screenshot)
    sucesso: bool | None


def _extrair_resultado(page: Page) -> tuple[str | None, bool | None]:
    """Coleta as mensagens do postback (alerts e modais) e classifica.

    Ignora o aviso fixo de horário limite, que existe em toda visita à tela.
    Recusas chegam como .alert-danger (ex.: "O nome do arquivo não está no
    Padrão Febraban!").
    """
    textos = []
    tem_erro = tem_sucesso = False
    for el in page.locator(".alert, .modal.in .modal-body, .bootbox .modal-body").all():
        try:
            texto = " ".join(el.inner_text().split())
        except Exception:
            continue
        if not texto or "Horário limite" in texto or texto in textos:
            continue
        classes = el.get_attribute("class") or ""
        if "alert-danger" in classes or "alert-warning" in classes:
            tem_erro = True
        elif "alert-success" in classes:
            tem_sucesso = True
        textos.append(texto)

    if not textos:
        return None, None
    sucesso = False if tem_erro else (True if tem_sucesso else None)
    return " | ".join(textos), sucesso


def upload_arquivo(page: Page, arquivo: Path) -> ResultadoUpload:
    """Envia um arquivo e retorna a mensagem/classificação dada pelo site.

    Re-navega para a tela a cada envio para garantir o formulário limpo
    (o envio é um postback que recarrega a página).
    """
    navegar_para_upload_confirmacao(page)
    logger.info("Enviando %s", arquivo.name)
    page.set_input_files("#enviarArquivo", str(arquivo))
    with page.expect_navigation(wait_until="domcontentloaded", timeout=120_000):
        page.click("#enviar")

    msg, sucesso = _extrair_resultado(page)
    path = screenshot(page, f"resultado_{arquivo.stem}")
    if msg is None:
        msg = f"resposta sem mensagem identificada (conferir screenshot: {path})"
    logger.info("Resultado para %s (sucesso=%s): %s", arquivo.name, sucesso, msg)
    return ResultadoUpload(arquivo=arquivo.name, mensagem=msg, sucesso=sucesso)
