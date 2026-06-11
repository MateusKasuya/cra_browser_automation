# Contexto do projeto — Automação de upload no CRA-PR

## Objetivo

Eliminar um processo operacional manual da empresa: o upload de arquivos no site do CRA-PR (Central de Remessa de Arquivos, `https://crapr.crabr.com.br/crapr/site/admin.php`), tela **Menu > Confirmação > Upload Confirmação**. A automação loga, envia os arquivos de um diretório local e classifica a resposta do site. Usuários finais não são técnicos (ver README).

## Cenário real (alvo — registrado em 2026-06-10)

O que está implementado é a versão simplificada (1 conta via `.env`, pasta única). O cenário real da operação é:

- **Múltiplas contas** (vários pares login/senha), cada uma com seus próprios arquivos a enviar.
- Fluxo por conta: **login → upload dos arquivos da conta → logout → login na próxima conta → ...**
- O diretório de entrada será **separado em subpastas** (uma por conta); a organização exata será definida pelo usuário posteriormente.
- **Upload é de 1 arquivo por envio**: o input `#enviarArquivo` não tem o atributo `multiple`, então a tela só aceita um arquivo por POST. "Vários arquivos" = repetir o envio — o loop sequencial já faz isso e foi **validado em 2026-06-10** (2 arquivos na mesma sessão, re-navegando entre envios, cada um com resultado/screenshot próprios).

Notas de design para a evolução multi-conta:

- Em vez de clicar em "Sair", criar um **browser context novo por conta** (cookies limpos = sessão nova) — mais simples e robusto. Se o site reclamar de sessão simultânea/já logada, aí sim mapear o logout explícito.
- Credenciais múltiplas: sair do `.env` único para um arquivo de configuração local gitignored (ex.: `contas.toml`) mapeando conta → credenciais → subpasta.
- `_coletar_arquivos` hoje **não desce em subpastas** (só arquivos no nível do `--dir`), o que já é compatível com a futura organização por subpasta.

## Decisões tomadas (2026-06-10)

- **Stack**: Python 3.11 (pinado via uv) + Playwright sync API + Chromium. Projeto gerenciado com `uv`; CLI `cra-upload` definido em `pyproject.toml`.
- **Execução**: local e manual (terminal ou duplo clique em `Enviar-Arquivos-CRA.command`). Sem nuvem nem agendamento por enquanto.
- **Pós-upload**: nenhum tratamento — arquivos permanecem na pasta de entrada (decisão explícita do usuário "nada por enquanto").
- **Credenciais**: `.env` com `CRA_LOGIN`/`CRA_SENHA` (gitignored), só o usuário as possui. Login não tem captcha nem MFA.

## Estado atual

- **Fluxo validado ponta a ponta em 2026-06-10** (headless, ~2s): login → navegação → upload → recusa detectada ("O nome do arquivo não está no Padrão Febraban!") → `[RECUSADO]`, exit code 1, screenshot salvo.
- **Observabilidade (2026-06-11)**: todo envio grava 1 linha JSON em `logs/retornos.jsonl` (mensagem, alertas com classe CSS, diálogos JS, screenshot, HTML completo em `paginas/`, duração). Catálogo curado e versionado em **`RETORNOS.md`** — manter atualizado a cada retorno novo.
- **Rotina de mapeamento de retornos**: `uv run cra-testar-retornos` (casos seguros de nome inválido por padrão; `--arquivo-real PATH` e `--duplicado` para os casos com efeito real; `--janela` para ver o navegador). Validada em 2026-06-11.
- **Retorno de duplicidade mapeado (2026-06-11)**: o arquivo real da operação (`CDS41006.261`, confirmação de distribuidor) já tinha sido carregado manualmente em 10/06; o reenvio retornou "O arquivo ... já foi enviado em 10/06/2026. Arquivo não foi enviado." (`alert-danger` → `[RECUSADO]`).
- **Mensagem de sucesso ainda não observada** — assumido `alert-success`; resposta sem alerta reconhecido vira `[INDEFINIDO]` (fail-safe, conta como falha). Capturar com o próximo arquivo **novo** da operação (nunca enviado), de preferência antes das 14:00h.

## Conhecimento do site (CRA21 v11.7.3, P21 Sistemas)

- App PHP clássico com jQuery/Bootstrap. Navegação por postbacks (`NTISPOSTBACK`) e URLs `admin.php?acao=<base64 de objeto PHP serializado com checksum>`; os tokens de menu parecem estáveis, mas navegamos sempre pelo `href` lido do menu lateral (robusto a mudanças).
- **Login**: `#login`, `#senha`, botão `#confirmar`. Erro aparece em `.alert` ("Login e/ou senha incorretos!"). Sucesso = campo `#senha` desaparece (detach).
- **Menu lateral** (`.page-sidebar-menu`): presente em toda página logada; o link com texto "Upload confirmação" existe no DOM mesmo com o submenu recolhido — lemos o `href` e fazemos `page.goto`, sem clicar em submenus.
- **Tela de upload**: input `#enviarArquivo`, botão `#enviar`. POST multipart clássico com reload de página (não é AJAX, apesar de o site carregar assets do blueimp jquery-file-upload).
- **Recusa**: `.alert-danger`. **Aviso fixo** em toda visita: "Horário limite para envio: 14:00h" (`.alert-info`) — a extração de resultado ignora textos contendo "Horário limite".
- **Ordem das validações observada**: nome (Padrão Febraban) → duplicidade → (resto desconhecido). Duplicidade é por **nome** do arquivo: "O arquivo X já foi enviado em DD/MM/AAAA. Arquivo não foi enviado." — reenvio acidental é inofensivo, mas vira `[RECUSADO]`.
- O envio **não é bloqueado após as 14:00h**: em 11/06 às 14:42 as validações de nome e duplicidade rodaram normalmente. O que acontece com um arquivo NOVO fora do horário segue desconhecido.
- Nome real validado: `CDS41006.261` — padrão aparente `C` + código do participante (`DS4`) + `DDMM` + `.NNN` (hipótese; ver RETORNOS.md).
- Junto às recusas aparece o botão **"Ver detalhes"** → abre `CraRelatorioLogTransmissaoArquivo` (o site loga cada tentativa de envio com id próprio). Não explorado; candidato a fonte para observabilidade.
- Perfil de acesso usado: "Distribuidor Londrina".
- **Modo `--discover`**: loga, abre Playwright Inspector (`page.pause()`); ao dar Resume, salva HTML/screenshot de todas as abas e frames em `discovery/`. Usar sempre que o site mudar de layout.

## Arquitetura

- `src/cra_automation/config.py` — `.env`, URLs, diretórios de saída.
- `src/cra_automation/cra.py` — `login()`, `navegar_para_upload_confirmacao()`, `upload_arquivo()` (re-navega a cada arquivo para resetar o formulário; grava registro estruturado), `_extrair_resultado()` (classifica por classe CSS do alerta e devolve todos os alertas), `registrar_falha()`, `discover()`.
- `src/cra_automation/main.py` — CLI argparse; auto-aceita diálogos JS (logando); loop sobre arquivos.
- `src/cra_automation/rotina_testes.py` — CLI `cra-testar-retornos`: gera os casos seguros em `arquivos_teste/`, envia cada caso etiquetado (`caso` no jsonl) e imprime esperado × resposta do site.
- Classificação: `ResultadoUpload.sucesso` True/False/None → `[OK]`/`[RECUSADO]`/`[INDEFINIDO]`; `CraError` → `[FALHA]`. Exit code ≠ 0 se qualquer arquivo ≠ OK.
- Evidências: `screenshots/`, `paginas/` (HTML das respostas), `logs/AAAA-MM-DD.log`, `logs/retornos.jsonl` (registro estruturado por envio), `discovery/` (tudo gitignored, junto com `arquivos/`, `arquivos_teste/` e `.env`). Catálogo curado: `RETORNOS.md` (versionado).

## Próximos passos (ordem sugerida)

1. **Confirmar o caso de sucesso** com o próximo arquivo **novo** da operação (o de 11/06 era duplicado), de preferência antes das 14:00h: observar a mensagem/classe do alerta de aceite, ajustar `_extrair_resultado()` se não for `alert-success` e registrar em RETORNOS.md. Qualquer envio (produção ou `cra-testar-retornos --arquivo-real`) já captura tudo automaticamente.
2. **Alertas/observabilidade** (pedido do usuário em 2026-06-11; desenhar junto com ele): a base é `logs/retornos.jsonl`. Ideias: rótulo próprio para duplicidade (ex.: `[JÁ ENVIADO]`, hoje sai como `[RECUSADO]` — decidir se conta como falha no exit code); resumo diário; notificação local (macOS) ou e-mail quando houver `[FALHA]`/`[INDEFINIDO]`; explorar o relatório "Ver detalhes" do site como fonte de status.
3. **Confirmar o comportamento do limite das 14:00h para arquivo novo** (recusa? processa no dia seguinte?) — as validações de nome/duplicidade já se mostraram ativas fora do horário.
4. **Suporte multi-conta** (ver "Cenário real" acima): subpastas por conta + arquivo de credenciais local + um browser context por conta (login → uploads da subpasta → próximo). Aguarda o usuário definir a organização das subpastas.
5. **Tratamento pós-upload**: mover arquivos aceitos para subpasta `enviados/` (evita reenvio acidental), possivelmente com manifest para controle de duplicados. (Hoje, por decisão, nada é feito; o site bloqueia duplicatas por nome, então reenvio acidental não duplica dados — só suja a saída.)
6. **Agendamento local** (launchd no macOS) quando a operação estiver estável.
7. **Avaliar migração para HTTP puro** (`requests`): o upload é um POST multipart simples para `admin.php?acao=...`; exigiria replicar o login (POST `login`/`senha`/`NTISPOSTBACK=1`) e a sessão de cookies. Tiraria o navegador da equação. Decisão em 2026-06-10: não migrar por ora (perderia screenshots/fidelidade sem ganho prático no volume atual).
8. **Nuvem** (se necessário) somente após estabilizar a operação local.
