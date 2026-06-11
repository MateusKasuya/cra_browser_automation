# Envio automático de arquivos para o CRA-PR

Este programa envia sozinho os arquivos para o site do CRA-PR (Central de Remessa de Arquivos), na tela **Confirmação > Upload Confirmação**. Ele faz o login, envia cada arquivo da pasta `arquivos` e mostra o resultado de cada um — sem precisar abrir o navegador e clicar manualmente.

---

## Como usar no dia a dia

1. **Coloque os arquivos** que deseja enviar dentro da pasta `arquivos` (fica junto deste projeto).
2. **Dê dois cliques** no arquivo **`Enviar-Arquivos-CRA.command`**. Uma janela preta vai abrir e mostrar o andamento.
3. **Leia o resultado** de cada arquivo na janela:

| Resultado | O que significa | O que fazer |
|---|---|---|
| `[OK]` | O site aceitou o arquivo | Nada — está enviado |
| `[RECUSADO]` | O site recusou (ex.: nome fora do padrão Febraban) | Corrigir o arquivo e enviar de novo |
| `[RECUSADO]` com "**já foi enviado em ...**" | O arquivo é repetido — o site já o recebeu nessa data e não envia de novo | Nada no site; apenas retire o arquivo da pasta `arquivos` |
| `[INDEFINIDO]` | O site respondeu algo inesperado | Conferir a imagem na pasta `screenshots` |
| `[FALHA]` | Erro de acesso (senha, internet, site fora do ar) | Ler a mensagem; se persistir, chamar o responsável técnico |

### Regras importantes

- O **nome do arquivo** precisa seguir o **Padrão Febraban** — o site recusa qualquer nome fora do padrão.
- O site informa **horário limite de envio: 14:00h**. Programe-se para enviar antes disso.
- Cada envio gera um **comprovante em imagem** na pasta `screenshots` e um registro na pasta `logs`.
- Os arquivos **não saem** da pasta `arquivos` após o envio — retire-os manualmente. Um reenvio por engano não causa problema (o site bloqueia com "já foi enviado"), mas aparece como `[RECUSADO]` e suja o resultado.

---

## Configuração inicial (feita uma única vez)

> Esta parte pode exigir ajuda de alguém técnico. Depois de configurado, o uso diário é só o duplo clique acima.

1. **Abra o Terminal**: aperte `Cmd + Espaço`, digite `Terminal` e aperte Enter.

2. **Instale o uv** (gerenciador que roda o projeto), colando este comando e apertando Enter:

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   Depois feche e abra o Terminal de novo.

3. **Entre na pasta do projeto** (ajuste o caminho se estiver em outro lugar):

   ```sh
   cd ~/Documents/softcenter/cra_browser_automation
   ```

4. **Instale o programa e o navegador interno**:

   ```sh
   uv sync
   uv run playwright install chromium
   ```

5. **Configure o usuário e a senha do CRA**:

   ```sh
   cp .env.example .env
   open -t .env
   ```

   O arquivo vai abrir no editor de texto. Troque `seu_usuario` e `sua_senha` pelos dados reais de acesso ao CRA e salve (`Cmd + S`). **Este arquivo fica só no seu computador** — ele não é copiado para nenhum lugar.

6. **Teste**: coloque qualquer arquivo na pasta `arquivos` e dê dois cliques em `Enviar-Arquivos-CRA.command`. Se aparecer `[RECUSADO]` com a mensagem sobre Padrão Febraban, está tudo funcionando — o site recebeu o arquivo e apenas recusou o nome de teste.

---

## Problemas comuns

- **"Credenciais ausentes"** — o passo 5 não foi feito, ou o arquivo `.env` está vazio.
- **"Login falhou: Login e/ou senha incorretos!"** — usuário ou senha errados no `.env`. Abra de novo com `open -t .env` e corrija.
- **Tudo aparece como `[RECUSADO]`** — confira o nome dos arquivos (Padrão Febraban) e o horário (limite 14:00h).
- **A janela fecha sem mostrar nada / erro estranho** — chame o responsável técnico e mostre o arquivo mais recente da pasta `logs`.

---

## Para quem for dar manutenção (técnico)

- Uso pelo terminal: `uv run cra-upload [--dir PASTA | --file ARQUIVO] [--headless]`
- Todo envio grava um registro estruturado em `logs/retornos.jsonl` (mensagem, classe do alerta, screenshot, HTML da resposta). O catálogo de todas as respostas conhecidas do site está em **`RETORNOS.md`**.
- Para mapear respostas novas do site de propósito: `uv run cra-testar-retornos --help` (casos seguros por padrão).
- Se o site mudar de layout, rode `uv run cra-upload --discover` para capturar o HTML/screenshot da tela logada em `discovery/` e ajuste os seletores em `src/cra_automation/cra.py`.
- Contexto completo do projeto, decisões e roadmap: veja **`CLAUDE.md`** (carregado automaticamente como contexto pelo Claude Code).
