# Contexto do projeto — Automação de upload no CRA-PR

## Objetivo

Eliminar um processo operacional manual da empresa: o upload de arquivos no site do CRA-PR (Central de Remessa de Arquivos, `https://crapr.crabr.com.br/crapr/site/admin.php`), tela **Menu > Confirmação > Upload Confirmação**. A automação loga, envia os arquivos de um diretório local e classifica a resposta do site. Usuários finais não são técnicos (ver README).

## Decisões tomadas (2026-06-10)

- **Stack**: Python 3.11 (pinado via uv) + Playwright sync API + Chromium. Projeto gerenciado com `uv`; CLI `cra-upload` definido em `pyproject.toml`.
- **Execução**: local e manual (terminal ou duplo clique em `Enviar-Arquivos-CRA.command`). Sem nuvem nem agendamento por enquanto.
- **Pós-upload**: nenhum tratamento — arquivos permanecem na pasta de entrada (decisão explícita do usuário "nada por enquanto").
- **Credenciais**: `.env` com `CRA_LOGIN`/`CRA_SENHA` (gitignored), só o usuário as possui. Login não tem captcha nem MFA.

## Estado atual

- **Fluxo validado ponta a ponta em 2026-06-10** (headless, ~2s): login → navegação → upload → recusa detectada ("O nome do arquivo não está no Padrão Febraban!") → `[RECUSADO]`, exit code 1, screenshot salvo.
- **Mensagem de sucesso ainda não observada** — assumido `alert-success`; resposta sem alerta reconhecido vira `[INDEFINIDO]` (fail-safe, conta como falha).
- Tipo/nome real dos arquivos da operação ainda não confirmado pelo usuário.

## Conhecimento do site (CRA21 v11.7.3, P21 Sistemas)

- App PHP clássico com jQuery/Bootstrap. Navegação por postbacks (`NTISPOSTBACK`) e URLs `admin.php?acao=<base64 de objeto PHP serializado com checksum>`; os tokens de menu parecem estáveis, mas navegamos sempre pelo `href` lido do menu lateral (robusto a mudanças).
- **Login**: `#login`, `#senha`, botão `#confirmar`. Erro aparece em `.alert` ("Login e/ou senha incorretos!"). Sucesso = campo `#senha` desaparece (detach).
- **Menu lateral** (`.page-sidebar-menu`): presente em toda página logada; o link com texto "Upload confirmação" existe no DOM mesmo com o submenu recolhido — lemos o `href` e fazemos `page.goto`, sem clicar em submenus.
- **Tela de upload**: input `#enviarArquivo`, botão `#enviar`. POST multipart clássico com reload de página (não é AJAX, apesar de o site carregar assets do blueimp jquery-file-upload).
- **Recusa**: `.alert-danger`. **Aviso fixo** em toda visita: "Horário limite para envio: 14:00h" (`.alert-info`) — a extração de resultado ignora textos contendo "Horário limite".
- O site valida o **nome do arquivo (Padrão Febraban) antes do conteúdo**.
- Perfil de acesso usado: "Distribuidor Londrina".
- **Modo `--discover`**: loga, abre Playwright Inspector (`page.pause()`); ao dar Resume, salva HTML/screenshot de todas as abas e frames em `discovery/`. Usar sempre que o site mudar de layout.

## Arquitetura

- `src/cra_automation/config.py` — `.env`, URLs, diretórios de saída.
- `src/cra_automation/cra.py` — `login()`, `navegar_para_upload_confirmacao()`, `upload_arquivo()` (re-navega a cada arquivo para resetar o formulário), `_extrair_resultado()` (classifica por classe CSS do alerta), `discover()`.
- `src/cra_automation/main.py` — CLI argparse; auto-aceita diálogos JS (logando); loop sobre arquivos.
- Classificação: `ResultadoUpload.sucesso` True/False/None → `[OK]`/`[RECUSADO]`/`[INDEFINIDO]`; `CraError` → `[FALHA]`. Exit code ≠ 0 se qualquer arquivo ≠ OK.
- Evidências: `screenshots/`, `logs/AAAA-MM-DD.log`, `discovery/` (tudo gitignored, junto com `arquivos/` e `.env`).

## Próximos passos (ordem sugerida)

1. **Confirmar o caso de sucesso** com um arquivo real no Padrão Febraban: observar a mensagem/classe do alerta de aceite e ajustar `_extrair_resultado()` se não for `alert-success`.
2. **Confirmar o comportamento do limite das 14:00h** (recusa? processa no dia seguinte?) e refletir isso na operação/avisos.
3. **Tratamento pós-upload**: mover arquivos aceitos para subpasta `enviados/` (evita reenvio acidental), possivelmente com manifest para controle de duplicados. (Hoje, por decisão, nada é feito.)
4. **Agendamento local** (launchd no macOS) quando a operação estiver estável.
5. **Avaliar migração para HTTP puro** (`requests`): o upload é um POST multipart simples para `admin.php?acao=...`; exigiria replicar o login (POST `login`/`senha`/`NTISPOSTBACK=1`) e a sessão de cookies. Tiraria o navegador da equação.
6. **Nuvem** (se necessário) somente após estabilizar a operação local.
